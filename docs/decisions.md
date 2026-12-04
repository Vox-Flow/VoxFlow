# Karar Kaydı (ADR)

Her karar: bağlam, alternatifler, karar, etkiler, geri dönüş planı. Tarihler gerçek tarihtir.

## ADR-001 — Hexagonal (port/adaptör) yapı, Protocol tabanlı arayüzler (2026-10-19)
- **Bağlam:** ASR ve NLU sağlayıcıları değişebilir; hocanın fine-tune kararı belirsiz.
- **Alternatifler:** Tek dosya script; ABC miras hiyerarşisi; ağır framework.
- **Karar:** `typing.Protocol` ile yapısal arayüzler (`ports/protocols.py`), adaptörler `adapters/` altında. Mock adaptörler aynı kontratı uygular.
- **Etkiler:** Testler model olmadan koşar; Whisper/Qwen/fine-tuned model yalnızca yeni adaptördür.
- **Geri dönüş:** Protocol'ler soyutlama fazla gelirse ABC'ye çevrilebilir; adaptörler etkilenmez.

## ADR-002 — Niyet kataloğuna `affirm`/`deny` diyalog niyetleri eklendi (2026-10-19)
- **Bağlam:** `clear_history` onay gerektirir. "evet/hayır" bir eylem değil, diyalog tepkisidir.
- **Alternatifler:** Onayı DialogueManager içinde ham metinle eşleştirmek (NLU'yu atlar); `confirm_clear_history` gibi ayrı eylem niyeti.
- **Karar:** `Intent.AFFIRM` / `Intent.DENY` **yalnızca bekleyen onay varken** üretilir; bağlam yoksa "evet" → `unknown`. Eylem niyetleri kümesi (`ACTION_INTENTS`) değişmedi; kapsam genişlemedi.
- **Etkiler:** NLU kıyaslamasında (kural vs Qwen) onay turları da ölçülebilir.
- **Geri dönüş:** Niyetler kaldırılıp eşleştirme DialogueManager'a taşınabilir.

## ADR-003 — Görevde tarih isteğe bağlı, başlık zorunlu; tarih tahmin edilmez (2026-10-19)
- **Bağlam:** "görev ekle → ad sor" kabul akışı; "tarih eksikse sessizce tahmin etme" kuralı.
- **Karar:** `title` zorunlu (eksikse sorulur). `date` isteğe bağlı; verilmezse `null` olarak kaydedilir ve yanıt "tarihsiz" der. Anlaşılamayan tarih ifadesi hata üretir, bugüne çevrilmez.
- **Geri dönüş:** Tarih zorunlu istenirse `REQUIRED_PARAMETERS[CREATE_TASK]`'a `date` eklenir; akış otomatik olarak soru sorar.

## ADR-004 — Geçmişe yalnızca sonuçlanmış turlar yazılır (2026-10-19)
- **Karar:** `needs_clarification` / `needs_confirmation` ara turları kalıcı geçmişe yazılmaz; başarı, hata, iptal, desteklenmiyor, anlaşılamadı yazılır. Ham ses hiçbir zaman yazılmaz.
- **Gerekçe:** Geçmiş "gerçek işlem sonucu" içindir; ara sorular gürültüdür.

## ADR-005 — Kayıt kontrolü Enter ile başlat / Enter ile bitir (2026-10-19)
- **Bağlam:** Üç OS'de ham tuş yakalama (termios/msvcrt) farklı ve kırılgan.
- **Karar:** Faz 2'de `voxflow listen`: Enter → kayıt başlar, Enter → biter. Push-to-talk ya da wake word yok.
- **Geri dönüş:** `readchar`/`pynput` ile tek tuş desteği isteğe bağlı eklenebilir; kontrat değişmez.

## ADR-006 — Allowlist konfigürasyonu: `config/apps.json`, `config/sites.json` (2026-10-19)
- **Karar:** Uygulama komutu platform başına sabit argv listesi; `shell=False`. Site URL'leri yalnızca http/https; kullanıcı metni asla URL'ye girmez. Gerçek dosyalar `.gitignore`'da; `*.example.json` sürümlenir.

## ADR-007 — Fine-tuning hedefi (KAPATILDI, bkz. ADR-008) (2026-10-19 → 2026-10-20)
- **Durum:** 2026-10-20'de hoca yanıtı geldi: "Hazır bir modeli kendi verilerinizle fine-tune etmeniz yeterli; planladığınız şekilde ilerleyebilirsiniz." Yöntem seçimi ekibe bırakıldı. Karar ADR-008'de.
- **Donanım notu (ölçüldü):** RTX 3050 Ti Laptop 4 GB VRAM, 15 GB RAM.

## ADR-008 — Ana fine-tuning izleği: Whisper (ASR) (2026-10-20)
- **Bağlam:** Hoca "hazır model + kendi veri ile fine-tune" şartı koydu, hangi katman olduğunu ekibe bıraktı. Ders başlığı ASR. 4 GB VRAM.
- **Alternatifler:** (a) Qwen LoRA (komut→JSON): veri üretimi kolay, eğitim hızlı; ama ders başlığıyla bağı zayıf ve kurallı NLU zaten çalışıyor, "neden eğittiniz" sorusuna zayıf cevap. (b) İki izlek paralel: 3 kişilik ekipte dağınıklık riski. (c) Whisper.
- **Karar:** Tek ana izlek **Whisper fine-tune**. Taban `openai/whisper-base` (74M); tam fine-tune fp16 + gradient checkpointing 4 GB'a sığmalı; `small` yalnızca LoRA ile düşünülür. Eğitim HF transformers; çıkarım için CTranslate2'ye çevrilip mevcut `FasterWhisperRecognizer`'a takılır.
- **Veri:** ≥8–10 konuşmacı × ~100 komut × ~3 sn ≈ 1 saat hedef (ölçülmüş değil, hedef). Konuşmacı-ayrık split. İsteğe bağlı destek: Common Voice TR (lisans/erişim koşulları kullanılmadan önce doğrulanacak). Açık izin formu zorunlu (`docs/consent_form_tr.md`).
- **Metrikler:** WER/CER (konuşmacı-ayrık test), gecikme, bellek; ayrıca uçtan uca ASR→kurallı NLU işlem doğruluğu. Baseline = aynı testte fine-tune edilmemiş base.
- **Risk (açıkça):** Whisper Türkçeyi zaten iyi bilir; küçük veriyle genel WER'de büyük düşüş beklenmez. Kazanç alan sözcükleri (uygulama/site adları, komut kalıpları), kendi mikrofon/konuşmacılar ve kısa cümle halüsinasyonlarında aranır. Fark küçük çıkarsa da rapora yazılır.
- **Geri dönüş:** Eğitim 4 GB'a sığmazsa `tiny` ya da LoRA; o da olmazsa Colab/Kaggle T4 — yalnızca izin formunda bulut işleme maddesi varsa.

## ADR-010 — Uyarlama verisi: birincil Common Voice TR, ikincil kendi kayıtlarımız (2026-11-26)
- **Bağlam:** ADR-008 uyarlamayı yalnızca ekibin toplayacağı kayıtlara bağlamıştı. Kayıt
  aracı 4 Kasım'da hazır olmasına karşın 26 Kasım itibarıyla **sıfır kayıt** bulunmaktadır;
  izin formundaki iki alan (silme kanalı, imha tarihi) süreci bloke etmektedir. Ders
  sorumlusunun beklentisi, modelin hazır hâlde bırakılmayıp bir veri kümesiyle
  uyarlanmasıdır; verinin kaynağı konusunda bağlayıcı bir kısıt bulunmamaktadır.
- **Alternatifler:** (a) Yalnızca kendi kaydımızı beklemek — takvim riski yüksek, Faz 4
  hiç başlamayabilir. (b) Yalnızca hazır küme — alan sözcükleri ("firefox aç",
  "görevleri listele") öğrenilmez. (c) İkisi birden.
- **Karar:** **(c).** Birincil uyarlama verisi **Mozilla Common Voice Türkçe** (CC0);
  ikinci aşamada, toplanabilirse, kendi komut kayıtlarımız eklenir ve "genel veri + alan
  verisi" olarak ayrı raporlanır.
- **Gerekçe:** CC0 lisansı MIT depomuzla sorunsuzdur, konuşmacı kimliği içerdiği için
  konuşmacı-ayrık bölme yapılabilir ve yayımlanmış çalışmalarla karşılaştırılabilir bir
  referans sağlar (Whisper small Türkçe: ~%18 WER, uyarlama sonrası ~%12,9 bildirilmiştir).
  Speech-MASSIVE alan olarak daha yakındır ancak CC-BY-NC-SA lisansındaki ShareAlike
  maddesi, eğitilmiş modelin yayımlanması durumunda belirsizlik doğurduğu için birincil
  kaynak olarak seçilmemiştir.
- **Kapsam:** Tamamı değil, alt küme kullanılacaktır (eğitim ~2–3 saat, doğrulama ve test
  ~0,5'er saat). Konuşmacı-ayrık bölme zorunludur ve `experiments/asr/validate_manifest.py`
  ile denetlenir.
- **Etkiler:** Faz 4 artık gönüllü kaydına bağlı değildir; veri toplama değerli ama
  engelleyici olmaktan çıkmıştır. İzin formu eksikleri yine tamamlanmalıdır (#17).
- **Geri dönüş:** Common Voice erişimi veya lisans koşulları beklenenden farklı çıkarsa
  FLEURS Türkçe (CC-BY-4.0, 2,6 saat) alternatif olarak kullanılabilir.

## ADR-009 — NLU: Qwen eğitilmez, hibrit kullanılır (2026-10-20)
- **Karar:** Qwen2.5 (Ollama, hazır) **fine-tune edilmez**; yalnızca yapılandırılmış JSON üreten isteğe bağlı IntentInterpreter adaptörüdür. Üç NLU modu: `rule_based` (varsayılan, bağımlılıksız), `ollama`, `hybrid` (önerilen: önce kural, `unknown` dönerse Qwen). Her çıktı `CommandValidator`'dan geçer.
- **Gerekçe:** Kural anında ve belirleyici; LLM yalnızca serbest söyleyişte değer katar; Ollama yoksa sistem çalışmaya devam eder; injection yüzeyi küçülür.
- **Model seçimi (ölçüldü, 2026-11-01):** nlu_dev_v1'de qwen2.5 1.5b/3b, gemma3 4b, llama3.2 3b kıyaslandı (`experiments/reports/2026-11-01_nlu_ollama_model_bench.md`). Hiçbiri tek başına kurallıya (0.955) yetişmedi → hibrit doğrulandı. Varsayılan aday **qwen2.5:3b** (few-shot 0.879, 0.2 s); 6 GB VRAM makinede `qwen2.5:7b` denenecek. Gemma3 avantaj göstermedi.
- **Qwen fine-tune:** yapılmaz; "ileriki çalışma" olarak rapora yazılır.
- **Model lisansları (doğrulandı, 2026-11-05; indirilen model dosyalarından okundu):**
  | Model | Lisans | Serbest mi |
  |---|---|---|
  | `qwen2.5:1.5b` | Apache 2.0 | evet |
  | `qwen2.5:3b` | Qwen Research License | **hayır** — ticari kullanım ayrı izin ister |
  | `gemma3:4b` | Gemma Terms of Use | **hayır** |
  | `llama3.2:3b` | Llama 3.2 Community License | **hayır** |
  | Whisper, faster-whisper, CTranslate2 | MIT | evet |

  Ölçümlerde en iyi sonucu veren `qwen2.5:3b` serbest lisanslı değildir. Dönem projesi
  kapsamında kullanımı uygundur; kısıtsız kullanım gerekirse Apache 2.0 lisanslı 1.5B
  veya 7B sürümüne geçilmelidir. Gemma ve Llama yalnızca karşılaştırma amacıyla
  çalıştırılmış, hiçbiri dağıtılmamıştır. Depo kodu MIT lisanslıdır (`LICENSE`).

## ADR-011 — Uyarlama verisi FLEURS Türkçe'ye geçti (2026-11-27)
- **Karar:** ADR-010'daki birincil kaynak **Common Voice Türkçe**'den, orada yedek olarak
  yazılan **FLEURS Türkçe** (CC-BY-4.0) kaynağına geçilmiştir. Hazırlama betiği
  `experiments/asr/prepare_fleurs.py`; Common Voice betiği (`prepare_common_voice.py`)
  silinmedi, erişim geri gelirse kullanılabilir.
- **Gerekçe:** Common Voice Ekim 2025'te Hugging Face'ten kaldırılmış, Mozilla Data
  Collective'e taşınmıştır (`mozilla-foundation/common_voice_17_0` deposunda yalnızca
  README kalmış, "exclusively available through Mozilla Data Collective" diyor).
  İndirme artık hesap ve manuel onay gerektiriyor; ekipte arşivi olan yok. FLEURS
  `google/fleurs` deposundan doğrudan indirilebiliyor (test 464 MB, dev 199 MB,
  train 1,47 GB) ve ADR-010 bunu zaten yedek olarak adlandırmıştı.
- **Teknik farklar:**
  - FLEURS 16 kHz tek kanal ama **32 bit float** WAV dağıtır; protokol PCM-16 istediği
    için örnekler `soundfile` ile yeniden yazılır. **ffmpeg gerekmez** — bu makinede
    ffmpeg kırık olduğu için pratik bir kazanç.
  - FLEURS **konuşmacı kimliği yayımlamaz.** Manifestte `speaker_id` alanına `unknown`
    yazılır ve `quality_flags` içine `no_speaker_id` konur; uydurma kimlik üretilmez.
- **Dürüstlük notu (rapora yazılacak):** Konuşmacı-ayrıklık bu kaynakta **veriden
  doğrulanamaz**; veri kümesinin resmî train/dev/test bölmelerine güvenilmektedir.
  `validate_manifest.py` bu durumda sızıntı denetimini atlar ve uyarı basar — sessizce
  geçmez. Common Voice'ta bu denetim gerçekten çalışıyordu; bu bir gerilemedir ve
  raporda belirtilmelidir.
- **Etkiler:** Alan uyuşmazlığı büyüdü. FLEURS haber/ansiklopedi cümleleridir (ortalama
  12,6 saniye); bizim alanımız 1–3 saniyelik kısa komutlardır. Uyarlama "Türkçe konuşma"
  yönünde iyileştirir, "komut alanı" yönünde değil. Bu sınırlılık rapora yazılacaktır.

## ADR-012 — Niyet kataloğuna `search_site` eklendi; ilk sonucu seçme kapsam dışı (2026-12-04)
- **Bağlam:** Demoda "YouTube'da X ara / Google'da X arat" istendi. `open_website` yalnızca
  allowlist'teki sabit URL'yi açıyordu; arama metni taşıyan slot yoktu.
- **Alternatifler:** (a) Sonuç sayfasını açmak: site allowlist'te kalır, sorgu `search_url`
  şablonuna URL-encode edilerek girer. (b) İlk videoyu/sayfayı doğrudan açmak: yt-dlp ya da
  YouTube Data API gerekir; kodun kendisi üçüncü tarafa HTTP çağrısı yapar ve dönen veriye
  göre davranır (yeni saldırı yüzeyi, bulut/kota bağımlılığı, kırılgan kazıma). (c) Hiçbiri.
- **Karar:** **(a).** Ekip onayı 2026-12-04. Yeni niyet `search_site`, slotlar `site`
  (allowlist anahtarı) ve `query` (≤200 karakter, `quote_plus`). `config/sites.json`'da
  isteğe bağlı `search_url` alanı tam olarak bir `{query}` yer tutucusu içerir; başlangıçta
  doğrulanır. Şablonu olmayan sitede arama `E_NOT_ALLOWED` ile reddedilir. (b) rapora
  "ileriki çalışma" olarak yazılır.
- **Güvenlik:** B.2 korunur: kullanıcı metni URL'nin yalnızca sorgu değerine, kaçırılmış
  olarak girer; şema/host değişmez (`tests/unit/test_launcher.py`). Kurallı NLU'da arama
  kalıbı `unsupported` kalıplarından önce denenir ("google'da hava durumu ara" meşru
  aramadır); sonuç her durumda yalnızca allowlist'teki sitenin arama sayfasıdır.
- **Ölçüm etkisi:** `nlu_test_v2` **36'da donmuş kalır** (kuralı yazan kişinin yazdığı örnek
  tutulmuş sayılmaz). Yeni niyetin örnekleri ayrı: `nlu_search_dev_v1.jsonl` (kural yazılırken
  kullanıldı) ve `nlu_search_test_v1.jsonl` (kural yazılırken görülmedi, ama aynı kişi yazdı).
  Orijinal 36'da sonuç değişmedi (0,722); rapor: `experiments/reports/2026-12-04_nlu_holdout_v2_search.md`.

## ADR-013 — Sesli yanıt: pyttsx3/espeak varsayılan, Piper isteğe bağlı (2026-12-04)
- **Bağlam:** espeak Türkçesi anlaşılır ama robotik. Daha doğal yerel TTS istendi. Whisper
  ses→metin modelidir; yanıt üretimi için kullanılamaz.
- **Alternatifler:** (a) espeak ile kalmak, (b) Piper (ONNX, yerel, CPU), (c) bulut TTS (D
  maddesiyle çelişir, elenir).
- **Karar:** (a) varsayılan kalır: bağımlılıksız ve her OS'te var. (b) `tts.provider=piper`
  ile isteğe bağlı; kod model indirmez, `tts.model_path` kullanıcı tarafından gösterilir.
  Model: `tr_TR-dfki-medium` (rhasspy/piper-voices, 63 MB, 22,05 kHz, tek konuşmacı).
  Ekip onayı 2026-12-04 (Melike).
- **Lisans (model kartından okundu):** Piper kodu MIT; ses modeli DFKI veri kümesinden
  eğitilmiş, veri lisansı **CC BY-NC-SA 4.0** → ticari kullanım yok. Dönem projesi için
  uygundur; ADR-009'daki tabloya "serbest değil" olarak eklenir. Model depoya konmaz.
- **Ölçüm (Linux, CPU, 2026-12-04, Melike):** sentez gecikmesi "Merhaba, ben VoxFlow."
  için 0,05 s; 70 karakterlik arama yanıtı için 0,16 s (çalma süresi hariç). Ses espeak'ten
  belirgin daha doğal (öznel, tek dinleyici). Windows/macOS'ta denenmedi.
- **Geri dönüş:** paket/model yoksa uyarı + sessiz fallback; demo espeak ile de çalışır.

