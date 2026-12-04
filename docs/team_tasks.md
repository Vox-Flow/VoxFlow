# Ekip Görevleri (GitHub Issues'a aktarılabilir)

Roller: **H** Helin (entegrasyon lideri), **İ** İremsu (ses/ASR), **M** Melike (veri/test/CLI). Her iş: sorumlu / destekçi / kabul kriteri / bağımlılık / test / çıktı. Her PR'ı başka bir üye gözden geçirir.

Haftalık rapor ve sunum iskeletleri: `docs/weekly/`.

## Güncel durum (5 Aralık 2026) — kanban: https://github.com/orgs/Vox-Flow/projects/3

**Bitti:** Faz 1 (metin modu), Faz 2 (ses hattı), Faz 3 (hibrit NLU), **Faz 4 (uyarlama
koşuldu ve ölçüldü)**. Dönem raporu 9 bölüm hâlinde yazıldı. Açık PR yok.

**Ölçülen başlıca değerler**

| Ölçüm | Değer | Kaynak |
|---|---|---|
| Kurallı NLU, tutulmuş küme | niyet 0,722 · işlem 0,694 | `2026-11-27_nlu_holdout_v2.md` |
| ASR tabanı (743 örnek) | base 0,2572 · small 0,1350 | `2026-11-27_asr_baseline_fleurs.md` |
| Uyarlama sonrası | **0,3035** (iyileşme yok) | `2026-11-28_asr_finetuned_ct2.md` |
| Uyarlama yinelemesi | yitim 6,38 → 1,10 | `2026-12-04_asr_kaggle_finetune_rerun.md` |

**Kalan tek ölçüm:** uçtan uca **sesli** işlem başarı oranı (#67/#41). Araçlar hazır,
36 cümlelik kayıt bekleniyor. FLEURS bu ölçüm için kullanılamıyor.

**Teslim adımları**

| İş | Sahip | Durum |
|---|---|---|
| Rapor Bölüm 1–9 | Melike | ✅ |
| Sesli uçtan uca ölçüm (#67) | Melike | kayıt bekliyor |
| macOS doğrulaması | İremsu | yapılmadı, raporda eksik olarak yazıldı |
| Sürüm etiketi ve `main` birleştirmesi (#45) | Melike | sırada |

**İkinci aşama (teslimin parçası değil):** #3 gönüllü ses kaydı, #17 izin formu
kararları, #61 WASAPI.

## Faz 1 — tamamlanan iskelet
| # | İş | Sorumlu | Durum |
|---|---|---|---|
| 1 | Domain şemaları, port protokolleri | H | ✅ kod + test |
| 2 | Kurallı NLU baseline + tarih çözümleme | H / M | ✅ kod + test |
| 3 | JSON depo (atomik, yedek, bozuk dosya) | M | ✅ kod + test |
| 4 | Allowlist başlatıcı + config | H | ✅ kod + test (mock) |
| 5 | DialogueManager (eksik param, onay, iptal) | H | ✅ kod + test |
| 6 | CLI `--text`/`chat`/`info` | M | ✅ kod + test |

## Faz 2 — ses/ASR
| # | İş | Sorumlu | Destek | Kabul kriteri | Bağımlılık | Test/çıktı |
|---|---|---|---|---|---|---|
| 7 | `SounddeviceCapture` gerçek mikrofon doğrulaması | İ | M | 16 kHz mono, boş/sessiz kayıt hata verir, cihaz yoksa anlaşılır mesaj | #1 | manuel protokol + `docs/testing.md` |
| 8 | faster-whisper model seçimi (tiny/base) ve çevrimdışı yükleme | İ | H | `voxflow info` ASR hazır; uçak modunda transkript | #7, ekip onayı (indirme) | gecikme/bellek ölçümü `experiments/asr/` |
| 9 | 10+ kısa referans kaydı (açık izinli, anonim ID) + ASR manifest | İ | M | manifest şemaya uyar, transkriptler insan kontrollü | #8 | `datasets/manifests/asr_*.jsonl` |
| 10 | WER/CER baseline betiği | İ | M | sentetik manifestte çalışır | #9 | `experiments/asr/eval_wer.py` |

## Faz 3 — NLU
| # | İş | Sorumlu | Destek | Kabul kriteri | Bağımlılık | Test/çıktı |
|---|---|---|---|---|---|---|
| 11 | `OllamaInterpreter` (qwen2.5, JSON mod, sıkı doğrulama, fallback) | H | M | sunucu yokken CLI çökmez; şema dışı çıktı reddedilir | #1 | birim test (HTTP mock) |
| 12 | 50+ Türkçe komut NLU manifesti (farklı söyleyişler, unsupported, boş) | M | H, İ | en az 5 örnek/niyet; konuşmacı/varyant sızıntısı yok | – | `datasets/manifests/nlu_*.jsonl` |
| 13 | Kural vs Qwen karşılaştırma betiği (accuracy, macro-F1, slot EM, geçerli JSON, gecikme) | M | H | aynı test kümesi; rapor tablo | #11, #12 | `experiments/nlu/compare.py`, `experiments/reports/` |

## Faz 4 — eğitim (KARAR: Whisper ana izlek, ADR-008)
| # | İş | Sorumlu | Not |
|---|---|---|---|
| 14a | **ANA İZLEK** Whisper base fine-tune: konfig, manifest doğrulama, smoke test, gerçek eğitim, CT2'ye çevirme, baseline ile aynı testte karşılaştırma | İ (destek M) | iskelet `experiments/asr/` hazır; model indirme ekip onayıyla |
| 14b | (isteğe bağlı yan deney) Qwen2.5 LoRA — yalnızca zaman kalırsa; ana teslimin parçası değil | H | ADR-009 |
| 14c | Ses kayıt izin formu + kayıt protokolü + gönüllü konuşmacı planı (≥8 konuşmacı) | İ (destek M) | `docs/consent_form_tr.md` |
| 15 | Deney kayıt şablonu (config/seed/model/veri sürümü/metrik) | M | her iki izlek için ortak |

## Faz 5 — teslim
| # | İş | Sorumlu |
|---|---|---|
| 16 | 50 komutluk uçtan uca değerlendirme (intent acc ve işlem başarı oranı ayrı) | M |
| 17 | Windows/macOS kontrol listesi ve gerçek test kaydı | H |
| 18 | README/docs güncelleme, izlenebilirlik matrisi | M |
