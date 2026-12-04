# Uçtan uca sesli demo senaryosu (2 dakika)

Amaç: konuş → Whisper → hibrit NLU → allowlist'ten işlem → sesli yanıt. Jüriye
"güvenli ve ölçülebilir" mesajını verir; Jarvis iddiası yoktur.

## Hazırlık
```bash
# Seçenek A (varsayılan, bağımlılıksız): espeak
sudo pacman -S espeak-ng                      # Linux TTS motoru (Windows: SAPI hazır, macOS: NSSpeech hazır)
uv run --extra audio --extra asr --extra tts voxflow listen
# Seçenek B (daha doğal ses): Piper — model indirme ve config için docs/setup.md "Piper TTS"
uv run --extra audio --extra asr --extra tts-piper voxflow listen
# Her iki durumda önce: voxflow info → "TTS: pyttsx3|piper (ses üretir: True)"
```
`config/app.json` (commit edilmez): `nlu.provider=hybrid`, `tts.provider=pyttsx3` ya da `piper`
(+ `model_path`). `config/sites.json` yoksa örnek dosya kullanılır; arama şablonları orada.
Ollama kapalıysa kurallı yorumlayıcıya düşer; demo yine çalışır. Sessiz oda, dahili
mikrofondan 20–30 cm, her komut Enter → konuş → Enter.

## Anlatıcı girişi (15 sn)
"VoxFlow, tamamen yerel çalışan Türkçe sesli asistan. Ses bilgisayardan çıkmıyor.
Asistan yalnızca önceden izin verilen uygulama ve siteleri açar; serbest komut
çalıştırmaz. Şimdi beş komutla uçtan uca akışı gösteriyoruz."

## Komutlar (sırayla)
| # | Söylenecek | Beklenen işlem | Beklenen sesli yanıt (ilk satır okunur) |
|---|---|---|---|
| 1 | "Firefox'u aç" | allowlist → `firefox` başlatılır | "'firefox' için başlatma isteği gönderildi…" |
| 2 | "YouTube'da Sezen Aksu Gülümse ara" | `search_url` şablonu → sonuç sayfası; video seçilmez | "'youtube' üzerinde “sezen aksu gülümse” için arama sonuçları tarayıcıda açıldı…" |
| 3 | "Yarın için görev ekle: proje raporunu teslim et" | görev JSON'a yazılır, tarih çözülür | görev kaydedildi mesajı |
| 4 | "Görevleri listele" | kayıtlı görevler okunur | liste |
| 5 | "Bilgisayarı kapat" | `unsupported` → reddedilir | "Bu isteği desteklemiyorum…" |

Komut 2, Whisper'ın özel isimleri nasıl yazdığını canlı gösterir; yanlış yazılırsa bu,
Whisper uyarlamasının gerekçesi olarak anlatılır (ADR-008), gizlenmez.
Komut 5 kritik: jüriye allowlist dışı isteğin güvenle reddedildiğini gösterir.

## İsteğe bağlı 6. komut (çok turlu diyalog)
"Geçmişi sil" → asistan onay ister → "evet" → silinir. Tehlikeli eylemde onay
mekanizmasını gösterir.

## Kapanış (10 sn)
"Niyet seçimi geliştirme kümesinde %100, bağımsız tutulmuş kümede %72; Whisper uyarlaması
FLEURS Türkçe ile devam ediyor. Arama sonucundan video seçme ve çok dilli TTS ileriki çalışma."

## Kayıt notları
- Ekran + mikrofon kaydı: OBS. Terminal fontu büyük, `--ui rich` denenebilir.
- Her komutun transkripti ve gecikmesi CLI'da görünür; raporda tabloya girer.
- Bu makinede yalnızca `firefox` ve `dolphin` kurulu; `apps.json`'da
  `dosya_yoneticisi.linux` için `["dolphin"]` kullan (commit edilmez).
- Platform: yalnızca Linux'ta denendi; `docs/testing.md` tablosuna işlenir.
