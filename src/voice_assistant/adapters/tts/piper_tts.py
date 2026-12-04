"""İsteğe bağlı yerel nöral TTS: Piper (ONNX). Paket ya da model yoksa kullanılamaz.

Model dosyası (`*.onnx` + yanındaki `*.onnx.json`) kullanıcı tarafından indirilir ve
`config/app.json` → `tts.model_path` ile gösterilir. Kod hiçbir şey indirmez, ağa çıkmaz.
Ses, `sounddevice` ile çalınır (audio extras); o da yoksa sessiz fallback.
"""

from __future__ import annotations

import logging
from collections.abc import Callable, Iterable
from pathlib import Path
from typing import Any, Protocol

log = logging.getLogger("voxflow.tts")


class _Voice(Protocol):
    """piper.PiperVoice'un kullanılan alt kümesi (test için sahte nesne geçirilebilir)."""

    def synthesize(self, text: str) -> Iterable[Any]: ...


Player = Callable[[Any, int], None]  # (int16 numpy dizisi, örnekleme hızı) -> None


def _default_player(samples: Any, sample_rate: int) -> None:
    import sounddevice as sd  # type: ignore[import-not-found]

    sd.play(samples, samplerate=sample_rate, blocking=True)


def load_piper_voice(model_path: Path) -> _Voice:
    """Piper modelini yükler; paket veya dosya yoksa ImportError/FileNotFoundError fırlatır."""
    from piper import PiperVoice  # type: ignore[import-not-found]

    if not model_path.is_file():
        raise FileNotFoundError(model_path)
    if not model_path.with_suffix(model_path.suffix + ".json").is_file():
        raise FileNotFoundError(f"{model_path}.json (Piper model yapılandırması)")
    return PiperVoice.load(str(model_path))  # type: ignore[no-any-return]


class PiperSynthesizer:
    def __init__(
        self,
        model_path: Path | None,
        *,
        voice: _Voice | None = None,
        player: Player | None = None,
    ) -> None:
        self._voice: _Voice | None = voice
        self._player = player or _default_player
        self.model_path = model_path
        if self._voice is None and model_path is not None:
            try:
                self._voice = load_piper_voice(model_path)
            except ImportError:
                log.info("piper-tts kurulu değil, sessiz fallback: uv sync --extra tts-piper")
            except FileNotFoundError as exc:
                log.warning("Piper model dosyası yok: %s", exc)
            except Exception as exc:  # noqa: BLE001 - bozuk model vb.
                log.warning("Piper başlatılamadı: %s", exc)

    @property
    def name(self) -> str:
        return "piper"

    def is_available(self) -> bool:
        return self._voice is not None

    def speak(self, text: str) -> bool:
        if self._voice is None or not text.strip():
            return False
        try:
            import numpy as np  # audio extras

            chunks = list(self._voice.synthesize(text))
            if not chunks:
                return False
            rate = int(chunks[0].sample_rate)
            audio = np.concatenate([c.audio_int16_array for c in chunks])
            self._player(audio, rate)
            return True
        except Exception as exc:  # noqa: BLE001
            log.warning("Piper TTS hatası: %s", exc)
            return False
