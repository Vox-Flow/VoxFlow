# VoxFlow — Whisper base Türkçe uyarlaması (Kaggle GPU)
# Tek hücre. Gereken: Settings > Accelerator = GPU T4 x2 (ya da P100), Internet = On.
#
# Ne yapar: depoyu klonlar -> FLEURS tr indirir -> manifestleri üretir ->
# TABAN WER ölçer -> uyarlar -> CT2'ye çevirir -> UYARLAMA SONRASI WER ölçer.
# İki sayı aynı dondurulmuş test kümesinde, aynı betikle üretilir.

import json
import os
import shlex
import subprocess
import sys
import time

BASLA = time.time()


def kos(cmd, cwd=None, kritik=True):
    """Komutu kabuk olmadan çalıştırır (shell=False, sabit argv) — D maddesi."""
    print(f"\n$ {cmd}\n", flush=True)
    r = subprocess.run(shlex.split(cmd), cwd=cwd, check=False)  # noqa: S603
    if r.returncode != 0 and kritik:
        raise SystemExit(f"Komut başarısız (çıkış {r.returncode}): {cmd}")
    return r.returncode


# ---------------------------------------------------------------- 0. Ortam
print("=" * 70)
kos("nvidia-smi --query-gpu=name,memory.total,memory.free --format=csv", kritik=False)

REPO = "/kaggle/working/VoxFlow"
if not os.path.isdir(REPO):
    kos(
        "git clone --depth 1 -b develop https://github.com/Vox-Flow/VoxFlow.git",
        cwd="/kaggle/working",
    )
os.chdir(REPO)
sys.path.insert(0, f"{REPO}/src")
sys.path.insert(0, f"{REPO}/experiments/asr")

kos(
    "pip -q install 'transformers>=4.45,<5' 'datasets[audio]' jiwer evaluate accelerate "
    "soundfile pyyaml faster-whisper ctranslate2"
)

# ---------------------------------------------------------- 1. FLEURS indir
HAM = "/kaggle/working/fleurs_tr"  # repo dışında: yeniden klonlamak veriyi silmesin
SES = "/kaggle/working/fleurs_audio"
os.makedirs(HAM, exist_ok=True)
B = "https://huggingface.co/datasets/google/fleurs/resolve/main/data/tr_tr"
for ad in ("train.tsv", "dev.tsv", "test.tsv"):
    if not os.path.exists(f"{HAM}/{ad}"):
        kos(f"curl -sL -o {HAM}/{ad} {B}/{ad}")
for ad in ("train.tar.gz", "dev.tar.gz", "test.tar.gz"):
    if not os.path.exists(f"{HAM}/{ad}") and not os.path.isdir(f"{HAM}/{ad[:-7]}"):
        kos(f"curl -sL -o {HAM}/{ad} {B}/audio/{ad}")

# ------------------------------------------------- 2. Manifestler (ADR-011)
# prepare_fleurs.py float32 WAV'ı PCM-16'ya çevirir, protokol şemasında manifest yazar.
# Süre sınırı YALNIZCA eğitim bölmesine uygulanır. İlk koşuda hepsine
# uygulanmıştı ve test kümesi 743 -> 579 örneğe düştü; o zaman sonuç Helin'in
# ve yerel koşunun sayılarıyla karşılaştırılamaz hâle geliyor.
kos(
    f"python experiments/asr/prepare_fleurs.py --dataset-dir {HAM} "
    f"--audio-root {SES} --splits train --max-hours 2"
)
kos(
    f"python experiments/asr/prepare_fleurs.py --dataset-dir {HAM} "
    f"--audio-root {SES} --splits dev test"
)
kos(
    "python experiments/asr/validate_manifest.py "
    "datasets/manifests/asr_train_real.jsonl datasets/manifests/asr_val_real.jsonl "
    "datasets/manifests/asr_test_real.jsonl --check-files"
)

# --------------------------------------------- 3. Model ağırlıklarını indir
# train_whisper.py local_files_only=True kullanıyor; önce önbelleğe alalım.
from huggingface_hub import snapshot_download  # noqa: E402

# İKİ AYRI model gerekiyor ve ikisi de yerelde olmalı (local_files_only=True):
#   openai/whisper-base          -> eğitim (transformers)
#   Systran/faster-whisper-base  -> ölçüm (faster-whisper/CTranslate2)
# İlk koşuda yalnızca birincisi indirilmişti ve taban ölçümü "model yok" diye düştü.
for depo in ("openai/whisper-base", "Systran/faster-whisper-base"):
    snapshot_download(depo)
    print(f"{depo} önbellekte")

# --------------------------------------------------------- 4. TABAN ölçümü
print("\n" + "=" * 70 + "\nTABAN WER (uyarlama öncesi)\n" + "=" * 70, flush=True)
kos(
    "python experiments/asr/eval_wer.py datasets/manifests/asr_test_real.jsonl "
    "--model base --device cuda --compute-type float16 "
    "--report experiments/reports/kaggle_taban.md "
    "--emit-hyp /kaggle/working/hyp_taban.jsonl"
)

# --------------------------------------------------------------- 5. Eğitim
# Kaggle T4/P100 16 GB: yerel 4 GB kart için yazılmış değerler olduğu gibi sığar.
print("\n" + "=" * 70 + "\nUYARLAMA\n" + "=" * 70, flush=True)
kos(
    "python experiments/asr/train_whisper.py experiments/asr/configs/whisper_base_ft.yaml --dry-run"
)
kos(
    "python experiments/asr/train_whisper.py experiments/asr/configs/whisper_base_ft.yaml "
    "--output /kaggle/working/run"
)

# ----------------------------------------------------------- 6. CT2 + ölçüm
print("\n" + "=" * 70 + "\nCT2 DÖNÜŞÜMÜ + UYARLAMA SONRASI WER\n" + "=" * 70, flush=True)
kos(
    "python experiments/asr/convert_to_ct2.py --model /kaggle/working/run/final "
    "--output /kaggle/working/ct2 --force"
)
kos(
    "python experiments/asr/eval_wer.py datasets/manifests/asr_test_real.jsonl "
    "--model /kaggle/working/ct2 --device cuda --compute-type float16 "
    "--report experiments/reports/kaggle_uyarlanmis.md "
    "--emit-hyp /kaggle/working/hyp_uyarlanmis.jsonl"
)

# --------------------------------------------------------------- 7. Karşılaştırma
print("\n" + "=" * 70 + "\nSONUÇ\n" + "=" * 70)


def oku(yol):
    try:
        metin = open(yol, encoding="utf-8").read()
        import re

        w = re.search(r"WER[^0-9]*([0-9.]+)", metin)
        c = re.search(r"CER[^0-9]*([0-9.]+)", metin)
        return (w.group(1) if w else "?"), (c.group(1) if c else "?")
    except OSError:
        return "?", "?"


tw, tc = oku("experiments/reports/kaggle_taban.md")
uw, uc = oku("experiments/reports/kaggle_uyarlanmis.md")
print(f"{'':22}{'WER':>10}{'CER':>10}")
print(f"{'Taban (base)':22}{tw:>10}{tc:>10}")
print(f"{'Uyarlanmış (CT2)':22}{uw:>10}{uc:>10}")
print("\nHipotez dosyaları hata analizi için: /kaggle/working/hyp_*.jsonl")
print(f"Toplam süre: {(time.time() - BASLA) / 60:.1f} dakika")

# İlk 5 hata örneği — rapor protokolü her koşu için en az 3 örnek istiyor.
try:
    taban = {
        json.loads(s)["sample_id"]: json.loads(s)
        for s in open("/kaggle/working/hyp_taban.jsonl", encoding="utf-8")
    }
    uyar = {
        json.loads(s)["sample_id"]: json.loads(s)
        for s in open("/kaggle/working/hyp_uyarlanmis.jsonl", encoding="utf-8")
    }
    print("\nÖrnek karşılaştırmalar (ilk 5):")
    for i, (sid, t) in enumerate(taban.items()):
        if i >= 5:
            break
        print(f"\n  ref  : {t['transcript'][:90]}")
        print(f"  taban: {t['hypothesis'][:90]}")
        print(f"  uyar : {uyar.get(sid, {}).get('hypothesis', '?')[:90]}")
except OSError as exc:
    print("hipotez dosyaları okunamadı:", exc)
