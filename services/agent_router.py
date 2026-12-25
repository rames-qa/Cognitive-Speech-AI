from __future__ import annotations
import re
from typing import Any
from urllib.parse import quote, quote_plus
from config.assistant_schema import CommandRequest, build_confirmation_response
from services.contacts_calling import ContactsCallingService
from services.multilingual_service import MultilingualService
COMMERCE_PATTERNS = [
    ("PLACE_ORDER", "Swiggy / Zomato", "https://www.swiggy.com/search?query=", re.compile(r"\b(order|buy)\b.*\b(meal|meals|food|biryani|pizza|dinner|lunch)\b", re.I)),
    ("PLACE_ORDER", "Blinkit / BigBasket", "https://blinkit.com/s/?q=", re.compile(r"\b(order|buy)\b.*\b(milk|rice|grocery|groceries|vegetables|fruit)\b", re.I)),
    ("PLACE_ORDER", "Tata 1mg / PharmEasy", "https://www.1mg.com/search/all?name=", re.compile(r"\b(order|buy|refill)\b.*\b(medicine|medicines|tablet|tablets|pharmacy|prescription)\b", re.I)),
]
MESSAGE_PATTERNS = [
    ("SEND_MESSAGE", "WhatsApp Web", "https://web.whatsapp.com/", re.compile(r"\b(send|text|message|whatsapp)\b\s+(?:a\s+)?(?:message\s+)?(?:to\s+)?(.+)$", re.I)),
    ("SEND_EMAIL", "Gmail", "https://mail.google.com/mail/u/0/", re.compile(r"\b(send|compose)\s+(?:an?\s+)?email\b(?:\s+to\s+(.+))?$", re.I)),
]
RIDE_PATTERNS = [
    ("BOOK_RIDE", "Rapido / Uber / Ola", "https://www.rapido.bike/", re.compile(r"\b(book|request)\s+(?:a\s+)?(cab|taxi|auto|bike|ride)\b", re.I)),
]
class AgentRouter:
    def __init__(
        self,
        platforms: list[dict[str, Any]],
        nearby_map: list[dict[str, Any]],
        resolve_nearby_fn,
        resolve_direct_fn,
        contacts_service: ContactsCallingService | None = None,
        multilingual_service: MultilingualService | None = None,
    ) -> None:
        self.platforms = platforms
        self.nearby_map = nearby_map
        self.resolve_nearby_fn = resolve_nearby_fn
        self.resolve_direct_fn = resolve_direct_fn
        self.contacts = contacts_service or ContactsCallingService()
        self.multilingual = multilingual_service or MultilingualService()

    def route(self, req: CommandRequest) -> dict[str, Any]:
        raw = (req.command or "").strip()
        ctx = self.multilingual.prepare_context(raw, requested_lang=req.lang)
        lang = ctx.target_lang

        # 1. Authorized calling flow (always requires confirmation unless confirmed=True)
        call_resp = self.contacts.prepare_call_response(raw, language=lang, confirmed=req.confirm)
        if call_resp is not None:
            call_resp["metadata"] = {"multilingual": ctx.__dict__}
            return call_resp

        # 2. High-risk commerce, messaging, and ride actions
        for intent, target, base_url, pattern in COMMERCE_PATTERNS:
            if pattern.search(raw):
                query = quote_plus(raw)
                url = f"{base_url}{query}"
                if not req.confirm:
                    return build_confirmation_response(
                        intent=intent,
                        action=f"Review before placing order on {target}: '{raw}'",
                        target=target,
                        summary="Order preparation requires your confirmation before checkout or payment.",
                        language=lang,
                        details={"command": raw, "policy": "no_auto_purchase"},
                        url=url,
                    )
                return {
                    "status": "success",
                    "intent": intent,
                    "action": f"Opening {target} to complete confirmed order.",
                    "url": url,
                    "language": lang,
                    "requires_confirmation": False,
                    "confirmation_payload": None,
                }

        for intent, target, base_url, pattern in MESSAGE_PATTERNS:
            match = pattern.search(raw)
            if match:
                recipient = (match.group(match.lastindex) or target).strip(" .?!,")
                if not req.confirm:
                    return build_confirmation_response(
                        intent=intent,
                        action=f"Confirm sending via {target} to {recipient}",
                        target=recipient,
                        summary=f"External communication via {target} requires confirmation before dispatch.",
                        language=lang,
                        details={"command": raw, "channel": target},
                        url=base_url,
                    )
                return {
                    "status": "success",
                    "intent": intent,
                    "action": f"Opening {target} for confirmed message to {recipient}.",
                    "url": base_url,
                    "language": lang,
                    "requires_confirmation": False,
                    "confirmation_payload": None,
                }

        for intent, target, base_url, pattern in RIDE_PATTERNS:
            if pattern.search(raw):
                if not req.confirm:
                    return build_confirmation_response(
                        intent=intent,
                        action=f"Confirm ride request on {target}",
                        target=target,
                        summary="Booking a ride requires confirmation before dispatch.",
                        language=lang,
                        details={"command": raw},
                        url=base_url,
                    )
                return {
                    "status": "success",
                    "intent": intent,
                    "action": f"Opening {target} for confirmed ride request.",
                    "url": base_url,
                    "language": lang,
                    "requires_confirmation": False,
                    "confirmation_payload": None,
                }

        # 3. Existing deterministic nearby + platform + direct URL/domain routing
        routed = self.resolve_direct_fn(
            raw,
            multilingual_map=req.multilingual_map,
            area=req.area,
            coords=req.coords,
        )
        routed["language"] = lang
        routed["requires_confirmation"] = False
        routed["confirmation_payload"] = None
        routed["metadata"] = {"multilingual": ctx.__dict__}
        return routed
