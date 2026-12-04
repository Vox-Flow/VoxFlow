"""pyttsx3 adaptörünün dil eşleştirmesi (motor olmadan, saf fonksiyon)."""

from types import SimpleNamespace

from voice_assistant.adapters.tts.pyttsx3_tts import select_voice_id


def _v(id: str, name: str = "", languages: list[str] | None = None) -> SimpleNamespace:
    return SimpleNamespace(id=id, name=name, languages=languages or [])


def test_espeak_turkish_selected_over_default_english() -> None:
    voices = [_v("gmw/en", "English"), _v("trk/tk", "Turkmen"), _v("trk/tr", "Turkish")]
    assert select_voice_id(voices, "tr") == "trk/tr"


def test_turkmen_is_not_confused_with_turkish() -> None:
    assert select_voice_id([_v("trk/tk", "Turkmen")], "tr") is None


def test_sapi_and_nsspeech_ids() -> None:
    sapi = _v(r"HKEY\...\TTS_MS_TR-TR_TOLGA_11.0", "Microsoft Tolga")
    nss = _v("com.apple.voice.compact.tr-TR.Yelda", "Yelda", ["tr_TR"])
    assert select_voice_id([_v("gmw/en"), sapi], "tr") == sapi.id
    assert select_voice_id([_v("gmw/en"), nss], "tr") == nss.id


def test_no_match_returns_none() -> None:
    assert select_voice_id([_v("gmw/en", "English")], "tr") is None
