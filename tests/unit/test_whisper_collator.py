"""Whisper eğitim toplayıcısı: etiket hizalaması.

Bu testin varlık sebebi somut: 2026-11-28 uyarlama koşusunda model tabandan
**kötü** çıktı (WER 0,2586 → 0,3035) ve başlangıç kaybı 6,38 ölçüldü. Sebep,
`<|startoftranscript|>` belirtecinin etiketlerden atılmamasıydı — kontrol
`bos_token_id` (50257) ile yapılıyordu, oysa etiketler `decoder_start_token_id`
(50258) ile başlıyor.

Torch/transformers gerektirmez: tensör davranışı küçük bir sahte sınıfla
taklit edilir, böylece CI'ın öntanımlı ortamında da koşar.
"""

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments" / "asr"))

from train_whisper import make_collator  # noqa: E402

# Gerçek openai/whisper-base değerleri (config.json'dan doğrulandı)
DECODER_START = 50258  # <|startoftranscript|>
BOS = 50257  # <|endoftext|> — başlangıç belirteci DEĞİL
TR, TRANSCRIBE, NOTS, EOT = 50268, 50360, 50363, 50257


class FakeTensor:
    """İki boyutlu küçük bir tam sayı matrisi; yalnızca kullanılan işlemler."""

    def __init__(self, rows: list[list[int]]) -> None:
        self.rows = [list(r) for r in rows]

    def __getitem__(self, key):  # type: ignore[no-untyped-def]
        if isinstance(key, tuple):
            _, col = key
            if isinstance(col, slice):  # labels[:, 1:] — sütun dilimi
                return FakeTensor([r[col] for r in self.rows])
            return FakeColumn([r[col] for r in self.rows])
        if isinstance(key, slice):
            return self
        return self.rows[key]

    def masked_fill(self, mask, value):  # type: ignore[no-untyped-def]
        return FakeTensor(
            [
                [value if m else v for v, m in zip(row, mrow, strict=True)]
                for row, mrow in zip(self.rows, mask.rows, strict=True)
            ]
        )


class FakeColumn:
    def __init__(self, values: list[int]) -> None:
        self.values = values

    def __eq__(self, other):  # type: ignore[no-untyped-def]
        return FakeBool([v == other for v in self.values])


class FakeBool:
    def __init__(self, values: list[bool]) -> None:
        self.values = values

    def all(self) -> bool:
        return all(self.values)


class FakeMask:
    def __init__(self, rows: list[list[int]]) -> None:
        self.rows = rows

    def ne(self, value):  # type: ignore[no-untyped-def]
        return FakeMask([[v != value for v in row] for row in self.rows])


class FakePadded(dict):  # type: ignore[type-arg]
    def __init__(self, ids: FakeTensor, mask: FakeMask) -> None:
        super().__init__(input_ids=ids)
        self.attention_mask = mask


class FakeProcessor:
    """`labels` dizilerini aynen döndürür; padding yok (eşit uzunluk)."""

    class _Tokenizer:
        def pad(self, items, return_tensors=None):  # type: ignore[no-untyped-def]
            rows = [i["input_ids"] for i in items]
            mask = FakeMask([[1] * len(r) for r in rows])
            return FakePadded(FakeTensor(rows), mask)

    class _FeatureExtractor:
        def pad(self, items, return_tensors=None):  # type: ignore[no-untyped-def]
            return {}

    tokenizer = _Tokenizer()
    feature_extractor = _FeatureExtractor()


def _labels(collator, rows):  # type: ignore[no-untyped-def]
    feats = [{"input_features": None, "labels": r} for r in rows]
    return collator(feats)["labels"].rows


ORNEK = [
    [DECODER_START, TR, TRANSCRIBE, NOTS, 100, 200, EOT],
    [DECODER_START, TR, TRANSCRIBE, NOTS, 300, 400, EOT],
]


def test_start_of_transcript_is_stripped_from_labels() -> None:
    """Atılmazsa çözücü girdisi iki kez başlar ve kayıp şişer (#63)."""
    out = _labels(make_collator(FakeProcessor(), DECODER_START), ORNEK)
    assert all(row[0] != DECODER_START for row in out)
    assert out[0] == [TR, TRANSCRIBE, NOTS, 100, 200, EOT]


def test_bos_token_id_would_not_have_stripped_it() -> None:
    """Regresyon kaydı: eski kod bu kimliği kullanıyordu ve hiç eşleşmiyordu."""
    out = _labels(make_collator(FakeProcessor(), BOS), ORNEK)
    assert all(row[0] == DECODER_START for row in out), (
        "bos_token_id ile kontrol başlangıç belirtecini atmaz — düzeltmenin sebebi budur"
    )


def test_labels_without_start_token_are_left_alone() -> None:
    rows = [[TR, TRANSCRIBE, NOTS, 100, EOT], [TR, TRANSCRIBE, NOTS, 200, EOT]]
    out = _labels(make_collator(FakeProcessor(), DECODER_START), rows)
    assert out == rows


def test_mixed_batch_is_not_stripped() -> None:
    """Yalnızca bir satırda başlangıç belirteci varsa hiçbiri kırpılmaz."""
    rows = [[DECODER_START, TR, 100, EOT], [TR, TRANSCRIBE, 200, EOT]]
    out = _labels(make_collator(FakeProcessor(), DECODER_START), rows)
    assert out == rows
