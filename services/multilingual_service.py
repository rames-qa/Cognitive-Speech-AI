from __future__ import annotations
import os
import re
from dataclasses import dataclass
from typing import Any
SCRIPT_LANG_MAP = [
    (re.compile(r"[\u0B80-\u0BFF]"), "ta"),
    (re.compile(r"[\u0900-\u097F]"), "hi"),
    (re.compile(r"[\u0C80-\u0CFF]"), "kn"),
    (re.compile(r"[\u0C00-\u0C7F]"), "te"),
    (re.compile(r"[\u0D00-\u0D7F]"), "ml"),
    (re.compile(r"[\u0980-\u09FF]"), "bn"),
    (re.compile(r"[\u0A80-\u0AFF]"), "gu"),
    (re.compile(r"[\u0A00-\u0A7F]"), "pa"),
    (re.compile(r"[\u0600-\u06FF]"), "ar"),
    (re.compile(r"[\u4E00-\u9FFF]"), "zh"),
    (re.compile(r"[\u3040-\u30FF]"), "ja"),
    (re.compile(r"[\uAC00-\uD7AF]"), "ko"),
]
LOCALE_MAP = {
    "en": "en-IN",
    "ta": "ta-IN",
    "hi": "hi-IN",
    "kn": "kn-IN",
    "te": "te-IN",
    "ml": "ml-IN",
    "bn": "bn-IN",
    "mr": "mr-IN",
    "gu": "gu-IN",
    "pa": "pa-IN",
    "ur": "ur-IN",
    "ar": "ar-SA",
    "zh": "zh-CN",
    "ja": "ja-JP",
    "ko": "ko-KR",
    "fr": "fr-FR",
    "de": "de-DE",
    "es": "es-ES",
    "pt": "pt-BR",
    "it": "it-IT",
    "ru": "ru-RU",
}
@dataclass
class MultilingualContext:
    detected_lang: str
    target_lang: str
    locale: str
    provider_mode: str
    translated_text: str | None = None


class MultilingualService:
    def __init__(self) -> None:
        self.translation_provider = os.getenv("TRANSLATION_PROVIDER", "none").lower()
        self.tts_provider = os.getenv("TTS_PROVIDER", "browser").lower()
        self.stt_provider = os.getenv("STT_PROVIDER", "browser").lower()

    def detect_language(self, text: str, fallback: str = "en") -> str:
        cleaned = (text or "").strip()
        if not cleaned:
            return fallback
        for pattern, code in SCRIPT_LANG_MAP:
            if pattern.search(cleaned):
                return code
        return fallback

    def to_locale(self, lang: str) -> str:
        code = (lang or "en").lower().split("-")[0]
        return LOCALE_MAP.get(code, "en-IN")

    def prepare_context(self, text: str, requested_lang: str = "en") -> MultilingualContext:
        detected = self.detect_language(text, fallback=(requested_lang or "en").lower())
        target = (requested_lang or detected or "en").lower()
        return MultilingualContext(
            detected_lang=detected,
            target_lang=target,
            locale=self.to_locale(target),
            provider_mode=f"stt={self.stt_provider},tr={self.translation_provider},tts={self.tts_provider}",
            translated_text=None,
        )

    def build_tts_directive(self, text: str, lang: str = "en") -> dict[str, Any]:
        return {
            "provider": self.tts_provider,
            "lang": lang,
            "locale": self.to_locale(lang),
            "text": text,
        }
