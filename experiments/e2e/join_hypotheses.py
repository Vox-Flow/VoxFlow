"""ASR hipotezlerini NLU altın etiketleriyle birleştirir (uçtan uca sesli ölçüm, #67/#41).

`eval_wer.py --emit-hyp` satır başına {sample_id, transcript, hypothesis} yazar ve
sample_id ses manifestinden gelir (`spk_02_s01_V007_t01`). `eval_pipeline.py` ise
niyet/slot altın etiketlerini ister ve bunlar NLU manifestindedir (`nlu_v2_007`).
Aradaki köprü budur: V numarası üzerinden eşleştirip NLU satırına `hypothesis`
alanını ekler.

Kullanım:
  uv run python experiments/e2e/join_hypotheses.py \
      spk_02_hyp.jsonl datasets/manifests/nlu_test_v2.jsonl -o spk_02_e2e.jsonl
  uv run python experiments/e2e/eval_pipeline.py spk_02_e2e.jsonl --text-field hypothesis

Eşleşmeyen satırlar sessizce düşürülmez; sayıları stderr'e yazılır ve eksik kayıt
varsa çıkış kodu 1 olur (ölçüm kapsamı yanlışlıkla daralmasın).

Bkz. docs/evaluation_protocol.md
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

#: Ses manifestindeki sample_id içinde cümle kimliği ve tekrar numarası:
#: spk_02_s01_**V007**_t**01**
CUMLE_VE_TEKRAR = re.compile(r"_V(\d+)(?:_t(\d+))?$")


def cumle_no(sample_id: str) -> str | None:
    """Ses sample_id'sinden cümle numarasını çıkarır ('spk_02_s01_V007_t01' -> '007')."""
    m = CUMLE_VE_TEKRAR.search(sample_id)
    return m.group(1) if m else None


def tekrar_no(sample_id: str) -> int:
    """Tekrar numarasını çıkarır; yoksa 1 sayılır (RecordingSession.next_take ile uyumlu)."""
    m = CUMLE_VE_TEKRAR.search(sample_id)
    return int(m.group(2)) if m and m.group(2) else 1


def nlu_no(sample_id: str) -> str | None:
    """NLU sample_id'sinden cümle numarasını çıkarır ('nlu_v2_007' -> '007')."""
    m = re.search(r"_(\d+)$", sample_id)
    return m.group(1) if m else None


def oku(path: Path) -> list[dict]:  # type: ignore[type-arg]
    return [
        json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()
    ]


def birlestir(
    hipotezler: list[dict],  # type: ignore[type-arg]
    nlu_satirlari: list[dict],  # type: ignore[type-arg]
) -> tuple[list[dict], list[str], list[str], list[str]]:  # type: ignore[type-arg]
    """NLU satırlarına `hypothesis` ekler.

    Döner: (birleşmiş satırlar, eşleşmeyen ses kimlikleri, sesi olmayan NLU
    kimlikleri, kullanılmayan önceki çekimler).

    Aynı cümlenin birden çok çekimi (t01, t02, …) varsa **en yüksek tekrar
    numarası** kullanılır: `RecordingSession.next_take` tekrar numarasını
    1'den artırır (`record` komutunda "t" ile yeniden kayıt), yani en son
    çekim kabul edilen kayıttır, ilki değil. Önceki çekimler yine de
    bildirilir — hangi kaydın ölçüme girmediği görünür olmalı.

    (İremsu Pala'nın #99 incelemesinde yakaladığı kusur: önceki sürüm ilk
    çekimi tutuyor, reddedilen kaydı ölçüyordu.)
    """
    hyp_by_no: dict[str, dict] = {}  # type: ignore[type-arg]
    eslesmeyen_ses: list[str] = []
    onceki_cekimler: list[str] = []
    for h in hipotezler:
        no = cumle_no(h["sample_id"])
        if no is None:
            eslesmeyen_ses.append(h["sample_id"])
            continue
        mevcut = hyp_by_no.get(no)
        if mevcut is None or tekrar_no(h["sample_id"]) > tekrar_no(mevcut["sample_id"]):
            if mevcut is not None:
                onceki_cekimler.append(mevcut["sample_id"])
            hyp_by_no[no] = h
        else:
            onceki_cekimler.append(h["sample_id"])

    birlesmis: list[dict] = []  # type: ignore[type-arg]
    sessiz: list[str] = []
    for satir in nlu_satirlari:
        no = nlu_no(satir["sample_id"])
        h = hyp_by_no.pop(no, None) if no is not None else None
        if h is None:
            sessiz.append(satir["sample_id"])
            continue
        yeni = dict(satir)
        yeni["hypothesis"] = h["hypothesis"]
        yeni["asr_sample_id"] = h["sample_id"]
        if "transcript" in h:
            yeni["asr_transcript"] = h["transcript"]
        birlesmis.append(yeni)

    eslesmeyen_ses.extend(h["sample_id"] for h in hyp_by_no.values())
    return birlesmis, sorted(eslesmeyen_ses), sessiz, sorted(onceki_cekimler)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("hypotheses", type=Path, help="eval_wer.py --emit-hyp çıktısı")
    ap.add_argument("nlu_manifest", type=Path, help="altın etiketler, örn. nlu_test_v2.jsonl")
    ap.add_argument("-o", "--out", type=Path, required=True)
    a = ap.parse_args()

    birlesmis, eslesmeyen_ses, sessiz, onceki_cekimler = birlestir(
        oku(a.hypotheses), oku(a.nlu_manifest)
    )
    a.out.write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in birlesmis), encoding="utf-8"
    )
    print(f"{len(birlesmis)} satır yazıldı: {a.out}", file=sys.stderr)

    if eslesmeyen_ses:
        print(
            f"UYARI: {len(eslesmeyen_ses)} ses kaydı NLU manifestinde karşılık bulamadı: "
            + ", ".join(eslesmeyen_ses[:5])
            + ("…" if len(eslesmeyen_ses) > 5 else ""),
            file=sys.stderr,
        )
    if onceki_cekimler:
        print(
            f"NOT: {len(onceki_cekimler)} önceki çekim ölçüme alınmadı "
            "(cümle başına en son/en yüksek tekrar numarası kullanılır): "
            + ", ".join(onceki_cekimler[:5])
            + ("…" if len(onceki_cekimler) > 5 else ""),
            file=sys.stderr,
        )
    if sessiz:
        print(
            f"EKSİK: {len(sessiz)} cümlenin ses kaydı yok: "
            + ", ".join(sessiz[:5])
            + ("…" if len(sessiz) > 5 else ""),
            file=sys.stderr,
        )
        print(
            "Ölçüm bu cümleleri kapsamaz; raporda kapsam olarak yazılmalıdır.",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
