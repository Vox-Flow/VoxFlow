# Değişiklik Günlüğü

Biçim: [Keep a Changelog](https://keepachangelog.com/tr/1.1.0/), sürümleme
[SemVer](https://semver.org/lang/tr/). Tarihler YYYY-AA-GG.

## [1.0.0] — 2026-12-16

Dönem teslimi. `0.9.1-rc`'den beri yapılanlar: Windows CI düzeltmesi, kaynakça
tamamlanması, uyarlama sonucunun doğru koşuya atfedilmesi ve **uçtan uca sesli
ölçümün ilk kez gerçek sesle alınması** (#67).

### Eklendi
- `experiments/e2e/join_hypotheses.py`: ASR hipotezlerini NLU altın etiketleriyle
  birleştiren adım. Eksikti; #67 bu yüzden "araçlar hazır" denmesine rağmen
  koşulamıyordu.

### Düzeltildi
- **Windows CI 12 gündür her PR'da kırmızıydı** (#96): `config_label` depo içi
  yolu os ayracıyla döndürüyordu, test POSIX ayracı bekliyordu. `as_posix()` ile
  düzeltildi.
- **Uyarlanmış WER'in hangi koşuya ait olduğu belirsizdi** (#100): rapordaki
  0,3035 değerinin etiket hatası **düzeltilmeden önceki** koşuya ait olduğu,
  düzeltilmiş koşunun tutulmuş küme ölçümünün yapılmadığı açıkça yazıldı.
- `join_hypotheses.py` yinelenen çekimde ilk kaydı tutuyordu; `RecordingSession`
  tekrar numarasını artırdığı için en son çekim kabul edilen kayıttır — düzeltildi
  (#99 incelemesi, İremsu Pala).

### Ölçüldü
- **Uçtan uca sesli işlem başarı oranı (#67, #41), spk_02, n = 36:** referans
  metinle 0,6944, ASR çıktısıyla (`small`, gerçek CLI `initial_prompt`'uyla)
  **0,4722** (göreli −%32). WER 0,2500, CER 0,0964. Kayıt seviyesi hedefin
  altındaydı (bkz. testing.md); bu sonucu okurken göz önünde bulundurulmalı.
- Windows'ta `voxflow devices` ve `--device` doğrulaması tamamlandı.
- macOS'ta ilk kez gerçek ortam doğrulaması yapıldı: `info`, `devices`, `listen`,
  `record` (36/36, `spk_02`), uygulama/site açma (tek örnek).

### Bilinen eksikler (bu sürümde kapatılmadı)
- macOS'ta `record` kaydı bazen Enter ile durdurulamıyor (#98); tekrarlanabilir
  adım yok.
- RMS sessizlik eşiği (1e-4) fiziksel olarak kapatılmış ama gürültülü mikrofonu
  yakalamıyor (#93).
- WASAPI 16 kHz paylaşımlı kipte reddediliyor (#61).
- Uyarlanmış modelin **düzeltilmiş koşusunun** tutulmuş küme WER'i ölçülmedi;
  yalnızca doğrulama kümesi sonucu var (val WER 0,37–0,38, iyileşme yok).

## [0.9.1-rc] — 2026-12-05

Uyarlamanın koşulduğu ve dönem raporunun tamamlandığı sürüm.

### Eklendi
- **`search_site` niyeti** (ADR-012): izinli sitede arama. Sorgu `quote_plus` ile
  kodlanır, 200 karakterle sınırlıdır, taban adres izin listesinden gelir. Kullanıcı
  metninin adres yapısını bozamadığı düşmanca girdilerle sınandı.
- **Türkçe TTS sesi seçimi**: pyttsx3 adaptörü dil ayarına uyan sesi seçiyor.
- **`listen --audio-file`**: sesli zinciri mikrofon olmadan koşturma. Mikrofonsuz
  makinede, CI'da ve ölçümde aynı yolu tekrarlanabilir biçimde çalıştırır.
- **FLEURS hazırlama hattı** ve `kaggle_finetune.py` ile uçtan uca uyarlama koşusu.
- **Dönem raporu** (`docs/final_report_tr.md`): 9 bölüm + kaynakça.
- `docs/references.md` (7 doğrulanmış künye), `docs/report_tables.md` (4 tablo).

### Düzeltildi
- **Eğitim etiketlerinden başlangıç belirteci atılmıyordu.** Ayıklama koşulu
  `bos_token_id` (50257) ile karşılaştırma yapıyordu, belirtecin kimliği ise
  `decoder_start_token_id` (50258) idi. Başlangıç eğitim yitimi 6,38'den 1,10'a indi.
- **ASR alan bağlamı modeli İngilizceye itiyordu**; prompt Türkçe örnek cümlelerle
  değiştirildi ("spor salonu" → "sports alanı" kayması giderildi).
- **Kural çözümleyici nazik emir kipini tanımıyordu** (`görevi ekleyin` → `unknown`).
- Giriş aygıtı seçilemiyordu; `voxflow devices` ve `--device` eklendi.
- Eğitim sonunda config yolu yüzünden çökme; dondurulmuş test kümesinin kırpılması.

### Ölçüldü
- **Uyarlama sonucu:** taban WER 0,2586 → uyarlanmış 0,3035. Bu ayarla uyarlama
  başarımı **iyileştirmedi**; kök neden incelemesi ve nedenler raporda.
- Taban ASR üç bağımsız makinede doğrulandı: 0,2572 / 0,2586 / 0,2619.
- Uçtan uca (referans metin) yeniden ölçüldü: tutulmuş kümede **0,694**. Eski
  0,9394 değeri bayat ilan edildi.

### Süreç notu
Bu sürüme giden PR'ların bir bölümü, ekip incelemesi yedi gün gelmediği için
depo sahibinin onayıyla **yönetici yetkisiyle** merge edilmiştir. Hepsinin CI'ı
yeşildi; istisna burada kayıt altına alınmıştır.

## [Yayımlanmamış]

## [0.9.0-rc] — 2026-11-27

İlk ölçülmüş ASR sayılarının elde edildiği sürüm. `v1.0` için eksik olan tek şey
uyarlama (fine-tune) sonucudur; ölçülmemiş iddiayla sürüm etiketi atılmaz.

### Eklendi
- **FLEURS Türkçe veri hattı** (`experiments/asr/prepare_fleurs.py`): 32 bit float
  WAV'ı PCM-16'ya çevirir, protokol şemasında manifest üretir, ffmpeg gerektirmez
- **Taban ASR ölçümü**: Whisper `base` WER 0,2572 · CER 0,0673; `small` WER 0,1350 ·
  CER 0,0339 (n=743, 2,61 saat, CPU/int8)
- **Tutulmuş NLU test kümesi** (`nlu_test_v2`, n=36): kuralların düzeltilmesinde hiç
  kullanılmadı. Kurallı çözümleyici burada niyet 0,722 veriyor — raporda geçecek sayı bu
- **Cümle sızıntısı denetimi** (`validate_manifest.py`): konuşmacı kimliği olmayan
  kaynaklarda bölme bağımsızlığının tek kanıtı
- **Giriş aygıtı seçimi**: `voxflow devices` komutu, `listen`/`record` için `--device`,
  `config/app.json` → `audio.device`
- **Sunum katmanı portu**: `ResponsePresenter`, `--ui auto|plain|rich`
- Uçtan uca ölçüm araçları: `load_wav()`, `eval_wer.py --emit-hyp/--initial-prompt`,
  `eval_pipeline.py --provider`

### Düzeltildi
- **Güvenlik:** LLM'in uydurduğu ISO tarih doğrulamadan geçiyordu; model artık `date`
  anahtarı döndürse de atılıyor, tarih her zaman `date_text` → `find_date` yolundan çözülüyor
- Hibrit yönlendirme ölçütü daraltıldı: `unknown` bir başarısızlık işareti değil geçerli
  bir yanıttır; LLM'e yönlendirilince doğru yanıtlar bozuluyordu (0,985 → 1,000)
- ASR'nin tek harflik hatalarına tolerans (`görevleri listela` → `list_tasks`)
- Sessiz kayıt hatası artık ne yapılacağını söylüyor (hangi aygıt, ölçülen RMS, yönlendirme)

### Değişti
- Uyarlama verisi Common Voice'tan FLEURS'e geçti (ADR-011) — Common Voice Ekim 2025'te
  Hugging Face'ten kaldırıldı, Mozilla Data Collective'e taşındı
- `transformers` sürümüne `<5` tavanı: 5.x, `train_whisper.py`'nin kullandığı v4 API'sini
  değiştiriyor

### Bilinen eksikler
- Whisper uyarlaması henüz koşulmadı (#63) — *0.9.1-rc'de koşuldu, sonuç olumsuz*
- Uçtan uca **sesli** işlem başarı oranı ölçülmedi; FLEURS bu iş için uygun değil
  (haber cümleleri, NLU altın etiketi yok) — kendi komut kayıtlarımız gerekiyor (#41)
- Konuşmacı-ayrıklık FLEURS'te veriden doğrulanamıyor
- Windows'ta mikrofon yolu doğrulanamadı (#12); `--device` eklendi ama orada denenmedi
- macOS hiç denenmedi

## [0.1.0] — 2026-11-18
- İlk yayım: metin modu, kurallı NLU, hibrit NLU iskeleti, güvenlik zinciri
  (allowlist + doğrulayıcı + sabit eylem tablosu), hexagonal mimari, CI.
