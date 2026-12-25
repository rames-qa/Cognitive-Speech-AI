from __future__ import annotations
import os
import uuid
from dataclasses import dataclass
from typing import Any
@dataclass
class AssistantRepository:
    database_url: str | None = None

    def __post_init__(self) -> None:
        self.database_url = self.database_url or os.getenv("DATABASE_URL")
        self._preferences: dict[str, dict[str, Any]] = {}
        self._confirmations: dict[str, dict[str, Any]] = {}
        self._audit_log: list[dict[str, Any]] = []

    @property
    def postgres_enabled(self) -> bool:
        return bool(self.database_url)

    def get_preferences(self, user_key: str = "default") -> dict[str, Any]:
        return self._preferences.get(
            user_key,
            {
                "user_key": user_key,
                "preferred_lang": "en",
                "default_area": None,
                "same_tab_default": True,
            },
        )

    def upsert_preferences(self, user_key: str, updates: dict[str, Any]) -> dict[str, Any]:
        current = {**self.get_preferences(user_key), **updates, "user_key": user_key}
        self._preferences[user_key] = current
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
        self._confirmations[conf_id] = {
            "confirmation_id": conf_id,
            "user_key": user_key,
            "intent": intent,
            "target": target,
            "summary": summary,
            "payload": payload,
            "status": "pending",
        }
        return conf_id

    def resolve_confirmation(self, conf_id: str, approved: bool) -> dict[str, Any] | None:
        record = self._confirmations.get(conf_id)
        if not record:
            return None
        record["status"] = "approved" if approved else "rejected"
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
    ) -> None:
        self._audit_log.append(
            {
                "user_key": user_key,
                "mode": mode,
                "language": language,
                "raw_command": raw_command,
                "intent": intent,
                "status": status,
                "target_url": target_url,
            }
        )
