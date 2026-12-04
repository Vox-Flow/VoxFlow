"""İsteğe bağlı yerel TTS (pyttsx3 -> espeak/sapi5/nsss). Paket yoksa kullanılamaz."""

from __future__ import annotations

import logging
from typing import Any

log = logging.getLogger("voxflow.tts")


def select_voice_id(voices: list[Any], language: str) -> str | None:
    """Dil koduna (örn. "tr") uyan ilk sesin id'sini döndürür; yoksa None.

    espeak: id "trk/tr", name "Turkish"; SAPI: id "...TR-TR...", name "... Turkish";
    NSSpeech: id "com.apple.voice.compact.tr-TR.Yelda", languages ["tr_TR"].
    """
    lang = language.lower()
    for v in voices:
        vid = str(getattr(v, "id", "") or "").lower()
        name = str(getattr(v, "name", "") or "").lower()
        langs = [str(x).lower() for x in (getattr(v, "languages", None) or [])]
        tail = vid.rsplit("/", 1)[-1]
        if (
            tail == lang
            or f"{lang}-{lang}" in vid
            or f"{lang}_{lang}" in vid
            or any(x.startswith(lang) for x in langs)
            or (lang == "tr" and "turkish" in name)
        ):
            return str(v.id)
    return None


class Pyttsx3Synthesizer:
    def __init__(self, language: str = "tr") -> None:
        self._engine = None
        self.voice_id: str | None = None
        try:
            import pyttsx3  # type: ignore[import-not-found]

            self._engine = pyttsx3.init()
        except Exception as exc:  # noqa: BLE001 - sürücü yoksa sessiz fallback
            log.info("pyttsx3 başlatılamadı, sessiz fallback: %s", exc)
            return
        try:
            self.voice_id = select_voice_id(self._engine.getProperty("voices"), language)
            if self.voice_id:
                self._engine.setProperty("voice", self.voice_id)
            else:
                log.warning("'%s' için TTS sesi bulunamadı; varsayılan ses kullanılacak.", language)
        except Exception as exc:  # noqa: BLE001 - ses listesi okunamazsa varsayılanla devam
            log.warning("TTS ses seçimi başarısız: %s", exc)

    @property
    def name(self) -> str:
        return "pyttsx3"

    def is_available(self) -> bool:
        return self._engine is not None

    def speak(self, text: str) -> bool:
        if self._engine is None:
            return False
        try:
            self._engine.say(text)
            self._engine.runAndWait()
            return True
        except Exception as exc:  # noqa: BLE001
            log.warning("TTS hatası: %s", exc)
            return False
