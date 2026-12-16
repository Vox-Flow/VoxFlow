# Deney: uçtan uca **sesli** ölçüm — ön koşu (spk_01, 13/36 cümle)

| Alan | Değer |
|---|---|
| Tarih | 2026-12-16 |
| Koşan | Melike |
| İzlek | Uçtan uca (ASR → NLU → işlem) |
| Model + sürüm | `faster-whisper:small`, int8, CPU |
| Veri | `spk_01` kendi kayıtlarımız, 14 WAV (13 ayrı cümle + 1 yinelenen çekim) |
| Altın etiketler | `datasets/manifests/nlu_test_v2.jsonl` (dondurulmuş, 36 cümle) |
| Betikler | `experiments/asr/eval_wer.py --emit-hyp` → `experiments/e2e/join_hypotheses.py` → `experiments/e2e/eval_pipeline.py` |
| Donanım | Linux 7.1.11-arch1-1, x86_64, RAM 15,4 GiB |
| NLU sağlayıcı | `rule_based` |

## Neden bu koşu

#67'nin tam ölçümü 36 cümlenin tamamının seslendirilmesini bekliyor (spk_02 kayıtları
İremsu'da). Bu ön koşunun iki amacı var: **(1)** ölçüm zincirinin uçtan uca çalıştığını
kanıtlamak — aradaki birleştirme adımı (`join_hypotheses.py`) bu koşu için yazıldı —
ve **(2)** hata yayılımının büyüklük düzeyini görmek.

**Bu bir ön ölçümdür, teslim sayısı değildir.** Teslim sayısı spk_02'nin 36 cümlesinden
gelecektir.

## Sonuçlar

ASR başarımı (aynı 14 kayıt):

| Metrik | Değer |
|---|---|
| WER | **0,3750** |
| CER | **0,1979** |
| Gecikme (ort.) | 1,104 sn/örnek (CPU) |

Uçtan uca, **aynı 13 cümle üzerinde** referans metin ile ASR çıktısı karşılaştırması:

| Girdi | Niyet doğruluğu | İşlem başarı oranı |
|---|---|---|
| Referans metin | 0,6923 | **0,6154** |
| ASR çıktısı (`small`) | 0,4615 | **0,2308** |
| **Fark** | −0,2308 | **−0,3846 (göreli −%62,5)** |

Niyet kırılımı (ASR çıktısı): `create_task` 2/6, `create_note` 0/4, `list_tasks` 1/3.

## Gözlemler

**1. Hata yayılımı ölçülebilir ve büyüktür.** Aynı cümle kümesinde işlem başarı oranı
0,6154'ten 0,2308'e düşüyor; kaybın tamamı konuşma tanıma hatasından geliyor, çünkü
altın etiketler ve NLU aynı.

**2. Kısa komutlarda WER, genel amaçlı ölçütün çok üstünde.** Aynı `small` modeli
FLEURS Türkçe test kümesinde 0,1350 veriyor; burada 0,3750 — **iki buçuk katından
fazla**. Bu, raporda [13] (Safaya ve Erzin, 2022) ile alıntılanan bulguyla aynı yönde:
kısa bölütlerde hata oranı yükseliyor. Kendi verimizde doğrulanmış oldu.

**3. Hatalar ad/özel sözcüklerde yoğunlaşıyor.** Fiil çekirdeği çoğu kez doğru
tanınıyor, slota giren içerik bozuluyor:

| Altın | ASR çıktısı | Sonuç |
|---|---|---|
| `staj başvurusu` | `Sıtaş başvurusu` | görev eklendi, **başlık yanlış** |
| `kargo kodu 4471` | `Karbokodo 4471` | not kaydedildi, **içerik yanlış** |
| `çarşamba kütüphane randevusu…` | `…kütüphane randoğusu…` | görev eklendi, **başlık yanlış** |
| `görev ekle: elektrik faturasını öde` | `Görev etle!` | **anlaşılamadı** |
| `görev listemi aç` | `Kioray Bliste Me Aç` | **yanlış niyet** (`open_app`) |

Yani niyet doğruluğu (0,4615) ile işlem başarı oranı (0,2308) arasındaki açık,
niyeti doğru bulup **slotu yanlış dolduran** durumlardan geliyor. Raporun bu iki
ölçütü ayrı tutma kararı (Bölüm 5) burada karşılığını buluyor.

**4. İki başarısızlık ASR'den değil.** `nlu_v2_007` ("şunu not et: oda numarası 312")
ve `nlu_v2_009` ("bir şey not alabilir misin") **referans metinle de** başarısız;
bunlar bilinen kural boşluklarıdır ve tutulmuş küme sonucunda (0,694) zaten sayılıdır.
Noktalama bir etken değildir: `normalize()` noktalamayı zaten temizliyor, sınandı.

## Sınırlılıklar

- **n = 13.** İstatistiksel olarak zayıf; tek bir cümle ±%7,7 oynatıyor.
- **Tek konuşmacı** (spk_01), tek ortam, tek oturum.
- Kayıtlar **kırpılma bayrağı taşıyan** kümeden (`spk_01_kirpik`); ses kalitesi
  spk_02 kayıtlarından farklı olabilir.
- Yalnızca `small` modeli denendi; `base` ile ölçülmedi.
- 36 cümlenin 23'ü kapsam dışı — özellikle `open_app`, `search_site`, `clear_history`
  ve boş/anlamsız söyleyişler **hiç ölçülmedi**.

## Sonuç ve sonraki adım

Ölçüm zinciri çalışıyor ve hata yayılımı ölçülebiliyor. Teslim sayısı için
**spk_02'nin 36 cümlesi** aynı üç komutla koşulmalıdır (#67). İremsu'nun kayıtlarında
tepe seviye ortancası 0,23 (hedef 0,4–0,7, bkz. #94 Bulgu 2) — sonuç bu ön koşudan
belirgin biçimde düşük çıkarsa ilk bakılacak yer kayıt seviyesidir.
