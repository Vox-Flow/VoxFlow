"""ASR hipotezi ↔ NLU altın etiketi birleştirmesi (#67 uçtan uca sesli ölçüm)."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments" / "e2e"))

from join_hypotheses import birlestir, cumle_no, nlu_no  # noqa: E402


def _nlu(no: str, utterance: str = "metin") -> dict:  # type: ignore[type-arg]
    return {
        "sample_id": f"nlu_v2_{no}",
        "utterance": utterance,
        "intent": "create_task",
        "slots": {},
        "dialogue_context": None,
    }


def _hyp(sid: str, hypothesis: str) -> dict:  # type: ignore[type-arg]
    return {"sample_id": sid, "transcript": "altın", "hypothesis": hypothesis}


def test_cumle_no_ses_kimliginden_V_numarasini_alir() -> None:
    assert cumle_no("spk_02_s01_V007_t01") == "007"
    assert cumle_no("spk_01_s01_V013_t02") == "013"
    assert cumle_no("spk_02_s01_V036") == "036"
    assert cumle_no("gurultu_kaydi") is None


def test_nlu_no_son_sayiyi_alir() -> None:
    assert nlu_no("nlu_v2_007") == "007"
    assert nlu_no("bozuk") is None


def test_hipotez_altin_etiketle_eslesir() -> None:
    birlesmis, eslesmeyen, sessiz, yinelenen = birlestir(
        [_hyp("spk_02_s01_V001_t01", "spor salonu görevi ekle")],
        [_nlu("001")],
    )
    assert (eslesmeyen, sessiz, yinelenen) == ([], [], [])
    (satir,) = birlesmis
    assert satir["hypothesis"] == "spor salonu görevi ekle"
    assert satir["asr_sample_id"] == "spk_02_s01_V001_t01"
    assert satir["asr_transcript"] == "altın"
    assert satir["intent"] == "create_task"  # altın etiket korunur


def test_ayni_cumlenin_ikinci_cekimi_yok_sayilir() -> None:
    """t01 ve t02 varsa ilki kullanılır; cümle başına tek sonuç."""
    birlesmis, eslesmeyen, sessiz, yinelenen = birlestir(
        [_hyp("spk_01_s01_V003_t01", "birinci"), _hyp("spk_01_s01_V003_t02", "ikinci")],
        [_nlu("003")],
    )
    assert len(birlesmis) == 1
    assert birlesmis[0]["hypothesis"] == "birinci"
    assert yinelenen == ["spk_01_s01_V003_t02"]
    assert (eslesmeyen, sessiz) == ([], [])


def test_sesi_olmayan_cumle_eksik_olarak_bildirilir() -> None:
    """Kapsam sessizce daralmasın: 36 cümlenin 14'ü kaydedildiyse 22'si raporlanır."""
    birlesmis, eslesmeyen, sessiz, _ = birlestir(
        [_hyp("spk_01_s01_V001_t01", "bir")],
        [_nlu("001"), _nlu("002"), _nlu("003")],
    )
    assert len(birlesmis) == 1
    assert sessiz == ["nlu_v2_002", "nlu_v2_003"]
    assert eslesmeyen == []


def test_nlu_karsiligi_olmayan_ses_bildirilir() -> None:
    birlesmis, eslesmeyen, sessiz, _ = birlestir(
        [_hyp("spk_02_s01_V099_t01", "fazlalık"), _hyp("gurultu", "tanımsız")],
        [_nlu("001")],
    )
    assert birlesmis == []
    assert eslesmeyen == ["gurultu", "spk_02_s01_V099_t01"]
    assert sessiz == ["nlu_v2_001"]


def test_bos_cumle_hipotezi_korunur() -> None:
    """Boş söyleyiş ölçümün parçası (docs/recording_sentences_v2_tr.md); atılmaz."""
    birlesmis, _, sessiz, _ = birlestir([_hyp("spk_02_s01_V031_t01", "")], [_nlu("031")])
    assert sessiz == []
    assert birlesmis[0]["hypothesis"] == ""
