"""Piper adaptörü: paket/model olmadan sahte sesle davranış testi."""

from pathlib import Path
from types import SimpleNamespace

import pytest

from voice_assistant.adapters.tts.piper_tts import PiperSynthesizer
from voice_assistant.config import AppConfig
from voice_assistant.wiring import build_tts

np = pytest.importorskip("numpy")  # audio extras yoksa bu dosya atlanır


class FakeVoice:
    def __init__(self, chunks: int = 2, fail: bool = False) -> None:
        self.chunks, self.fail, self.texts = chunks, fail, []

    def synthesize(self, text: str):  # type: ignore[no-untyped-def]
        self.texts.append(text)
        if self.fail:
            raise RuntimeError("onnx hatası")
        for i in range(self.chunks):
            yield SimpleNamespace(
                sample_rate=22050, audio_int16_array=np.full(100, i, dtype=np.int16)
            )


def test_speak_concatenates_chunks_and_plays() -> None:
    played = []
    tts = PiperSynthesizer(None, voice=FakeVoice(), player=lambda a, r: played.append((a, r)))
    assert tts.is_available() and tts.name == "piper"
    assert tts.speak("Merhaba") is True
    ((audio, rate),) = played
    assert rate == 22050 and audio.shape == (200,) and audio.dtype == np.int16


def test_empty_text_and_errors_return_false() -> None:
    tts = PiperSynthesizer(None, voice=FakeVoice(), player=lambda a, r: None)
    assert tts.speak("   ") is False
    bad = PiperSynthesizer(None, voice=FakeVoice(fail=True), player=lambda a, r: None)
    assert bad.speak("x") is False


def test_missing_model_is_silent_fallback(tmp_path: Path) -> None:
    tts = PiperSynthesizer(tmp_path / "yok.onnx")
    assert not tts.is_available()
    assert tts.speak("x") is False


def test_wiring_falls_back_without_model_path() -> None:
    warnings: list[str] = []
    tts = build_tts(AppConfig(tts={"provider": "piper"}), warnings)
    assert tts.name == "console" and any("model_path" in w for w in warnings)


def test_wiring_falls_back_when_model_missing(tmp_path: Path) -> None:
    warnings: list[str] = []
    cfg = AppConfig(tts={"provider": "piper", "model_path": str(tmp_path / "yok.onnx")})
    tts = build_tts(cfg, warnings)
    assert tts.name == "console" and any("Piper" in w for w in warnings)
