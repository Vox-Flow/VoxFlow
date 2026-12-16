# Test Stratejisi

## Çalıştırma
```bash
uv venv .venv && uv pip install -e '.[dev]'
.venv/bin/python -m pytest            # birim + entegrasyon (model/ses gerekmez)
.venv/bin/ruff check src tests
.venv/bin/mypy src
```

## Katmanlar
- `tests/unit/test_dates.py` — Türkçe tarih ifadeleri (sabit "bugün" ile deterministik).
- `tests/unit/test_rule_based_nlu.py` — niyet/slot çıkarımı, bağlam (bekleyen başlık, onay), prompt-injection metni = düz metin.
- `tests/unit/test_validator.py` — allowlist, bilinmeyen anahtar atma, tarih, onay.
- `tests/unit/test_json_store.py` — atomik yazım, bozuk dosya, yedek, silme API'si yok.
- `tests/unit/test_launcher.py` — sabit argv, eksik ikili, platform komutu yok, geçersiz URL şeması, arama şablonu doğrulama ve sorgu kaçırma (search_site).
- `tests/integration/test_dialogue_flows.py` — **Faz 1 kabul akışları**: görev ekle→ad sor→kaydet; görev ekle→vazgeçtim→kayıt yok; geçmiş sil→onay; app/site mock.
- `tests/integration/test_cli.py` — `--text` modu gerçek `JsonStore` ile; `Popen`/`webbrowser.open` monkeypatch.

## Henüz test edilmeyenler (açıkça)
- `SounddeviceCapture` gerçek mikrofon ile (donanım gerekir) — Faz 2'de manuel protokol.
- `FasterWhisperRecognizer` gerçek model ile (model indirilmedi).
- ~~Ollama adaptörü~~ — yazıldı ve test edildi (`test_ollama_interpreter.py`).
- Windows/macOS komut yolları (yalnızca kod yolu; `platform_name` parametresi ile birim testte simüle edilebilir).

## Değerlendirme protokolü
Ayrıntı: `docs/evaluation_protocol.md`. Üç ayrı ölçüm: ASR (WER/CER), NLU (intent accuracy, macro-F1, slot EM) ve **işlem başarı oranı** (doğru fonksiyon, doğru parametreyle, mock launcher ile). Metin kümeleri: `nlu_dev_v1.jsonl` (66, **geliştirme**) ve `nlu_test_v2.jsonl` (36, **tutulmuş/dondurulmuş**). Hedef %90 doğru işlem seçimi — ölçülmeden yazılmaz.

## Yapılan ölçümler
| Tarih | Ne | Rapor |
|---|---|---|
| 2026-11-01 | Kurallı NLU, nlu_dev_v1: intent acc 0.955, slot EM 0.924 | `experiments/reports/2026-11-01_nlu_rule_based_v1.md` |
| 2026-11-01 | Ollama model kıyası (qwen2.5 1.5b/3b, gemma3 4b, llama3.2 3b): en iyi qwen2.5:3b few-shot 0.879 | `experiments/reports/2026-11-01_nlu_ollama_model_bench.md` |
| 2026-11-01 | Whisper base vs small gerçek mikrofon duman testi (n≈10, tek konuşmacı): small + initial_prompt tüm komutları doğru yazdı | `experiments/reports/2026-11-01_asr_whisper_base_vs_small_smoke.md` |
| 2026-11-25 | Kural / Qwen 3B / Qwen 1.5B / hibrit karşılaştırması (n=66): kural 1,000 · hibrit 0,985 · 3B 0,803 · 1.5B 0,727 | `experiments/reports/2026-11-25_nlu_provider_comparison.md` |
| 2026-11-25 | Hibrit yönlendirme düzeltmesi sonrası (#37): hibrit **1,000**, LLM çağrısı 4→3, gecikme 473→372 ms | ayrı rapor yok; PR #37 açıklamasındaki koşu çıktısı |
| 2026-11-27 | **Tutulmuş küme** (nlu_test_v2, n=36): kurallı niyet doğruluğu **0,722**, makro-F1 0,720, slot EM 0,694 | `experiments/reports/2026-11-27_nlu_holdout_v2.md` |
| 2026-12-04 | search_site sonrası tutulmuş küme (n=36) **değişmedi: 0,722**; yeni özellik kendi 10 örneğinde niyet 10/10, slot 9/10 | `experiments/reports/2026-12-04_nlu_holdout_v2_search.md` |

**Sayıları okurken:** `nlu_dev_v1` artık bir **geliştirme** kümesidir — hataları kuralları düzeltmek
için kullanıldı, oradaki 1,000 genelleme başarımı değildir. Raporda kullanılacak sayı tutulmuş
kümeden gelir (0,722).

Henüz ölçülmeyen: uyarlama sonrası ASR WER, uçtan uca **sesli** işlem başarı oranı (şimdiye kadar
yalnızca referans metinle ölçüldü).

## Platform doğrulama tablosu (manuel)
| Özellik | Linux | Windows | macOS |
|---|---|---|---|
| `--text` / `chat` akışları | ✅ Melike, 2026-10-19 | – | ✅ İremsu, 2026-12-08 (yalnızca `--text` "görev ekle" → ad sorusu → kayıt; `chat` denenmedi; Türkçe karakterler bozulmadı) |
| ASR hazır değilken `listen` uyarısı | ✅ Melike, 2026-11-01 (E_ASR_UNAVAILABLE, çökme yok) | – | ✅ İremsu, 2026-12-16 (indirilmemiş `tiny` seçilerek: E_ASR_UNAVAILABLE, çökme yok, çıkış kodu 1) |
| `voxflow --help` | – | ✅ Helin, 2026-11-27 (Win 11; Türkçe karakterler bozulmadan çıktı) | – |
| `voxflow info` | ✅ Melike, 2026-10-19 | ✅ Helin, 2026-11-27 (Win 11; `platform: windows`, Türkçe çıktı bozulmadı) | ✅ İremsu, 2026-12-08 (`platform: macos`, veri dizini `~/Library/Application Support/voxflow`, Türkçe çıktı bozulmadı) |
| `voxflow devices` | ✅ Melike, 2026-11-27 (23 giriş aygıtı, varsayılan işaretli) | ✅ Helin, 2026-12-06 (Win 11; 13 giriş aygıtı, varsayılan `*` ile işaretli, MME/DirectSound/WASAPI/WDM-KS ayrı listelendi). `--device` indeksle (1, 7) 2 sn kayıt alındı, rms 0,0005–0,0012 (oda sesi); ad parçası çoklu eşleşmede hata verip eşleşenleri listeledi. **Sınırlar:** WASAPI aygıtı (indeks 15) 16 kHz'de açılamadı (`Invalid sample rate -9997`); doğrulama `SounddeviceCapture` ile yapıldı, `voxflow listen --device` uçtan uca (ASR dahil) denenmedi | ✅ İremsu, 2026-12-08 (3 giriş aygıtı, Core Audio, 48 kHz: dahili mikrofon varsayılan, iPhone mikrofonu, Teams sanal aygıtı) |
| Uygulama açma (gerçek) | – | – | ✅ İremsu, 2026-12-16 (yalnızca Hesap Makinesi, `--text` ile; süreç çalışır görüldü) |
| Site açma (gerçek tarayıcı) | – | – | ✅ İremsu, 2026-12-16 (YouTube, `--text` ile; arama sonuçlarının tarayıcıda açıldığı gözle doğrulandı) |
| `record` (veri toplama) | – | ✅ Helin, 2026-11-28: sanal kablo sürücüsü kapatılıp varsayılan giriş Realtek olunca 1 kayıt alındı (rms ≈ 0,006) ve manifest yazıldı. 2026-11-27'de sanal kablo varsayılanken **tamamlanamamıştı** (sessizlik, aşağıya bkz.). Not: `--count` yok, `--limit` ve `--speaker spk_NN`, `--split` gerekir | ⚠️ İremsu, 2026-12-08: 36/36 kayıt alındı (`spk_02`, dahili mikrofon, tümü `ok`, kırpılma yok) **ancak kayıt 2 kez Enter ile durdurulamadı** (yaklaşık 42 denemede); aşağıya bkz. |
| `listen` mikrofon kaydı | ✅ Melike, 2026-11-01 (dahili mikrofon, PipeWire; loopback ile sentetik sinyal de doğrulandı) | ✅ Helin, 2026-11-28: Realtek, Enter-Enter-çık akışı, 5,9 sn kayıt, çökme yok, çıkış kodu 0, Türkçe çıktı bozulmadı. 2026-11-27'de sanal kablo yüzünden doğrulanamamıştı | ✅ İremsu, 2026-12-08: dahili mikrofon, Enter-Enter-çık akışı 4 kez, 1,7–2,9 sn kayıt, çökme yok, çıkış kodu 0. **ASR mock olduğu için transkripsiyon yapılmadı** |
| faster-whisper transkripsiyon | ✅ Melike, 2026-11-01 (small+prompt, CPU; rapor: `experiments/reports/2026-11-01_asr_whisper_base_vs_small_smoke.md`) | ✅ Helin, 2026-11-28: `listen` ile gerçek mikrofon, `base`, CPU, 0,79 sn; "Saat kaç" doğru tanındı ama sonuna uydurma "Saat altuz." eklendi. **Tek deneme, duman testi; ölçüm değil.** Toplu WER: `experiments/reports/2026-11-28_asr_baseline_base.md` (FLEURS, CPU) | ✅ İremsu, 2026-12-16: `small`, `listen` ile dahili mikrofon, "görevleri listele" çalıştı. Ayrıca sentetik sesli (`say`) 2 WAV doğru tanındı. **Duman testi; ölçüm değil** |
| Sesli yanıt, pyttsx3 + espeak-ng (Türkçe ses seçimi) | ✅ Melike, 2026-12-04 (espeak `trk/tr`; PR #73) | – (SAPI yalnızca birim testte simüle) | – (NSSpeech yalnızca birim testte simüle) |
| Sesli yanıt, Piper `tr_TR-dfki-medium` | ✅ Melike, 2026-12-04 (metin modu; sentez 0,05–0,16 sn CPU; ADR-013) | – | – |
| `search_site` arama (sonuç sayfası) | ✅ Melike, 2026-12-04 (`BROWSER=echo` ile URL doğrulandı; gerçek tarayıcı ve sesle denenmedi; PR #74) | – | ✅ İremsu, 2026-12-16 (YouTube "kedi videoları", `--text` ile, gerçek tarayıcı; sesle denenmedi) |
"–" = henüz denenmedi. CI (GitHub Actions) üç OS'te yalnızca pytest/ruff/CLI duman testini koşar.

### macOS denemesi (2026-12-08, İremsu)
Ortam: macOS 26.6.2, Apple Silicon (arm64), MacBook Air dahili mikrofon (Core Audio), Python 3.12.13 (Homebrew), uv (Homebrew), sounddevice 0.5.6. `config/app.json` yok → ASR `mock`, NLU `rule_based`.
| Kontrol | Sonuç |
|---|---|
| `uv sync --extra dev --extra audio --extra asr` | ✅ (uyarı: kilitli `av==19.0.1` PyPI'da *yanked*, bkz. Bulgu 3) |
| `uv run pytest` | ✅ 309 passed, 1,44 sn |
| `voxflow info`, `--text` akışı | ✅ Türkçe karakterler ve rich çerçeveleri bozulmadı |
| `voxflow devices` | ✅ 3 giriş aygıtı |
| `listen` (mock ASR) | ✅ kayıt alındı; "Konuşma algılanamadı" mesajı mock'un boş metin döndürmesinden, beklenen |
| `record` 36 cümle (`spk_02`, test) | ✅ manifest 36 satır; tepe 0,125–0,490 (ortanca 0,23), RMS 0,019–0,046; hiçbiri 1,000 değil |
| Mikrofon izni | ❓ İzin penceresinin çıkıp çıkmadığı kaydedilmedi; kayıtlar sessiz olmadığına göre izin verilmiş durumda |
| Gerçek Whisper transkripsiyonu, uygulama/site açma, TTS | – 2026-12-08'de denenmedi; transkripsiyon ve uygulama/site açma 2026-12-16'da denendi (üstteki tablo). TTS hâlâ denenmedi |

**Bulgu 1 — `record` kaydı ara sıra durmuyor:** Kayıt sırasında Enter'a basıldığında program ilerlemedi, dosya yazılmadı; pencere kapatılarak çıkıldı. İki kez görüldü: `--limit 1 --device 0` ile ilk deneme ve tam oturumda V018. Aynı komutla devam edilen sonraki 19 kayıtta görülmedi. `--device` verilmeden de oluştuğu için aygıt seçimine bağlı görünmüyor. Takıldığı satır (`input()` mi `stream.stop()` mu) belirlenemedi — Ctrl+C dökümü alınmadı. Düzeltilmedi; ayrı issue.
**Bulgu 2 — dahili mikrofonda seviye hedefin altında:** `--limit 1` ile seviye denemeleri (V001 tepe): 0,142 → 0,201 → 0,864 → 0,422 (giriş seviyesi ve mesafe ayarlanarak). Son ayarda 36 kaydın yalnızca 3'ü 0,4–0,7 hedefinde; ortanca 0,23. Seviye karışmasın ve kırpılma riski olmasın diye ayar değiştirilmeden tamamlandı. Bu seviyenin ASR'ye etkisi ölçülmedi; yeniden kayıt gerekip gerekmediği ekip kararı.
**Bulgu 3 — yanked bağımlılık:** `uv.lock` `av==19.0.1` kuruyor; PyPI'da "ses çözerken bellek bozulması" gerekçesiyle geri çekilmiş (19.0.2+ öneriliyor). faster-whisper bağımlılığı. Düzeltilmedi.

### Windows denemesi (2026-11-27, Helin)
Ortam: Windows 11 Pro, Python 3.12, sounddevice 0.5.6, MME/WASAPI/WDM-KS sürücüleri.
| Kontrol | Sonuç |
|---|---|
| Mikrofon gizlilik izni (kayıt defteri) | ✅ `Allow` |
| `sounddevice` cihaz listesi | ✅ 29 giriş/çıkış aygıtı listelendi |
| Realtek mikrofon (MME), 16 kHz mono, 2 sn, bellekte | ✅ rms 0,006–0,008 (oda sesi) |
| Realtek mikrofon (WASAPI, 16 kHz) | ✘ `PortAudioError: Invalid sample rate [-9997]` |
| Varsayılan giriş (`Line 1 (Virtual Audio Cable)`) | ✘ **sessizlik**: rms 0,00001, tepe 0,0000 |
| Microsoft Sound Mapper (Windows varsayılanını izler) | ✘ aynı sessizlik |
| Türkçe karakterli çıktı (`--help`, `info`) | ✅ `PYTHONUTF8` ayarlanmadan bozulma yok |

**Bulgu 1 — cihaz seçilemiyor:** `SounddeviceCapture` `InputStream`'i cihaz vermeden açar, yani Windows'un varsayılan giriş cihazını kullanır. Bu makinede varsayılan sanal bir ses kablosu olduğu için `record` ve `listen` **sessizlik kaydeder**; hata vermez, kullanıcıya "çalıştı" gibi görünür. Varsayılanı Realtek'e çevirme denemesi (Ayarlar ve `mmsys.cpl`) bu makinede uygulanmadı; neden belirlenemedi (sanal kablo yazılımı varsayılanı geri almış olabilir).
**Bulgu 1 çözümü (2026-11-28, yalnızca bu makine):** "Virtual Audio Cable" sürücüsü Aygıt Yöneticisi'nden devre dışı bırakıldı (yönetici yetkisiyle); varsayılan giriş Realtek'e döndü ve `record`/`listen` çalıştı. Bu bir ortam çözümü; uygulama hâlâ cihaz seçmiyor, varsayılan giriş sanal kablo olan herkes aynı sessizliği alır.
**Bulgu 2 — sessizlik uyarısı:** `listen` yolunda RMS<1e-4 uyarısı Linux'ta birim testle doğrulanmıştı. Windows'ta sessiz girişle gerçek akışta **görülmedi** (2026-11-27'deki koşuda uyarı çıktığına dair kayıt yok; 2026-11-28'de giriş sessiz olmadığı için tetiklenmedi, yeniden denenmedi).
**Bulgu 3 — komut/dokümantasyon farkı:** `voxflow devices` yok, `record --count` yok. Cihaz listesi için şimdilik `python -c "import sounddevice as sd; print(sd.query_devices())"`.
**Bulgu 4 — WASAPI:** 16 kHz paylaşımlı kipte reddediliyor; uygulama WASAPI seçerse yeniden örnekleme gerekir (şu an MME varsayılan).
**2026-12-06 güncellemesi (Helin):** `voxflow devices` (PR #64) Windows'ta çalıştı; `--device` indeksle seçim çalıştı. Ad parçasıyla seçim, aynı mikrofon her host API'de ayrı listelendiği için çoklu eşleşmede hata veriyor (beklenen, sessiz yanlış aygıt yerine). Açık kalanlar: (1) sanal ses kablosu sürücüsü artık yüklü olmadığından "varsayılan sanal kablo iken `--device` ile gerçek mikrofon" senaryosu **yeniden üretilemedi**; (2) sessiz girişte RMS uyarısı gerçek akışta **görülmedi**: mikrofon Windows gizlilik ayarıyla (masaüstü uygulamalarına erişim kapalı) kapatıldığında bile kayıt alındı (rms 0,0025–0,0034; varsayılan aygıt ve `--device 1`), yani RMS eşiği (1e-4) bu makinedeki fiziksel mikrofonun gürültü tabanının altında kalıyor; eşik sinyalsiz girişi (sanal kablo, rms 0,00001) yakalamak için tasarlanmış görünüyor ve "kapalı ama gürültülü mikrofonu" yakalamaz. Deneme `listen` komutuyla değil, `SounddeviceCapture.start()/stop()` ile gerçek mikrofon akışında yapıldı (ASR/model kurulmadı); (3) WASAPI aygıtı 16 kHz'i kabul etmiyor (Bulgu 3'ün (c) maddesi, düzeltilmedi).
Önerilen ayrı issue'lar (düzeltilmedi): (a) `--device` seçeneği ve cihaz listesi komutu, (b) sessiz kayıt tespiti ve uyarısı, (c) WASAPI örnekleme hızı.

### CI'nın yakaladığı platform hatası (2026-10-19)
Windows runner'da `UnicodeEncodeError: 'charmap' codec can't encode character 'ğ'`: Windows konsolu cp1252 kullanıyor. Çözüm: `cli.main` başında stdout/stderr UTF-8'e `reconfigure` edilir; CI'da `PYTHONUTF8=1`. Linux/macOS etkilenmedi.

### Linux mikrofon denemesi (2026-11-01, Melike)
Ortam: Arch Linux, PipeWire, dahili mikrofon (HDA Intel ALC256), Python 3.14, sounddevice 0.5.6.
| Kontrol | Sonuç |
|---|---|
| 2 sn gerçek kayıt, 16 kHz mono float32 | ✅ |
| ALSA loopback ile 440 Hz sentetik sinyal | ✅ rms 0.19, mono, 2.36 sn |
| stop-before-start / çift start / close | ✅ anlaşılır AudioError |
| CLI `listen` Enter-Enter-çık akışı (mock ASR) | ✅ |
| ASR yokken `listen` | ✅ E_ASR_UNAVAILABLE mesajı, metin moduna yönlendirme |
| **Bulgu 1:** Enter'a hemen basınca 0.01 sn'lik kayıt hata vermeden ASR'a gidiyordu | düzeltildi: `MIN_SECONDS=0.3`, "Kayıt çok kısa" hatası |
| **Bulgu 2:** ilk gerçek kayıtta tepe değer 1.05 (kırpılma) | eklendi: tam ölçekli örnek oranı >%0.1 ise uyarı; kullanıcıya kazanç düşürme önerisi |
Sessiz kayıt yolu (RMS<1e-4) gerçek mikrofonla tetiklenemedi (oda gürültüsü yeterli); birim testle doğrulandı.
| **Bulgu 3:** fish kabuğunda `uv run voxflow listen` → 8.8 sn kayıt sonrası `RuntimeError: libcublas.so.12 not found` ile çökme (GPU kütüphanesi yok) | düzeltildi: yüklemede ısınma koşusu; GPU hatasında CPU'ya düşme; transkripsiyon hataları `E_ASR_UNAVAILABLE` olarak sarılır, traceback yok |
| **Bulgu 4:** `uv run` extras'sız çalıştırılınca ses/ASR paketlerini kaldırıyor | docs/setup.md'ye uyarı; komut `uv run --extra audio --extra asr voxflow listen` |
