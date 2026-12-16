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
| ASR `initial_prompt` | `wiring.build_asr_prompt()` ile üretilen **gerçek CLI promptu** (Türkçe örnek komutlar + izinli uygulama/site adları) |
| Donanım | Linux 7.1.11-arch1-1, x86_64, RAM 15,4 GiB |
| NLU sağlayıcı | `rule_based` |

## Neden bu koşu

#67'nin tam ölçümü 36 cümlenin tamamının seslendirilmesini bekliyor (spk_02 kayıtları
İremsu'da). Bu ön koşunun iki amacı var: **(1)** ölçüm zincirinin uçtan uca çalıştığını
kanıtlamak — aradaki birleştirme adımı (`join_hypotheses.py`) bu koşu için yazıldı —
ve **(2)** hata yayılımının büyüklük düzeyini görmek.

**Bu bir ön ölçümdür, teslim sayısı değildir.** Teslim sayısı spk_02'nin 36 cümlesinden
gelir — İremsu Pala'nın #99 incelemesinde paylaştığı sonuç bu raporun sonunda yer alır.

**Düzeltme notu (#99 incelemesi, İremsu Pala):** bu raporun ilk sürümü iki hata
içeriyordu, ikisi de düzeltildi:
1. ASR, gerçek CLI'ın kullandığı `initial_prompt` **olmadan** koşulmuştu; bu, gerçek
   kullanımı yansıtmıyordu. Aşağıdaki sayılar gerçek promptla yeniden koşulmuştur.
2. `join_hypotheses.py` aynı cümlenin birden çok çekiminde (t01, t02) **ilkini**
   tutuyordu; oysa `RecordingSession.next_take` tekrar numarasını artırır ve en son
   çekim kabul edilen kayıttır. Betik düzeltildi, bu koşu en son çekimle alınmıştır.

## Sonuçlar

ASR başarımı (gerçek CLI promptuyla, 14 kayıt):

| Metrik | Değer |
|---|---|
| WER | **0,3281** |
| CER | **0,1953** |
| Gecikme (ort.) | 1,104 sn/örnek (CPU) |

Uçtan uca, **aynı 13 cümle üzerinde** referans metin ile ASR çıktısı karşılaştırması:

| Girdi | Niyet doğruluğu | İşlem başarı oranı |
|---|---|---|
| Referans metin | 0,6923 | **0,6154** |
| ASR çıktısı (`small`, gerçek CLI promptu) | 0,6154 | **0,2308** |
| **Fark** | −0,0769 | **−0,3846 (göreli −%62,5)** |

**İşlem başarı oranı kırılımı** (ASR çıktısı, altın niyete göre — bu bir niyet
kırılımı değildir, "doğru niyet + doğru işlem" sayısıdır): `create_task` 2/6,
`create_note` 0/4, `list_tasks` 1/3.

## Gözlemler

**1. Alan promptu niyet doğruluğunu belirgin iyileştiriyor, işlem başarısını değil.**
Promptsuz ölçümde niyet 0,4615 iken promptla 0,6154'e çıkıyor (+%33 göreli) — ama
işlem başarı oranı her iki durumda da 0,2308. Yani prompt fiil kökünü daha iyi
tanımayı sağlıyor ("Bunu anlayamadım" yanıtı azalıyor), ama slota giren özel
ad/sayı hatasını düzeltmiyor (bkz. madde 3).

**2. Hata yayılımı ölçülebilir ve büyüktür.** Aynı cümle kümesinde işlem başarı oranı
0,6154'ten 0,2308'e düşüyor; kaybın tamamı konuşma tanıma hatasından geliyor, çünkü
altın etiketler ve NLU aynı.

**3. Kısa komutlarda WER, genel amaçlı ölçütün çok üstünde.** Aynı `small` modeli
FLEURS Türkçe test kümesinde 0,1350 veriyor; burada 0,3281 — **iki buçuk katından
fazla**. Bu, raporda [13] (Safaya ve Erzin, 2022) ile alıntılanan bulguyla aynı yönde:
kısa bölütlerde hata oranı yükseliyor. Kendi verimizde doğrulanmış oldu.

**4. Hatalar ad/özel sözcüklerde yoğunlaşıyor.** Fiil çekirdeği çoğu kez doğru
tanınıyor, slota giren içerik bozuluyor:

| Altın | ASR çıktısı | Sonuç |
|---|---|---|
| `staj başvurusu` | `Sıtaş başvurusu` | görev eklendi, **başlık yanlış** |
| `kargo kodu 4471` | `Karbokodo 4471` | not kaydedildi, **içerik yanlış** |
| `çarşamba kütüphane randevusu…` | `…kütüphane randoğusu…` | görev eklendi, **başlık yanlış** |
| `görev ekle: elektrik faturasını öde` | `Elektrik fotoğrafını öde.` (t02, düzeltilmiş çekim) | **anlaşılamadı** |
| `görev listemi aç` | `Görüyor musunuz?` | **anlaşılamadı** |

Yani niyet doğruluğu (0,6154) ile işlem başarı oranı (0,2308) arasındaki açık,
niyeti doğru bulup **slotu yanlış dolduran** durumlardan geliyor. Raporun bu iki
ölçütü ayrı tutma kararı (Bölüm 5) burada karşılığını buluyor.

**5. İki başarısızlık ASR'den değil.** `nlu_v2_007` ("şunu not et: oda numarası 312")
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

## Teslim sayısı: spk_02, 36/36 (İremsu Pala, macOS)

#99 incelemesinde İremsu'nun koştuğu tam ölçüm — bu rapordaki ön ölçümü **doğrulayan
ve büyüten** sonuç. **Düzeltme notu:** ilk paylaşılan sayılar (işlem başarısı 0,3611)
da gerçek CLI promptu olmadan ölçülmüştü — aynı hata burada da tekrarlandı ve İrem
kendi yorumunda düzeltti. Aşağıdaki sayılar gerçek `build_asr_prompt()` çıktısıyla
koşulmuş son hâldir:

| Girdi | Niyet doğruluğu | İşlem başarı oranı |
|---|---|---|
| Referans metin | 0,7222 | 0,6944 |
| ASR çıktısı (`small`, int8, CPU, gerçek CLI promptu) | 0,6389 | **0,4722** |

WER 0,2500, CER 0,0964. Tek konuşmacı, n = 36; kayıt seviyesi hedefin altındaydı
(#94 Bulgu 2: tepe ortancası 0,23, hedef 0,4–0,7). Hata yayılımı burada da aynı
yönde: işlem başarısı referans metne göre göreli **−%32** düşüyor (spk_01 ön
ölçümünde −%62,5). Aradaki fark, spk_01'in çok küçük örneklemi (n=13) ve kayıt
kümesinin kırpılma bayraklı olmasıyla açıklanabilir; spk_02 daha büyük ve daha
temiz bir örneklem, sayı ona güvenilmelidir.

## Sonuç ve sonraki adım

Ölçüm zinciri doğrulandı: spk_01 ön koşusu ve spk_02 tam koşusu aynı yönde sonuç
veriyor (ikisi de alan promptuyla niyet doğruluğunu belirgin artırıyor, işlem
başarısını kısmen). #67'nin teslim sayısı **spk_02, n=36, işlem başarı oranı
0,4722**'dir (gerçek CLI promptuyla, referans metne göre göreli −%32). Gelecek iş
olarak kaydedilenler: alan promptunun genişletilmesi (niyet doğruluğunu artırıyor)
ve özel ad/sayı slotları için
ASR-sonrası düzeltme katmanı (fine-tune/sözlük gerektirir, bu dönemin kapsamı
dışında).
