"""ASR alan bağlamı (initial_prompt): dil ve sızıntı koruması.

2026-12-04 ölçümü: prompt yalnızca uygulama/site adlarından oluştuğunda Whisper
İngilizceye kayıyordu ("spor salonu" → "sports alanı"). Türkçe örnek cümleler
öne alınınca düzeldi. Bu testler o kazanımı ve ölçüm dürüstlüğünü korur.
"""

import json
from pathlib import Path

from voice_assistant.adapters.platforms.launcher import AllowlistLauncher
from voice_assistant.config import load_apps, load_sites
from voice_assistant.services.text_utils import normalize
from voice_assistant.wiring import COMMAND_EXAMPLES, build_asr_prompt

ROOT = Path(__file__).resolve().parents[2]
LAUNCHER = AllowlistLauncher(load_apps(), load_sites())


def test_prompt_starts_with_turkish_examples_not_names() -> None:
    """Ad listesi başa gelirse model İngilizceye kayıyor."""
    prompt = build_asr_prompt(LAUNCHER)
    assert prompt.startswith("Türkçe")
    assert prompt.index(COMMAND_EXAMPLES[0]) < prompt.index("firefox")


def test_prompt_includes_allowlist_names() -> None:
    """Adlar yine gerekli: 'firefox aç' komutunda özel adın doğru yazılması için."""
    prompt = build_asr_prompt(LAUNCHER)
    assert "firefox" in prompt
    assert "youtube" in prompt


def test_name_list_is_bounded() -> None:
    """Uzun ad listesi Türkçe bağlamı bastırıyor."""
    prompt = build_asr_prompt(LAUNCHER, max_names=3)
    kuyruk = prompt.split("Uygulama ve site adları:")[1]
    assert kuyruk.count(",") <= 2


def test_examples_do_not_leak_evaluation_sentences() -> None:
    """Test cümlesini prompt'a koymak ölçümü geçersiz kılar."""
    kume = set()
    for ad in ("nlu_dev_v1.jsonl", "nlu_test_v2.jsonl"):
        yol = ROOT / "datasets" / "manifests" / ad
        for satir in yol.read_text(encoding="utf-8").splitlines():
            if satir.strip():
                kume.add(normalize(json.loads(satir)["utterance"]))
    sizan = [e for e in COMMAND_EXAMPLES if normalize(e) in kume]
    assert not sizan, f"prompt değerlendirme cümlesi içeriyor: {sizan}"
