from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


HIGH_RISK_INTENTS = frozenset(
    {
        "CALL_CONTACT",
        "SEND_MESSAGE",
        "SEND_EMAIL",
        "PLACE_ORDER",
        "BOOK_RIDE",
        "PAYMENT",
    }
)
@dataclass
class CommandRequest:
    command: str
    lang: str = "en"
    mode: str = "TEXT"
    area: str | None = None
    coords: dict[str, float] | None = None
    confirm: bool = False
    multilingual_map: dict[str, str] | None = None


@dataclass
class ConfirmationPayload:
    action_type: str
    summary: str
    target: str
    details: dict[str, Any] = field(default_factory=dict)


@dataclass
class CommandResponse:
    status: str
    intent: str
    action: str
    url: str = ""
    language: str = "en"
    requires_confirmation: bool = False
    confirmation_payload: dict[str, Any] | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        if not payload["metadata"]:
            payload.pop("metadata")
        return payload


def build_confirmation_response(
    *,
    intent: str,
    action: str,
    target: str,
    summary: str,
    language: str = "en",
    details: dict[str, Any] | None = None,
    url: str = "",
) -> dict[str, Any]:
    needs_confirm = intent in HIGH_RISK_INTENTS
    confirmation = (
        ConfirmationPayload(
            action_type=intent,
            summary=summary,
            target=target,
            details=details or {},
        ).to_dict()
        if needs_confirm
        else None
    )
    return CommandResponse(
        status="confirmation_required" if needs_confirm else "success",
        intent=intent,
        action=action,
        url=url,
        language=language,
        requires_confirmation=needs_confirm,
        confirmation_payload=confirmation,
    ).to_dict()
