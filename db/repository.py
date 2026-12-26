from __future__ import annotations

import os
import uuid
from dataclasses import dataclass
from datetime import datetime
from typing import Any

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb


@dataclass
class AssistantRepository:
    database_url: str | None = None

    def __post_init__(self) -> None:
        self.database_url = self.database_url or os.getenv("DATABASE_URL")

        if not self.database_url:
            raise RuntimeError(
                "DATABASE_URL is not configured. "
                "Please configure your PostgreSQL connection."
            )

    def _connect(self):
        return psycopg.connect(
            self.database_url,
            row_factory=dict_row,
        )

    @property
    def postgres_enabled(self) -> bool:
        return bool(self.database_url)

    def ping(self) -> bool:
        try:
            with self._connect() as conn:
                with conn.cursor() as cur:
                    cur.execute("SELECT 1 AS ok")
                    row = cur.fetchone()
                    return bool(row and row.get("ok") == 1)
        except Exception:
            return False

    def get_preferences(
        self,
        user_key: str = "default",
    ) -> dict[str, Any]:
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT user_key, preferred_lang,
                           default_area, same_tab_default
                    FROM user_preferences
                    WHERE user_key = %s
                    """,
                    (user_key,),
                )
                record = cur.fetchone()

        if record:
            return record

        return {
            "user_key": user_key,
            "preferred_lang": "en",
            "default_area": None,
            "same_tab_default": True,
        }

    def upsert_preferences(
        self,
        user_key: str,
        updates: dict[str, Any],
    ) -> dict[str, Any]:
        current = {
            **self.get_preferences(user_key),
            **updates,
            "user_key": user_key,
        }

        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO user_preferences (
                        user_key,
                        preferred_lang,
                        default_area,
                        same_tab_default,
                        updated_at
                    )
                    VALUES (%s, %s, %s, %s, NOW())
                    ON CONFLICT (user_key)
                    DO UPDATE SET
                        preferred_lang = EXCLUDED.preferred_lang,
                        default_area = EXCLUDED.default_area,
                        same_tab_default = EXCLUDED.same_tab_default,
                        updated_at = NOW()
                    """,
                    (
                        user_key,
                        current["preferred_lang"],
                        current["default_area"],
                        current["same_tab_default"],
                    ),
                )

        return current

    def create_pending_confirmation(
        self,
        *,
        user_key: str,
        intent: str,
        target: str,
        summary: str,
        payload: dict[str, Any],
    ) -> str:
        conf_id = str(uuid.uuid4())

        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO pending_confirmations (
                        confirmation_id,
                        user_key,
                        intent,
                        target,
                        summary,
                        payload_json,
                        status
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, 'pending')
                    """,
                    (
                        conf_id,
                        user_key,
                        intent,
                        target,
                        summary,
                        Jsonb(payload),
                    ),
                )

        return conf_id

    def resolve_confirmation(
        self,
        conf_id: str,
        approved: bool,
    ) -> dict[str, Any] | None:
        status = "approved" if approved else "rejected"

        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    UPDATE pending_confirmations
                    SET status = %s,
                        resolved_at = NOW()
                    WHERE confirmation_id = %s
                    RETURNING confirmation_id, user_key, intent,
                              target, summary, payload_json, status
                    """,
                    (status, conf_id),
                )

                record = cur.fetchone()

        if not record:
            return None

        record["payload"] = record.pop("payload_json")
        return record

    def record_audit(
        self,
        *,
        user_key: str,
        mode: str,
        language: str,
        raw_command: str,
        intent: str,
        status: str,
        target_url: str = "",
        duration_ms: int | None = None,
    ) -> None:
        with self._connect() as conn:
            with conn.cursor() as cur:
                try:
                    cur.execute(
                        """
                        INSERT INTO command_audit_log (
                            user_key,
                            mode,
                            language,
                            raw_command,
                            intent,
                            status,
                            target_url,
                            duration_ms
                        )
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                        """,
                        (
                            user_key,
                            mode,
                            language,
                            raw_command,
                            intent,
                            status,
                            target_url or None,
                            duration_ms,
                        ),
                    )
                except psycopg.errors.UndefinedColumn:
                    conn.rollback()
                    cur.execute(
                        """
                        INSERT INTO command_audit_log (
                            user_key,
                            mode,
                            language,
                            raw_command,
                            intent,
                            status,
                            target_url
                        )
                        VALUES (%s, %s, %s, %s, %s, %s, %s)
                        """,
                        (
                            user_key,
                            mode,
                            language,
                            raw_command,
                            intent,
                            status,
                            target_url or None,
                        ),
                    )

    def list_audit_logs(
        self,
        *,
        limit: int = 25,
        user_key: str | None = None,
    ) -> list[dict[str, Any]]:
        safe_limit = max(1, min(int(limit), 100))

        with self._connect() as conn:
            with conn.cursor() as cur:
                try:
                    if user_key:
                        cur.execute(
                            """
                            SELECT id, user_key, mode, language, raw_command,
                                   intent, status, target_url, duration_ms, created_at
                            FROM command_audit_log
                            WHERE user_key = %s
                            ORDER BY created_at DESC, id DESC
                            LIMIT %s
                            """,
                            (user_key, safe_limit),
                        )
                    else:
                        cur.execute(
                            """
                            SELECT id, user_key, mode, language, raw_command,
                                   intent, status, target_url, duration_ms, created_at
                            FROM command_audit_log
                            ORDER BY created_at DESC, id DESC
                            LIMIT %s
                            """,
                            (safe_limit,),
                        )
                    rows = cur.fetchall()
                except psycopg.errors.UndefinedColumn:
                    conn.rollback()
                    if user_key:
                        cur.execute(
                            """
                            SELECT id, user_key, mode, language, raw_command,
                                   intent, status, target_url, created_at
                            FROM command_audit_log
                            WHERE user_key = %s
                            ORDER BY created_at DESC, id DESC
                            LIMIT %s
                            """,
                            (user_key, safe_limit),
                        )
                    else:
                        cur.execute(
                            """
                            SELECT id, user_key, mode, language, raw_command,
                                   intent, status, target_url, created_at
                            FROM command_audit_log
                            ORDER BY created_at DESC, id DESC
                            LIMIT %s
                            """,
                            (safe_limit,),
                        )
                    rows = cur.fetchall()

        normalized: list[dict[str, Any]] = []
        for row in rows:
            item = dict(row)
            created = item.get("created_at")
            if isinstance(created, datetime):
                item["created_at"] = created.isoformat()
            item.setdefault("duration_ms", None)
            normalized.append(item)
        return normalized
