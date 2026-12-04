"""experiments/asr/validate_manifest.py için smoke test (sentetik manifest)."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments" / "asr"))

from validate_manifest import validate  # noqa: E402

ROW = {
    "sample_id": "x1",
    "audio_path": "datasets/audio/spk_01/0001.wav",
    "transcript": "görevleri listele",
    "speaker_id": "spk_01",
    "language": "tr",
    "duration_s": 1.5,
    "split": "train",
    "source": "team",
    "consent_or_license": "team_consent_v1",
    "quality_flags": ["ok"],
}


def _write(tmp_path: Path, rows: list[dict]) -> Path:  # type: ignore[type-arg]
    p = tmp_path / "m.jsonl"
    p.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows), encoding="utf-8")
    return p


def test_synthetic_example_manifest_is_valid() -> None:
    rep = validate([ROOT / "datasets/manifests/asr_synthetic_example.jsonl"])
    assert rep.ok, rep.errors
    assert rep.n == 2


def test_speaker_leak_detected(tmp_path: Path) -> None:
    rows = [ROW, {**ROW, "sample_id": "x2", "split": "test"}]
    rep = validate([_write(tmp_path, rows)])
    assert any("sızıntı" in e for e in rep.errors)


def test_missing_consent_is_error(tmp_path: Path) -> None:
    rep = validate([_write(tmp_path, [{**ROW, "consent_or_license": ""}])])
    assert any("consent" in e for e in rep.errors)


def test_duplicate_id_and_bad_split(tmp_path: Path) -> None:
    rep = validate([_write(tmp_path, [ROW, {**ROW, "split": "dev"}])])
    assert any("tekrar eden" in e for e in rep.errors)
    assert any("split" in e for e in rep.errors)


def test_check_files_reports_missing_audio(tmp_path: Path) -> None:
    rep = validate([_write(tmp_path, [ROW])], check_files=True)
    assert any("ses dosyası yok" in e for e in rep.errors)


def test_sentence_leak_is_error_when_speakers_unknown(tmp_path: Path) -> None:
    """FLEURS gibi kimliksiz kaynakta bağımsızlığın tek kanıtı cümle ayrıklığı."""
    rows = [
        {**ROW, "sample_id": "a1", "speaker_id": "unknown", "split": "train"},
        {**ROW, "sample_id": "a2", "speaker_id": "unknown", "split": "test"},
    ]
    rep = validate([_write(tmp_path, rows)])
    assert not rep.ok
    assert any("cümle sızıntısı" in e for e in rep.errors)


def test_sentence_leak_is_warning_when_speakers_are_disjoint(tmp_path: Path) -> None:
    """Kendi kayıtlarımızda aynı cümleyi farklı kişiye okutmak kasıtlı (#17 protokolü)."""
    rows = [
        {**ROW, "sample_id": "a1", "speaker_id": "spk_01", "split": "train"},
        {**ROW, "sample_id": "a2", "speaker_id": "spk_02", "split": "test"},
    ]
    rep = validate([_write(tmp_path, rows)])
    assert rep.ok, rep.errors
    assert any("cümle sızıntısı" in w for w in rep.warnings)


def test_sentence_leak_is_case_and_space_insensitive(tmp_path: Path) -> None:
    rows = [
        {**ROW, "sample_id": "a1", "speaker_id": "unknown", "split": "train"},
        {
            **ROW,
            "sample_id": "a2",
            "speaker_id": "unknown",
            "split": "test",
            "transcript": "  Görevleri Listele  ",
        },
    ]
    rep = validate([_write(tmp_path, rows)])
    assert any("cümle sızıntısı" in e for e in rep.errors)


def test_distinct_sentences_do_not_trigger_leak(tmp_path: Path) -> None:
    rows = [
        {**ROW, "sample_id": "a1", "speaker_id": "spk_01", "split": "train"},
        {
            **ROW,
            "sample_id": "a2",
            "speaker_id": "spk_02",
            "split": "test",
            "transcript": "geçmişi göster",
        },
    ]
    rep = validate([_write(tmp_path, rows)])
    assert rep.ok, rep.errors


def test_unknown_speaker_warns_instead_of_failing(tmp_path: Path) -> None:
    """FLEURS kimlik vermiyor: sızıntı denetimi atlanır ama sessizce değil."""
    rows = [
        {**ROW, "sample_id": "a1", "speaker_id": "unknown", "split": "train"},
        {
            **ROW,
            "sample_id": "a2",
            "speaker_id": "unknown",
            "split": "test",
            "transcript": "geçmişi göster",
        },
    ]
    rep = validate([_write(tmp_path, rows)])
    assert rep.ok, rep.errors
    assert any("DOĞRULANAMADI" in w for w in rep.warnings)


def test_config_label_handles_path_outside_repo() -> None:
    """Depo dışı config yolu eğitim BİTTİKTEN sonra çökmeye yol açıyordu (Kaggle)."""
    from train_whisper import ROOT, config_label

    ici = ROOT / "experiments" / "asr" / "configs" / "whisper_base_ft.yaml"
    assert config_label(ici) == "experiments/asr/configs/whisper_base_ft.yaml"

    disi = Path("/tmp/baska/yer/config.yaml")
    assert config_label(disi) == str(disi)
