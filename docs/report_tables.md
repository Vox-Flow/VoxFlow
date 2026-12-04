# Rapor Tabloları

Rapora doğrudan girecek, veriden üretilmiş tablolar. Sayılar manifest ve kod
dosyalarından sayılmıştır; elle yazılmamıştır. Kaynak değişirse bu dosya yeniden
üretilmelidir.

---

## Tablo 1 — Karar kayıtları özeti (Bölüm 4)

Kaynak: `docs/decisions.md` (13 ADR). "Durum" sütunu ADR'lerin birbirini geçersiz
kılma ilişkisini gösterir; rapor okuyucusu hangi kararın yürürlükte olduğunu bu
sütundan görür.

| ADR | Karar | Alternatif(ler) | Gerekçe | Durum |
|---|---|---|---|---|
| 001 | Hexagonal yapı, `Protocol` tabanlı arayüzler | Katmansız tek modül; ABC kalıtımı | Adaptörler (ASR, NLU, TTS, depo) iş mantığına dokunmadan değişebilsin | yürürlükte |
| 002 | Niyet kataloğuna `affirm`/`deny` | Onayı serbest metinle çözmek | Onay akışı belirleyici olmalı; "evet" bağlam dışında niyet değildir | yürürlükte |
| 003 | Görevde tarih isteğe bağlı, **tahmin edilmez** | Belirsiz tarihi en yakın güne yuvarlamak | Yanlış tarih sessiz hatadır; sormak doğrudur | yürürlükte |
| 004 | Geçmişe yalnızca **sonuçlanmış** turlar | Her turu yazmak | Yarım diyalog kaydı geçmişi kirletir | yürürlükte |
| 005 | Enter ile başlat / Enter ile bitir | Sürekli dinleme; wake word; basılı tutma | B5; gizlilik ve öngörülebilirlik | yürürlükte |
| 006 | Allowlist `config/apps.json`, `config/sites.json` | Kod içine gömmek; kullanıcıya serbest komut | B2/B8; genişletilebilir ama kod değişmeden | yürürlükte |
| 007 | Fine-tuning hedefi | — | ADR-008 ile netleştirildi | **kapatıldı** |
| 008 | Ana uyarlama izleği **Whisper (ASR)** | Qwen'i (NLU) eğitmek; hiçbirini eğitmemek | Hocanın şartı "hazır modeli kendi verinizle uyarlayın"; ASR'de ölçüm net (WER) | yürürlükte |
| 009 | **Qwen eğitilmez**, hibrit kullanılır | Qwen'i de uyarlamak; yalnız kural; yalnız LLM | Kural anında ve belirleyici; LLM yalnız serbest söyleyişte değer katar; Ollama yoksa sistem çalışır | yürürlükte |
| 010 | Uyarlama verisi: birincil **Common Voice TR** | FLEURS; Speech-MASSIVE; yalnız kendi kayıtlarımız | CC0 lisans, Türkçe hacim | **geçersiz** (ADR-011) |
| 011 | Uyarlama verisi **FLEURS Türkçe**'ye geçti | Common Voice'u Mozilla platformundan elle indirmek; beklemek | Common Voice Ekim 2025'te HF'ten kaldırıldı, hesap ve manuel onay gerektiriyor; FLEURS doğrudan indirilebiliyor | yürürlükte |
| 013 | Sesli yanıt: espeak varsayılan, **Piper isteğe bağlı** | Yalnız espeak; bulut TTS | espeak her OS'te var ama robotik; Piper yerel ve daha doğal. Bulut TTS güvenlik sınırıyla çelişiyor. Model **indirilmez**, kullanıcı gösterir; ses modeli CC BY-NC-SA 4.0 (ticari değil) | yürürlükte |
| 012 | `search_site` niyeti: **sonuç sayfası** açılır | İlk videoyu/sayfayı doğrudan açmak (yt-dlp / Data API); hiç eklememek | İlk sonucu seçmek üçüncü taraf API/kazıma gerektirir — yeni saldırı yüzeyi ve bulut bağımlılığı | yürürlükte |

**Dosyadaki sıra bozuktur** (ADR-010, ADR-009'dan önce yazılmış). Rapora bu tablo
numara sırasıyla girer.

---

## Tablo 2 — NLU değerlendirme kümeleri ve niyet dağılımı (Bölüm 5.1)

Kümelerin rolü farklıdır ve karıştırılmamalıdır: **geliştirme** kümesinin hataları
kuralları düzeltmek için kullanıldı, bu yüzden oradaki sonuç genelleme başarımı
değildir. Rapora giren sayı **tutulmuş** kümeden gelir.

| Küme | Rol | n | Bağlamlı | Slotlu |
|---|---|---|---|---|
| `nlu_dev_v1` | geliştirme | 66 | 11 | 26 |
| `nlu_test_v2` | **tutulmuş (dondurulmuş)** | 36 | 6 | 15 |
| `nlu_search_dev_v1` | geliştirme (yeni özellik) | 10 | 0 | 10 |
| `nlu_search_test_v1` | özellik testi | 10 | 0 | 10 |

### Niyet dağılımı

| Niyet | dev_v1 | % | test_v2 | % |
|---|---|---|---|---|
| `create_task` | 10 | 15,2 | 6 | 16,7 |
| `unsupported` | 10 | 15,2 | 5 | 13,9 |
| `open_app` | 8 | 12,1 | 4 | 11,1 |
| `create_note` | 7 | 10,6 | 4 | 11,1 |
| `list_tasks` | 6 | 9,1 | 3 | 8,3 |
| `open_website` | 6 | 9,1 | 3 | 8,3 |
| `unknown` | 5 | 7,6 | 3 | 8,3 |
| `cancel` | 4 | 6,1 | 2 | 5,6 |
| `show_history` | 3 | 4,5 | 2 | 5,6 |
| `clear_history` | 3 | 4,5 | 2 | 5,6 |
| `affirm` | 2 | 3,0 | 1 | 2,8 |
| `deny` | 2 | 3,0 | 1 | 2,8 |
| **Toplam** | **66** | | **36** | |

Tutulmuş küme, geliştirme kümesinin dağılımını korur (her niyette oran farkı ≤ %1,6)
ve **12 niyetin hepsini** temsil eder; makro-F1'in anlamlı olması buna bağlıdır.
İki küme arasında **tek bir cümle bile örtüşmez** (bir test bunu korur:
`test_nlu_holdout_manifest.py::test_holdout_does_not_overlap_dev_set`).

`search_site` kümeleri ayrı tutulmuştur: kuralları yazan kişi aynı anda test
örneklerini de yazdığı için bu 10 örnek "tutulmuş" sayılmaz, **özellik testi**dir.

---

## Tablo 3 — ASR veri kümesi (Bölüm 5.2)

Kaynak: FLEURS Türkçe (CC-BY-4.0), `experiments/asr/prepare_fleurs.py` çıktısı.
Sayılar iki ayrı makinede (Linux yerel ve Kaggle) birebir aynı üretilmiştir.

| Bölme | Örnek | Süre | Benzersiz cümle |
|---|---|---|---|
| train | 617 | 2,00 saat | — |
| val | 338 | 1,12 saat | 145 |
| test (dondurulmuş) | 743 | 2,61 saat | 329 |

| Denetim | Sonuç |
|---|---|
| Şema + dosya varlığı | ✔ geçerli |
| Ses biçimi | ✔ 16 kHz / mono / PCM-16 |
| Cümle ayrıklığı | ✔ train∩test = 0 · train∩dev = 0 · dev∩test = 0 |
| Konuşmacı ayrıklığı | ⚠ **veriden doğrulanamıyor** — kaynak kimlik yayımlamıyor |
| Metin–ses hizası | ✔ taban WER 0,257 (hizasız olsaydı ≈1,0 çıkardı) |

**743 satıra karşılık 329 benzersiz cümle** çıkması veri hatası değildir: FLEURS
*n-yönlü paralel* bir kümedir, aynı cümle birden çok konuşmacıya okutulur
(Conneau vd., 2022). Bu yüzden kimliksiz bir kaynakta bağımsızlığın tek kanıtı
cümle ayrıklığıdır ve doğrulayıcıya bu denetim eklenmiştir.

---

## Tablo 4 — Platform doğrulama durumu (Bölüm 6.8)

Kaynak: `docs/testing.md`. Boş hücre "denenmedi" demektir; "çalışıyor" anlamına
gelmez.

| Özellik | Linux | Windows | macOS |
|---|---|---|---|
| `--text` / `chat` akışları | ✔ | – | – |
| `voxflow info` | ✔ | ✔ | – |
| `voxflow devices` | ✔ | ✘ → #59 ile eklendi, Windows'ta denenmedi | – |
| `record` (veri toplama) | ✔ | ✔ | – |
| `listen` mikrofon kaydı | ✔ | ✔ | – |
| faster-whisper transkripsiyon | ✔ | ✔ (tek duman denemesi) | – |
| **Uygulama açma (gerçek)** | – | – | – |
| **Site açma (gerçek tarayıcı)** | – | – | – |

**İki dürüstlük notu rapora girmelidir:**
1. **macOS hiç denenmedi.** Kod yolu var, doğrulama yok.
2. **B2 ve B8 gereksinimleri hiçbir platformda gerçek ortamda doğrulanmadı** —
   uygulama ve site açma yalnızca mock ile sınandı. Birim testleri sabit argv ve
   allowlist filtresini doğruluyor, ama gerçek bir tarayıcının açıldığı
   gözlemlenmedi.
