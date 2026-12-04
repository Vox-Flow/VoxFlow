"""Nazik emir kipi: "görev ekleyin", "geçmişi gösteriniz".

Gerçek ASR çıktısında sık görülüyor. 2026-12-04'te kaydedilen ilk gerçek komutta
Whisper "görevi ekle"yi "görevi ekleyin" diye yazdı ve niyet `unknown` çıktı —
yani komut metinle çalışıyor, sesle çalışmıyordu.
"""

import pytest

from voice_assistant.adapters.nlu.rule_based import RuleBasedInterpreter
from voice_assistant.config import load_apps, load_sites
from voice_assistant.domain.dialogue import DialogueState
from voice_assistant.domain.schemas import Intent

APPS, SITES = load_apps(), load_sites()


@pytest.fixture
def interp() -> RuleBasedInterpreter:
    return RuleBasedInterpreter(
        {k: v.aliases for k, v in APPS.items()},
        {k: v.aliases for k, v in SITES.items()},
    )


@pytest.mark.parametrize(
    ("metin", "beklenen"),
    [
        ("görev ekleyin", Intent.CREATE_TASK),
        ("görev ekleyiniz", Intent.CREATE_TASK),
        ("bir görev oluşturun", Intent.CREATE_TASK),
        ("spor salonu görevi ekleyin", Intent.CREATE_TASK),
        ("not alın", Intent.CREATE_NOTE),
        ("not alınız", Intent.CREATE_NOTE),
        ("görevleri listeleyin", Intent.LIST_TASKS),
        ("görevlerimi gösterin", Intent.LIST_TASKS),
        ("geçmişi gösterin", Intent.SHOW_HISTORY),
        ("geçmişi gösteriniz", Intent.SHOW_HISTORY),
        ("geçmişi silin", Intent.CLEAR_HISTORY),
        ("geçmişi temizleyin", Intent.CLEAR_HISTORY),
    ],
)
def test_polite_forms_are_understood(interp, metin, beklenen) -> None:  # type: ignore[no-untyped-def]
    assert interp.interpret(metin, DialogueState()).intent == beklenen


@pytest.mark.parametrize(
    ("metin", "beklenen"),
    [
        ("görev ekle", Intent.CREATE_TASK),
        ("not al", Intent.CREATE_NOTE),
        ("görevleri listele", Intent.LIST_TASKS),
        ("geçmişi göster", Intent.SHOW_HISTORY),
        ("geçmişi sil", Intent.CLEAR_HISTORY),
    ],
)
def test_plain_forms_still_work(interp, metin, beklenen) -> None:  # type: ignore[no-untyped-def]
    """Ek isteğe bağlı; mevcut yalın kip davranışı değişmemeli."""
    assert interp.interpret(metin, DialogueState()).intent == beklenen


def test_polite_suffix_does_not_swallow_content(interp) -> None:
    """Başlık, ekin bir parçası sanılmamalı."""
    res = interp.interpret("matematik ödevi görevi ekleyin", DialogueState())
    assert res.intent == Intent.CREATE_TASK
    assert res.parameters.get("title") == "matematik ödevi"


def test_unrelated_words_ending_in_suffix_are_not_commands(interp) -> None:
    """Yanlış pozitif koruması: ek, rastgele kelimeleri komuta çevirmemeli."""
    for metin in ("bugün çok yorgunum", "canım sıkılıyor", "benim"):
        assert interp.interpret(metin, DialogueState()).intent in (
            Intent.UNKNOWN,
            Intent.UNSUPPORTED,
        )
