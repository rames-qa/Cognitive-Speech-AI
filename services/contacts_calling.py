from __future__ import annotations
import json
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from config.assistant_schema import build_confirmation_response
@dataclass
class ContactEntry:
    name: str
    phone: str
    aliases: list[str]
    platform_hint: str = "any"
class ContactsCallingService:
    def __init__(self, contacts_path: str | None = None) -> None:
        default_path = os.getenv(
            "CONTACTS_STORE_PATH",
            str(Path(__file__).resolve().parent.parent / "config" / "contacts.local.json"),
        )
        self.contacts_path = Path(contacts_path or default_path)

    def load_contacts(self) -> list[ContactEntry]:
        if not self.contacts_path.exists():
            return []
        try:
            raw = json.loads(self.contacts_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return []

        entries: list[ContactEntry] = []
        for item in raw if isinstance(raw, list) else []:
            name = str(item.get("name", "")).strip()
            phone = re.sub(r"[^+\d]", "", str(item.get("phone", "")))
            if not name or not phone:
                continue
            aliases = [str(a).strip().lower() for a in item.get("aliases", []) if str(a).strip()]
            entries.append(
                ContactEntry(
                    name=name,
                    phone=phone,
                    aliases=aliases,
                    platform_hint=str(item.get("platform_hint", "any")),
                )
            )
        return entries

    def find_contact(self, query: str) -> ContactEntry | None:
        needle = re.sub(r"\s+", " ", (query or "").strip().lower())
        if not needle:
            return None
        for entry in self.load_contacts():
            if needle == entry.name.lower() or needle in entry.aliases:
                return entry
        for entry in self.load_contacts():
            if needle in entry.name.lower() or any(needle in a for a in entry.aliases):
                return entry
        return None

    def extract_call_target(self, command: str) -> str | None:
        text = (command or "").strip()
        match = re.search(
            r"(?:call|dial|phone|ring|कॉल|फोन|விளி|ಕರೆ)\s+(.+)$",
            text,
            flags=re.IGNORECASE,
        )
        if not match:
            return None
        target = re.sub(r"\b(please|now|mobile|cell|number)\b", "", match.group(1), flags=re.I)
        target = target.strip(" .?!,")
        return target or None

    def prepare_call_response(
        self,
        command: str,
        *,
        language: str = "en",
        confirmed: bool = False,
    ) -> dict[str, Any] | None:
        target_query = self.extract_call_target(command)
        if not target_query:
            return None

        contact = self.find_contact(target_query)
        if not contact:
            return {
                "status": "error",
                "intent": "CALL_CONTACT_NOT_FOUND",
                "action": f"No authorized contact matched '{target_query}'.",
                "url": "",
                "language": language,
                "requires_confirmation": False,
                "confirmation_payload": None,
            }

        tel_url = f"tel:{contact.phone}"
        platform_notes = {
            "android": "Uses ACTION_DIAL by default; ACTION_CALL requires runtime CALL_PHONE permission.",
            "ios": "Opens system dialer via tel: scheme with user confirmation.",
            "web": "Hands off to OS/browser tel: handler if supported.",
        }

        if not confirmed:
            return build_confirmation_response(
                intent="CALL_CONTACT",
                action=f"Confirm call to {contact.name} ({contact.phone})",
                target=contact.name,
                summary=f"Initiate telephone call to {contact.name} at {contact.phone}.",
                language=language,
                details={
                    "phone": contact.phone,
                    "tel_url": tel_url,
                    "platform_behavior": platform_notes,
                },
                url=tel_url,
            )

        return {
            "status": "success",
            "intent": "CALL_CONTACT",
            "action": f"Dialing {contact.name} ({contact.phone})",
            "url": tel_url,
            "language": language,
            "requires_confirmation": False,
            "confirmation_payload": None,
        }
