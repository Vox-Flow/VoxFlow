# VoxFlow — Yerel Türkçe Sesli Bilgisayar Asistanı

**Bilgisayar Mühendisliği Tasarım, 61. Grup** — Helin Mengüloğul, İremsu Pala,
Melike Nesrin Zaman
Resmî konu: *Ses Kayıtlarını Otomatik Yazıya Dönüştürme Uygulaması*

> **Bu dosyanın durumu.** Bölüm 1, 2, 4 ve 5 yazıldı. Bölüm 3 kaynak okumasına,
> Bölüm 6.6–6.7 devam eden ölçümlere, Bölüm 7–8 ise o ölçümlerin sonucuna bağlı.
> Yazılmamış bölümler başlık olarak duruyor ve neyi beklediği yazılı.
> **Ölçülmemiş hiçbir sayı bu dosyaya girmez.**

---

## 1. Giriş

### 1.1 Problem

Konuşmayı yazıya çeviren sistemler yaygınlaştı, ancak günlük kullanımdaki sesli
asistanların çoğu sesi buluta gönderir. Bu üç sorunu birlikte getirir: ses verisi
kullanıcının denetiminden çıkar, internet kesildiğinde sistem çalışmaz, ve asistanın
hangi işlemi yapacağı kullanıcı için şeffaf değildir.

VoxFlow bu üç soruna karşı **tamamen yerel çalışan, sınırları açıkça tanımlı** bir
terminal asistanı önerir. Ses kaydı bilgisayardan çıkmaz; konuşma yerel bir modelle
yazıya çevrilir; çıkan metin yalnızca **önceden tanımlanmış bir işlem kümesinden**
birini seçebilir.

### 1.2 Resmî konu ile bağ

Projenin resmî başlığı "Ses Kayıtlarını Otomatik Yazıya Dönüştürme"dir. Otomatik
konuşma tanıma (ASR) bu projenin çekirdeğidir; asistan katmanı ise çevrilen metnin
**işe yarar ve ölçülebilir** olduğunu göstermek için vardır. Yalnız transkripsiyon
ölçülseydi tek bir metrik (WER) raporlanırdı; asistan katmanı sayesinde
"doğru yazıya çevirme" ile "doğru işlemi yapma" arasındaki farkı da ölçebiliyoruz.
Bu fark, raporun ana bulgularından biridir (Bölüm 7).

### 1.3 Katkılar

1. **Hexagonal (port/adaptör) mimari.** İş mantığı hangi ASR, NLU veya depolama
   adaptörünün bağlı olduğunu bilmez. Sahte (mock) adaptörlerle tüm sistem model ve
   ses donanımı olmadan sınanabilir — proje boyunca testlerin tamamı ağsız koşmuştur.
2. **Kurallı + yerel dil modeli hibrit anlama.** Kurallı çözümleyici anında ve
   belirleyicidir; yerel LLM yalnızca kuralın çözemediği serbest söyleyişlerde
   devreye girer. Dil modeli çalışmıyorsa sistem çalışmaya devam eder.
3. **Katmanlı güvenlik zinciri.** Dil modeli yalnızca bir *niyet* seçer; parametreler
   allowlist'e karşı doğrulanır; işlem sabit bir fonksiyon tablosundan çağrılır.
   Model ne komut üretebilir ne de keyfî adres açabilir.
4. **Hazır modelin kendi verimizle uyarlanması.** Whisper, Türkçe konuşma verisiyle
   fine-tune edilmiş ve **aynı dondurulmuş test kümesinde** uyarlama öncesi/sonrası
   karşılaştırılmıştır.
5. **Üç katmanlı değerlendirme protokolü.** ASR (WER/CER), NLU (niyet doğruluğu,
   makro-F1, slot eşleşmesi) ve işlem (başarı oranı) ayrı ayrı ölçülür. Bu ayrım,
   bir katmandaki hatanın diğerine nasıl taşındığını görünür kılar.

### 1.4 Kapsam dışı — bilinçli kararlar

Görev/not **silme, düzenleme ve tamamlama**; serbest komut çalıştırma; keyfî URL
açma; sürekli dinleme ve wake word; arama sonucundan ilk öğeyi seçme. Bunlar
yapılamadığı için değil, **ilk sürümün güvenilir ve test edilebilir kalması için**
dışarıda bırakılmıştır (ADR-012, Bölüm 4.4).

---

## 2. Gereksinimler

Gereksinimler iki kümeden gelir: ürün kararları (B) ve güvenlik/gizlilik sınırları (D).
Aşağıdaki tablo her gereksinimi **uygulayan kod** ve **doğrulayan test** ile eşler.
Tam hâli `docs/requirements_traceability.md` dosyasındadır; aşağıda özet verilmiştir.

### 2.1 Fonksiyonel gereksinimler

| # | Gereksinim | Uygulama | Doğrulama |
|---|---|---|---|
| B1 | Sınırları belirli, test edilebilir sistem; keyfî ajan yok | 13 sabit `Intent`, sabit eylem tablosu | **302 test**; ağsız ve modelsiz koşar |
| B2 | Yalnızca izinli uygulamalar açılır | `AllowlistLauncher` | `test_launcher.py` |
| B3 | Not/görev ekleme ve listeleme; silme/düzenleme yok | `JsonStore` (yalnız add/list) | `test_json_store.py` |
| B4 | Temel işlevler internetsiz | kurallı NLU, JSON depo | tüm testler ağsız |
| B5 | Enter ile başlat / Enter ile bitir | `cli.run_listen` | Linux + Windows elle doğrulandı |
| B6 | Eksikse sor, desteklenmiyorsa söyle | `DialogueManager` | `test_dialogue_flows.py` |
| B7 | Geçmişte metin + sonuç + zaman; **ham ses yok** | `HistoryEntry` | `test_json_store.py` |
| B8 | Yalnızca tanımlı siteler | `SiteSpec`, `_validate_url` | `test_validator.py` |
| B9 | İptal yalnızca bekleyen işlem için | `DialogueManager` | `test_dialogue_flows.py` |

### 2.2 Güvenlik ve gizlilik gereksinimleri

| Gereksinim | Nasıl sağlandı |
|---|---|
| Dil modelinin yazdığı komut **asla** çalıştırılmaz | Model yalnızca `Intent` seçer; işlem sabit tablodan çağrılır; `shell=False`, sabit argv |
| Kullanıcı metni URL gibi kullanılmaz | Taban adres allowlist'ten; arama sorgusu `quote_plus` ile kodlanır, 200 karakterle sınırlı |
| Transkripsiyon metni **güvenilmez girdidir** | Prompt injection denemeleri yalnızca slot değeri olur |
| Modeller yerel; veri izinsiz üçüncü tarafa gitmez | `local_files_only=True`; Ollama yalnız `127.0.0.1` |
| Ham ses kalıcı saklanmaz | Ses yalnızca bellekte (`PcmClip`); kayıt yalnız açık izinle |
| Olumsuz sonuç başarı gibi gösterilmez | Hata kodları (`E_AUDIO`, `E_ASR_UNAVAILABLE`, …) |

### 2.3 Hedef ve ölçüm ayrımı

Proje tanımında "temiz ses koşullarında %90 doğru işlem seçimi" bir **hedeftir**,
ölçülmüş sonuç değil. Rapor boyunca hedef ve ölçüm ayrı sütunlarda verilir;
hedefe ulaşılmadığı durumlar olduğu gibi raporlanır.

---

## 3. İlgili çalışmalar

*(Bekliyor — kaynak okumasına bağlı. `docs/references.md` içinde 7 künye
doğrulanmıştır: Whisper, FLEURS, Common Voice, Qwen2.5, Türkçe Whisper+LoRA,
CTranslate2, faster-whisper. Türkçe ASR literatürü ve NLU karşılaştırması için
dört başlık ilgili üyelerden bekleniyor. Okunmamış kaynağa atıf yapılmayacaktır.)*

---

## 4. Mimari ve tasarım

### 4.1 Katmanlar

Sistem hexagonal (port/adaptör) yapıdadır. Bağımlılık yönü her zaman içe doğrudur:
adaptörler domain'i bilir, domain adaptörleri bilmez.

| Katman | Sorumluluk |
|---|---|
| **Domain** | Pydantic sözleşmeler: `Intent`, `IntentResult`, `ValidatedCommand`, `ActionResult`, hata kodları |
| **Ports** | 8 protokol: `AudioClip`, `AudioCapture`, `SpeechRecognizer`, `IntentInterpreter`, `ActionExecutor`, `SpeechSynthesizer`, `Store`, `ResponsePresenter` |
| **Adapters** | Kurallı NLU, Ollama/Qwen, faster-whisper, sounddevice, JSON depo, allowlist başlatıcı, TTS, terminal sunumu |
| **Services** | Tarih çözümleme, doğrulama, diyalog yönetimi, dispatcher, orkestrasyon |
| **Wiring** | Yapılandırmaya göre adaptör seçimi; eksik bağımlılıkta güvenli geri düşüş |

Bu ayrımın pratik karşılığı: ASR kaynağı Common Voice'tan FLEURS'e geçtiğinde
(ADR-011) ve sunum katmanı yeniden yazıldığında **iş mantığında tek satır
değişmemiştir**.

### 4.2 Güvenlik zinciri

Konuşmadan işleme giden yol beş kapıdan geçer:

1. **Transkripsiyon** — çıkan metin güvenilmez girdi sayılır.
2. **Yorumlama** — kurallı çözümleyici veya dil modeli yalnızca bir `Intent` ve
   serbest metin parametreleri üretir. Model **komut, yol veya adres üretemez**.
3. **Doğrulama** — `CommandValidator` parametreleri allowlist'e karşı süzer;
   tanınmayan anahtarlar atılır, izinsiz uygulama/site reddedilir.
4. **Diyalog** — eksik parametre sorulur, yıkıcı işlemler onay ister
   (`clear_history`), bekleyen işlem iptal edilebilir.
5. **İşlem** — `ActionDispatcher` sabit bir fonksiyon tablosundan çağırır.
   Alt süreçler `shell=False` ve sabit argv ile başlatılır.

Dil modelinin uydurduğu bir tarihin doğrulamadan geçtiği bir açık bu zincirde
bulunmuş ve kapatılmıştır: model artık `date` anahtarı döndürse de atılır, tarih
her zaman kendi çözümleyicimizden geçer.

### 4.3 Niyet kataloğu

13 niyet vardır. Sekizi **eylem** üretir (`open_app`, `open_website`, `search_site`,
`create_note`, `create_task`, `list_tasks`, `show_history`, `clear_history`),
üçü **diyalog** niyetidir (`cancel`, `affirm`, `deny`), ikisi ise sistemin
sınırını bildirir: `unknown` (anlaşılmadı) ve `unsupported` (anlaşıldı ama
kapsam dışı). Bu ikisinin ayrı olması kullanıcıya farklı mesaj verilmesini sağlar
ve ölçümde de ayrı sınıf olarak değerlendirilir.

### 4.4 Karar kayıtları

Tasarım kararları 12 ADR olarak kayıtlıdır. Özet tablo (neden / alternatif / karar /
**durum**) `docs/report_tables.md` Tablo 1'dedir. Durum sütunu önemlidir: ADR-007
kapatılmış, ADR-010 ise ADR-011 ile geçersiz kılınmıştır.

---

## 5. Veri

### 5.1 NLU değerlendirme kümeleri

İki küme vardır ve **rolleri karıştırılmamalıdır**:

- **Geliştirme kümesi** `nlu_dev_v1` (n=66): kural düzeltmeleri bu küme üzerinde
  yapıldı. Buradaki sonuç genelleme başarımı olarak raporlanamaz.
- **Tutulmuş küme** `nlu_test_v2` (n=36): düzeltmelerde hiç kullanılmadı,
  dondurulmuştur. **Rapora giren NLU sayısı buradan gelir.**

Tutulmuş küme geliştirme kümesinin niyet dağılımını her niyette ≤ %1,6 farkla
izler ve 12 niyetin hepsini temsil eder; makro-F1'in anlamlı olması buna bağlıdır.
İki küme arasında tek bir cümle bile örtüşmez ve bunu bir test korur.

Bu ayrım sonradan fark edilmiş bir eksikliğin düzeltilmesidir: ilk ölçümlerde
kullanılan kümenin hataları kuralları düzeltmek için kullanılmış, böylece küme
bağımsızlığını yitirmişti. Dağılım tablosu: `docs/report_tables.md` Tablo 2.

### 5.2 Ses verisi

Uyarlama verisi **FLEURS Türkçe**'dir (CC-BY-4.0). İlk tercih Common Voice
Türkçe'ydi (ADR-010); Mozilla veri kümesini Ekim 2025'te Hugging Face'ten kaldırıp
kendi platformuna taşıdığı ve indirme hesap ile manuel onay gerektirdiği için
erişilemez oldu. ADR-011 ile FLEURS'e geçildi.

| Bölme | Örnek | Süre |
|---|---|---|
| train | 617 | 2,00 saat |
| val | 338 | 1,12 saat |
| test (dondurulmuş) | 743 | 2,61 saat |

Bu sayılar iki ayrı makinede (yerel Linux ve Kaggle) **birebir aynı** üretilmiştir;
hazırlama betiği rastgele örnekleme yapmaz, kaynak sırasını korur.

**Veri doğrulaması — beş denetim**

| Denetim | Sonuç |
|---|---|
| Şema ve dosya varlığı | ✔ |
| Ses biçimi (16 kHz / mono / PCM-16) | ✔ |
| Cümle ayrıklığı (train∩test, train∩dev, dev∩test) | ✔ hepsi 0 |
| Konuşmacı ayrıklığı | ⚠ **veriden doğrulanamıyor** |
| Metin–ses hizası | ✔ taban WER ≈ 0,26; hizasız olsaydı ≈ 1,0 çıkardı |

**İki sınırlılık açıkça kaydedilmiştir.** Birincisi, FLEURS konuşmacı kimliği
yayımlamaz; manifestte `speaker_id` alanı `unknown` yazılır ve uydurma kimlik
üretilmez. Konuşmacı-ayrıklık veri kümesinin resmî bölmelerine güvenilerek kabul
edilir, doğrulanmaz — Common Voice'a göre bir gerilemedir. Doğrulayıcı bu durumda
sızıntı denetimini atlar ama **sessizce geçmez, uyarı basar**.

İkincisi, FLEURS *n-yönlü paralel* bir kümedir: aynı cümle birden çok konuşmacıya
okutulur. Test bölmesinde 743 satıra karşılık 329 benzersiz cümle çıkmasının sebebi
budur. Kimliksiz bir kaynakta bölmelerin bağımsızlığını gösteren tek kanıt cümle
ayrıklığıdır; doğrulayıcıya bu denetim bu nedenle eklenmiştir.

**Alan uyuşmazlığı.** FLEURS haber ve ansiklopedi cümlelerinden oluşur (ortalama
12,6 saniye, 17 kelime); VoxFlow'un alanı 1–3 saniyelik kısa komutlardır. Uyarlamanın
"Türkçe konuşma" yönünde iyileştirme yapması beklenir, "komut alanı" yönünde değil.
Bu beklenti ölçümden **önce** kaydedilmiştir (ADR-011 ve sprint toplantı notları).

### 5.3 Kendi kayıtlarımız

İzin formu, kayıt protokolü ve `voxflow record` aracı hazırlanmıştır. Ses yalnızca
açık izinle ve anonim konuşmacı koduyla kaydedilir; ham ses depoya girmez, geri
çekilme hakkı formda tanımlıdır. Bu izlek **ikinci aşamadır**: uyarlama FLEURS ile
yapılmış, kendi kayıtlarımız ise uçtan uca sesli ölçüm için kullanılmıştır
(Bölüm 6.7).

### 5.4 Etik ve gizlilik

Ham mikrofon sesi kalıcı saklanmaz; geçmişte yalnızca metin, sonuç ve zaman damgası
tutulur. Kişisel veri dosyaları ve ses dizinleri sürüm denetimi dışındadır. Bulut
kullanımı için ayrı ve varsayılan olarak kapalı bir izin alanı tanımlanmıştır.

---

## 6. Deneyler ve sonuçlar

*(6.1–6.5 ve 6.8 ölçülmüştür; sayılar `experiments/reports/` altındaki 14 rapordan
derlenecektir. 6.6 uyarlama koşusunun sonucunu, 6.7 ise sesli uçtan uca ölçümü
bekliyor.)*

## 7. Tartışma

*(Bekliyor. Omurga hazır: niyet doğruluğu ile işlem başarısının ayrışması, uyarlamanın
alan uyuşmazlığı nedeniyle sınırlı kalması, ölçüm kümesi seçiminin sonucu nasıl
yanıltıcı gösterebildiği.)*

## 8. Sonuç ve gelecek çalışma

*(Bekliyor.)*

## 9. Ekler

*(Komut kataloğu, izin formu, görev dağılımı, kaynakça.)*
