# VoxFlow — Yerel Türkçe Sesli Bilgisayar Asistanı

**Bilgisayar Mühendisliği Tasarım, 61. Grup** — Helin Mengüloğul, İremsu Pala,
Melike Nesrin Zaman
Resmî konu: *Ses Kayıtlarını Otomatik Yazıya Dönüştürme Uygulaması*

> **Bu dosyanın durumu.** Bölüm 1–8 yazıldı. Yalnızca 6.7 (sesli uçtan uca ölçüm)
> kendi ses kaydımızı bekliyor ve bu eksik ilgili yerde açıkça belirtilmiştir.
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
dışarıda bırakılmıştır (ADR-012, Bölüm 4.5).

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

Bu bölüm, projede **fiilen kullanılan ya da okunan** çalışmalarla sınırlıdır.
Okunmamış kaynağa atıf yapılmamıştır; künyelerin tamamı yayımlanmış kaynaktan
doğrulanmıştır (`docs/references.md`).

### 3.1 Konuşma tanıma

Whisper (Radford vd., 2022), 680.000 saatlik çok dilli ve çok görevli zayıf
gözetimli veriyle eğitilmiş bir kodlayıcı–çözücü modelidir. Çalışmanın temel
savı, ölçeğin görev başına ince ayara olan gereksinimi azalttığı; modelin pek çok
ölçütte sıfır atışla rekabetçi sonuç verdiğidir. Bu sav, projemizin başlangıç
kararını doğrudan belirlemiştir: sıfırdan bir Türkçe konuşma tanıma modeli
eğitmek yerine hazır bir modelin uyarlanması seçilmiştir (ADR-008).

Modelin özgün gerçeklemesi çıkarım için ağırdır. Projede, CTranslate2 motoru
üzerine kurulu faster-whisper gerçeklemesi kullanılmıştır; bu, 8 bit nicemleme
ile işlemci üzerinde çıkarımı pratik kılmakta ve "tamamen yerel çalışma"
gereksinimini karşılamaktadır.

Türkçe özelinde Polat vd. (2024), Whisper mimarisini beş ayrı Türkçe konuşma veri
kümesinde değerlendirmiş ve düşük ranklı uyarlama (LoRA) ile ince ayarın başarıma
etkisini incelemiştir. Uyarlamasız Whisper base modeli FLEURS üzerinde WER 0,31,
CER 0,09 vermiştir; bizim aynı boyuttaki modelimizin FLEURS Türkçe test bölmesindeki
değeri WER 0,2586, CER 0,0677'dir. Değerler aynı büyüklüktedir, ancak doğrudan
karşılaştırılamaz: çalışmada WER öncesi metin normalizasyonu ve FLEURS'ün hangi
bölmesinin kullanıldığı belirtilmemiştir; çıkarım gerçeklemeleri de farklıdır.
Çalışmanın uyarlama bulguları Bölüm 7.2'de bizim sonucumuzla karşılaştırılmaktadır.

Türkçenin sondan eklemeli yapısı WER ile CER'in birbirinden ayrışmasını açıklayan
bir etkendir: kök doğru tanınsa da tek bir ekteki hata bütün sözcüğü hatalı sayar.
Polat vd. (2024), veri kümesi metinlerinde ve model çıktılarında en sık
karşılaşılan sorunlardan birinin "ile", "ise", "de/da" gibi bağlaç ve eklerin
bitişik ya da ayrı yazılması olduğunu bildirmiş; bir veri kümesinde (TNST)
uyarlamanın CER'i %23,40 düşürürken WER'i yalnızca %2,16 düşürdüğünü
gözlemiştir. Bizim taban ölçümümüzde de CER, WER'in yaklaşık dörtte biridir
(0,0677 ve 0,2586).

Hedef alanımız kısa komutlardır ve bu, genel amaçlı ölçütlerle elde edilen
değerlerin doğrudan aktarılamayacağını gösterir. Safaya ve Erzin (2022), Türkçe
HuBERT modelleriyle üç sözcük ve daha kısa bölütlerde WER'in göreli olarak %6–10
arttığını bulmuş ve bunun niyet tanıma için önemine dikkat çekmiştir. Mercan vd.
(2023), Common Voice ile ince ayar yapılan Whisper-small modelinin bu veri kümesinde
WER 0,16'ya ulaştığını, ancak eğitimde hiç bulunmayan çağrı merkezi kayıtlarında
yüksek hata verdiğini raporlamıştır; bu, uyarlama verisinin alanının sonuç
üzerindeki etkisine bir başka örnektir.

### 3.2 Veri kümeleri

Common Voice (Ardila vd., 2020), kitle kaynaklı ve CC0 lisanslı çok dilli bir
konuşma derlemidir. Projede birincil uyarlama kaynağı olarak seçilmiş (ADR-010),
ancak veri kümesi dağıtım platformundan kaldırıldığı için erişilemez duruma
gelmiştir.

FLEURS (Conneau vd., 2022), 102 dilde, dil başına yaklaşık 12 saatlik bir konuşma
ölçütüdür ve **n-yönlü paralel** yapıdadır: aynı cümle birden çok dilde ve birden
çok konuşmacı tarafından okunur. Bu özellik veri çözümlememizi doğrudan
etkilemiştir; test bölmemizde 743 ses kaydına karşılık yalnızca 329 benzersiz
cümle bulunmasının nedeni budur (Bölüm 5.2). Veri kümesi konuşmacı kimliği
yayımlamadığı için konuşmacı ayrıklığı doğrulanamamakta, bölmelerin bağımsızlığı
yalnızca cümle ayrıklığıyla gösterilebilmektedir.

### 3.3 Doğal dil anlama

Qwen2.5 (Qwen Takımı, 2024), açık ağırlıklı bir büyük dil modeli ailesidir ve
yapılandırılmış çıktı (JSON) üretimini desteklemektedir. Projede model
**eğitilmemiş**, yalnızca kural tabanlı çözümleyicinin çözemediği serbest
söyleyişlerde isteğe bağlı bir bileşen olarak kullanılmıştır (ADR-009). Bu
tercihin gerekçesi ölçülmüştür: kendi karşılaştırmamızda hiçbir küçük dil modeli
tek başına kural tabanlı çözümleyiciye yetişememiştir (Bölüm 6.2).

### 3.4 Bu çalışmanın konumu

İncelenen çalışmalar ya konuşma tanımaya ya da dil anlamaya tek başına
odaklanmaktadır. Bu projenin farkı, iki katmanı birleştirip **aralarındaki hata
aktarımını ölçmesidir**: konuşma tanımanın ürettiği metin hatasının, niyet
çözümlemesini ve dolayısıyla gerçekleştirilen işlemi ne ölçüde bozduğu ayrı bir
ölçüt olarak raporlanmaktadır.

**Kaynak sınırlılığı.** Bu bölüm yedi çalışmaya dayanmaktadır. Konuşma tanıma
tarafında Türkçe Whisper uyarlaması, Türkçe ince ayar karşılaştırması ve kısa
bölütlerde hata artışı üzerine kaynaklar okunmuştur; Türkçe konuşma tanımada
alt-sözcük ve biçimbirim tabanlı modelleme literatürü ile niyet çözümleme
literatürü kapsamlı taranmamıştır. Bu, raporun bilinen bir eksiğidir.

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

### 4.4 Sesli yanıt

Sistem, sonucu terminalde gösterdiği gibi sesli olarak da bildirebilir. Varsayılan
sentezleyici işletim sistemiyle birlikte gelen `espeak` tabanlı bileşendir:
bağımlılıksızdır ve her platformda bulunur, ancak sesi robotiktir. Daha doğal bir
seçenek olarak Piper (ONNX, yerel, işlemci üzerinde) isteğe bağlı olarak
eklenmiştir (ADR-013).

İki kısıt bilinçlidir. Birincisi, **kod hiçbir model indirmez**; Piper ses modeli
kullanıcı tarafından indirilip yapılandırmada gösterilir, böylece "modeller yerel,
veri izinsiz dışarı çıkmaz" ilkesi korunur. İkincisi, kullanılan Türkçe ses
modelinin veri lisansı CC BY-NC-SA 4.0'dır; **ticari kullanıma kapalıdır** ve bu
kısıt karar kaydında açıkça belirtilmiştir. Bulut tabanlı sentez, güvenlik
sınırlarıyla çeliştiği için değerlendirme dışı bırakılmıştır.

### 4.5 Karar kayıtları

Tasarım kararları 13 ADR olarak kayıtlıdır. Özet tablo (neden / alternatif / karar /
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

Bu bölümdeki her sayı `experiments/reports/` altındaki bir ölçüm raporuna
dayanmaktadır. Ölçülmemiş hiçbir değer verilmemiştir.

### 6.1 Kurallı niyet çözümleme

| Küme | n | Niyet doğruluğu | Makro F1 | Slot tam eşleşme |
|---|---|---|---|---|
| `nlu_dev_v1` (geliştirme) | 66 | 1,000 | 1,000 | 1,000 |
| **`nlu_test_v2` (tutulmuş)** | 36 | **0,722** | **0,720** | **0,694** |

Geliştirme kümesindeki 1,000 değeri genelleme başarımı **değildir**: o kümenin
hataları kuralların düzeltilmesinde kullanılmıştır. Tutulmuş küme düzeltmelerde
hiç kullanılmamış, oluşturulduktan sonra dondurulmuştur.

**Hata çözümlemesi.** 11 hata rastgele dağılmamakta, dört öbekte toplanmaktadır:
(a) eş anlamlı fiil eksikliği — `sıfırla`, `not et`, `not alabilir misin` gibi
söyleyişler tanınmıyor (5 hata); (b) desteklenmeyen isteklerin `unknown` olarak
sınıflanması — `alarm kur`, `ışıkları kapat` için kullanıcıya "anlamadım" yerine
"bunu yapamıyorum" denmeliydi (3 hata); (c) niyet çakışması — `görev listemi aç`
ifadesinde `aç` fiili uygulama açma kuralını tetikleyip `görev` sözcüğünü
geçersiz kılıyor (1 hata, **en riskli** olanı: yanlış niyet sessizce yanlış
eyleme gidiyor); (d) bağlam kaçırma ve slot taşması (2 hata).

**Sınırlılık:** n = 36, %95 güven aralığı geniştir (kabaca ±0,15).

### 6.2 Yerel dil modeli karşılaştırması

Dört model aynı geliştirme kümesinde karşılaştırılmıştır. Hiçbiri tek başına
kural tabanlı çözümleyiciye yetişememiştir; ADR-009'daki "dil modeli eğitilmez,
yalnızca tamamlayıcı olarak kullanılır" kararının ölçülmüş gerekçesi budur.

| Model | Niyet doğruluğu |
|---|---|
| Kurallı çözümleyici | 1,000 |
| qwen2.5:3b (few-shot) | 0,879 |
| qwen2.5:3b (zero-shot) | 0,803 |
| qwen2.5:1.5b | 0,727 |

**Donanıma bağlılık.** Gecikme ölçümleri makineye özgüdür: aynı model işlemci
üzerinde 6434 ms, ekran kartı üzerinde 381 ms sürmüştür. Doğruluk değerleri iki
makinede aynı çıkmıştır; yalnızca gecikme değişmiştir.

### 6.3 Hibrit çözümleme

İlk hibrit kurulum, kurallı çözümleyici `unknown` döndürdüğünde dil modeline
başvuruyordu ve sonuç **kötüleşti**: 1,000 yerine 0,985. Nedeni, `unknown`
değerinin bir başarısızlık işareti değil **geçerli bir yanıt** olmasıdır; kuralın
doğru biçimde "anlamadım" dediği beş örnekten dördü dil modeline gidip yanlış
sınıflanmıştır. Yönlendirme ölçütü daraltıldıktan sonra (kısa onay/ret ifadeleri
ve anlamsız girdiler kuralda kalacak biçimde) sonuç 1,000'e dönmüştür.

### 6.4 Uçtan uca işlem başarısı — referans metinle

| Küme | n | Niyet doğruluğu | İşlem başarı oranı |
|---|---|---|---|
| `nlu_dev_v1` | 66 | 1,000 | 1,000 |
| **`nlu_test_v2`** | 36 | 0,722 | **0,694** |

İşlem başarı oranının niyet doğruluğunun altında kalması anlamlıdır: niyeti doğru
bulunan bazı örneklerde işlem yanlış parametreyle tamamlanmaktadır. İzinsiz yan
etki sayısı sıfırdır.

*Not:* Bu ölçümün Kasım ayındaki ilk sürümünde 0,9394 değeri raporlanmıştı; o
değer sonraki kural düzeltmelerinden önceki koda aittir ve **bayattır**. Ölçüm
güncel kodla yinelenmiştir.

### 6.5 Konuşma tanıma — uyarlama öncesi taban

FLEURS Türkçe test bölmesi (743 örnek, 2,61 saat), işlemci üzerinde int8:

| Model | WER | CER | Örnek başına süre |
|---|---|---|---|
| Whisper `base` | **0,2572** | 0,0673 | 0,67 sn |
| Whisper `small` | **0,1350** | 0,0339 | 2,02 sn |

Taban ölçümü **üç bağımsız makinede** yinelenmiş ve birbirini doğrulamıştır:
yerel Linux 0,2572; Windows + RTX 4050 0,2586; Kaggle T4 0,2619. Aradaki fark
donanım ve hesap türü farkıyla açıklanabilecek ölçektedir.

Karakter hata oranının kelime hata oranından belirgin düşük olması (0,067'ye
karşı 0,257), hataların sözcüğün tamamında değil **ek ve sözcük sınırı**
düzeyinde yoğunlaştığını göstermektedir; bu örüntü Türkçenin sondan eklemeli
yapısıyla tutarlıdır.

Bu ölçüm aynı zamanda veri hattının doğrulanmasıdır: metin ile ses eşleşmesi
bozuk olsaydı hata oranı 1,0 düzeyinde çıkardı.

### 6.6 Konuşma tanıma — uyarlama sonrası

Hazır `openai/whisper-base` modeli, hazırlanan FLEURS Türkçe eğitim bölmesiyle
(617 örnek, 2,00 saat) 5 dönem boyunca uyarlanmıştır. Değerlendirme **aynı
dondurulmuş test kümesinde, aynı betikle** yapılmıştır.

| | WER | CER |
|---|---|---|
| Taban (`base`) | 0,2586 | 0,0677 |
| **Uyarlanmış (CT2 int8)** | **0,3035** | **0,0894** |

Tablodaki uyarlanmış model değerleri (WER 0,3035, CER 0,0894), aşağıda anlatılan
etiket hatası **düzeltilmeden önceki** koşuya aittir. Düzeltilmiş koşunun
dondurulmuş test kümesindeki ölçümü bu rapora işlenmemiştir; o koşu için yalnızca
doğrulama kümesi değerleri verilmektedir.

**Uyarlama başarımı iyileştirmemiş, kötüleştirmiştir** (+0,0449 mutlak, yaklaşık
%17 göreli). Sonuç olduğu gibi raporlanmaktadır.

**Kök neden incelemesi.** İlk koşuda başlangıç eğitim yitimi 6,38 gibi olağandışı
yüksek bir değer almıştı. İnceleme, eğitim etiketlerinin başındaki
`<|startoftranscript|>` belirtecinin ayıklanamadığını ortaya çıkardı: ayıklama
koşulu `bos_token_id` (50257) ile karşılaştırma yapıyordu, oysa belirtecin kimliği
`decoder_start_token_id` (50258) idi. Model bu nedenle, kendisine verilmesi
gereken özel ön ek belirteçlerini içerik gibi tahmin etmeye zorlanıyordu.

Düzeltmenin ardından eğitim yinelendiğinde **yitim olağan aralığa inmiştir**
(üçüncü dönemde 1,10). Buna karşın doğrulama kümesindeki hata oranı iyileşmemiş,
dönemler ilerledikçe artmıştır (üçüncü dönem 0,3712, beşinci dönem 0,3839) — bu
aşırı uyum belirtisidir. Yani etiket hatası gerçek bir kusurdu ve giderildi, ancak
başarımsızlığın tek nedeni değildi.

En olası ikinci neden **alan uyuşmazlığıdır** (Bölüm 7).

### 6.7 Uçtan uca işlem başarısı — gerçek sesle

**Bu ölçüm tamamlanamamıştır.** Gerekli araçlar hazırdır (`--emit-hyp` ile
konuşma tanıma çıktısının kaydı, `--text-field hypothesis` ile aynı
değerlendirme hattının bu çıktıyla koşulması) ancak ölçüm için gereken
seslendirilmiş komut kümesi henüz toplanmamıştır.

Uyarlama verisi olarak kullanılan FLEURS bu ölçüm için **uygun değildir**: haber
ve ansiklopedi cümlelerinden oluşur ve niyet/slot altın etiketi içermez.

Tek örnekle yapılan ön deneme kayda değer bir bulgu üretmiştir: gerçek mikrofonla
kaydedilen `bu akşam için spor salonu görevi ekle` komutu, doğru biçimde yazıya
çevrilmesine karşın başlangıçta işleme dönüşmemiştir. İki bağımsız neden
ölçülerek saptanmış ve giderilmiştir (Bölüm 6.9). Düzeltmelerin ardından aynı ses
dosyası yeniden okutulmadan işlendiğinde komut doğru çalıştırılmıştır.

### 6.8 Platform doğrulaması

| Özellik | Linux | Windows | macOS |
|---|---|---|---|
| Metin modu ve etkileşimli kabuk | ✔ | – | ✔ (yalnızca metin modu) |
| Ortam/adaptör durumu | ✔ | ✔ | ✔ |
| Mikrofon kaydı (`listen`) | ✔ | ✔ | ✔ |
| Veri toplama (`record`) | ✔ | ✔ | ✔ (kusurlu, aşağıya bkz.) |
| Konuşma tanıma | ✔ | ✔ | ✔ (duman testi) |
| Uygulama açma (gerçek) | – | – | ✔ (tek uygulama) |
| Site açma (gerçek tarayıcı) | – | – | ✔ (tek site) |

**Sınanan kapsam dardır.** macOS denemeleri (macOS 26.6.2, Apple Silicon) tek
makinede ve tek kişiyle yapılmıştır. Konuşma tanıma `small` modeliyle mikrofondan
tek bir komutla denenmiştir; bu bir duman testidir, başarım ölçümü değildir.
Gerçek ortamda uygulama açma yalnızca bir uygulamayla, site açma ve arama
yalnızca bir siteyle ve metin komutuyla denenmiştir. Linux ve Windows'ta bu iki
işlev gerçek ortamda sınanmamıştır.

macOS denemesi de bir kusur ortaya çıkarmıştır: yaklaşık 42 kayıt denemesinin
ikisinde kayıt Enter ile durdurulamamış, dosya yazılmamıştır. Nedeni
belirlenmemiş, düzeltilmemiştir. Aynı denemede ikinci konuşmacının 36 cümlelik
kaydı tamamlanmıştır (`docs/testing.md`).

Windows denemesi somut bir kusur ortaya çıkarmıştır: varsayılan giriş aygıtı
sanal bir ses kablosu olduğunda kayıt sessiz alınmaktaydı ve kullanıcının başka
bir mikrofon seçme yolu yoktu. Aygıt listeleme komutu ve aygıt seçme seçeneği bu
bulgu üzerine eklenmiştir.

### 6.9 Sesli zincirin çalışır duruma getirilmesi

Gerçek sesle yapılan ilk denemede komutun işleme dönüşmemesinin iki nedeni
ölçülerek bulunmuştur.

**Alan bağlamının dili.** Konuşma tanıma modeline verilen bağlam metni ağırlıkla
İngilizce uygulama ve site adlarından oluşuyordu ve model çıktıyı İngilizceye
kaydırıyordu:

| Verilen bağlam | Çıktı |
|---|---|
| yok | bu akşam içine **spor salanı** göre de ekleyin |
| ad listesi (eski) | bu akşam içine **sports alanı** görevi ekleyin |
| Türkçe örnek cümleler (yeni) | bu akşamın içine **spor salanı** görevi ekleyin |

**Nazik emir kipi.** Konuşma tanıma modeli konuşmayı çoğunlukla bu kipte
yazmaktadır (`görevi ekle` → `görevi ekleyin`), kural tabanlı çözümleyici ise bu
çekimi tanımıyordu. Her iki düzeltmenin ardından aynı ses dosyası doğru biçimde
işlenmiştir.

### 6.10 Güvenlik

Dil modelinin ürettiği, biçimi geçerli ancak kullanıcının söylemediği bir tarihin
doğrulama katmanından geçtiği bir açık saptanmış ve kapatılmıştır. İzinli
sitelerde arama özelliği eklenirken kullanıcı metninin adres yapısını bozup
bozamayacağı düşmanca girdilerle sınanmıştır; ayraç karakterleri, dizin çıkma
denemeleri ve betik şemaları dâhil tüm denemelerde metin kodlanarak yalnızca
sorgu parametresi olarak kullanılmıştır. Ölçümlerin tamamında izinsiz yan etki
sayısı sıfırdır.

## 7. Tartışma

### 7.1 Niyet doğruluğu işlem başarısına eşit değildir

Projenin başında ayrı ölçütler tanımlanmasının gerekçesi ölçümle doğrulanmıştır.
Tutulmuş kümede niyet doğruluğu 0,722 iken işlem başarı oranı 0,694'tür; aradaki
fark, niyeti doğru bulunan ama yanlış parametreyle tamamlanan işlemlerden gelir.
`bu akşam için spor salonu görevi ekle` cümlesinde niyet doğru bulunmakta, ancak
tarih ifadesi başlıktan ayrılmadığı için "bu akşam spor salonu" adlı bir görev
oluşmaktadır. Kullanıcı açısından bu, yanlış niyet kadar sorunludur.

Ayrışma gerçek sesle daha da belirginleşmiştir. İlk gerçek kayıtta komut doğru
yazıya çevrilmiş olmasına rağmen hiçbir işlem üretilmemiştir; neden konuşma
tanıma hatasının kendisi değil, o hatanın kural eşleşmesini kırmasıdır. Tek
kelimelik bir çekim farkı (`ekle` → `ekleyin`) işlemi tamamen engellemiştir.
Yalnız kelime hata oranı raporlansaydı bu davranış görünmez kalırdı.

### 7.2 Uyarlama neden kazanç sağlamadı

Uyarlama sonucu beklentinin tersi çıkmıştır (WER 0,2586 → 0,3035). İki neden
birbirinden ayrılmıştır.

Birincisi gerçek bir **yazılım kusuruydu**: eğitim etiketlerinin başındaki özel
belirteç yanlış bir kimlikle karşılaştırıldığı için ayıklanamıyor, model özel ön
ek belirteçlerini içerik gibi tahmin etmeye zorlanıyordu. Kusurun varlığı
başlangıç yitiminin 6,38 olmasıyla fark edilmiş, düzeltmeden sonra yitim 1,10'a
inmiştir. Bu, düzeltmenin işe yaradığının ölçülmüş kanıtıdır.

İkincisi **alan uyuşmazlığıdır** ve kusur giderildikten sonra da sürmüştür.
Uyarlama verisi haber ve ansiklopedi cümlelerinden oluşmakta, ortalama cümle
süresi 12,6 saniye olmaktadır; hedef kullanım ise 1–3 saniyelik kısa komutlardır.
Model, hedef alandan uzak bir dağılıma uyum sağlamakta ve genel Türkçe başarımını
yitirmektedir. Doğrulama hata oranının dönemler ilerledikçe artması (0,3712 →
0,3839) bu yorumu desteklemektedir.

Bu riskin **ölçümden önce** kaydedilmiş olması önemlidir: hem ilgili karar
kaydında hem de sprint toplantı notlarında, uyarlama kazancının küçük kalabileceği
ve raporun bunu alan uyarlaması çerçevesinde ele alması gerektiği yazılıdır.
Sonuç bu nedenle sürpriz değil, öngörülmüş bir sonucun doğrulanmasıdır.

Polat vd. (2024) Türkçe için uyarlamanın kazanç sağlayabildiğini göstermiştir,
ancak sonuçları bu kazancın koşula bağlı olduğunu da göstermektedir. Whisper
large-v2, FLEURS ve Mozilla CV'nin %80'iyle yaklaşık 90 saat eğitildiğinde FLEURS
WER'i 0,083'ten 0,047'ye düşmüştür. Aynı çalışmada yalnızca Mozilla CV ile uyarlanan
medium modelin FLEURS WER'i neredeyse değişmemiş (0,118 → 0,117), uyarlama
verisinde bulunmayan bir veri kümesinde ise kötüleşmiştir (TASRT, 0,091 → 0,106;
%16,48; tabloda 0,091 değeri "0,91" olarak basılmıştır, yüzde fark 0,091 ile
tutarlıdır). Yani uyarlama verisinin dağılımı dışındaki kümelerde kayıp, o çalışmada da
gözlenmiştir; bizim sonucumuz bu örüntüyle tutarlıdır. Aradaki farkın diğer olası
kaynakları: veri miktarı (bizde 2 saat), model boyutu (base), eğitim süresi ve
yöntem (tam ince ayar yerine düşük ranklı uyarlama). Bunlar denenmemiştir; gelecek
çalışma olarak kaydedilmiştir.

### 7.3 Ölçüm kurgusu sonucu nasıl değiştirir

Proje boyunca ölçüm geçerliliğini bozan üç durumla karşılaşılmış ve üçü de
düzeltilmiştir. Bunlar yöntemsel bulgu olarak kaydedilmeye değerdir.

İlki, kural düzeltmelerinde kullanılan kümenin başarım raporlamasında da
kullanılmasıydı. Aynı küme üzerinde hem düzeltme yapmak hem başarım bildirmek
1,000 gibi gerçekçi olmayan bir değer üretir; bağımsız bir tutulmuş küme
oluşturulunca gerçek değer 0,722 çıkmıştır.

İkincisi, yeni bir özellik eklenirken test kümesinin genişletilmesiydi. Kümeye 10
yeni örnek eklendiğinde sonuç 0,722'den 0,783'e "yükselmiş" görünüyordu; oysa
aynı 36 örnekte sonuç değişmemişti. Artış sistemin iyileşmesinden değil paydanın
değişmesinden geliyordu. Küme eski hâline döndürülmüş, yeni örnekler ayrı bir
dosyaya alınmıştır.

Üçüncüsü, hesaplama ortamı değişirken test kümesinin süre sınırıyla kırpılmasıydı;
743 örnek 579'a düşünce sonuç önceki ölçümlerle karşılaştırılamaz hâle geliyordu.
Sınır yalnızca eğitim bölmesine uygulanacak biçimde düzeltilmiştir.

Üçünün ortak yanı, **sonucu değil ölçüm tabanını** değiştirmeleri ve bu nedenle
fark edilmelerinin zor olmasıdır.

### 7.4 Mimari kararın pratik karşılığı

Katmanlı yapının gerekçesi proje boyunca sınanmıştır. Veri kaynağı değiştiğinde,
sunum katmanı yeniden yazıldığında ve yeni bir niyet eklendiğinde iş mantığı
değişmemiştir. Benzer biçimde, güvenlik zincirinin dil modeline yalnızca niyet
seçtirmesi, modelin ürettiği uydurma bir tarihin işleme dönüşmesini engelleyen
düzeltmenin tek bir noktada yapılabilmesini sağlamıştır.

### 7.5 Sınırlılıklar

Değerlendirme kümeleri küçüktür (niyet çözümleme için 36 örnek); güven aralıkları
geniştir. Uyarlama tek koşu, tek tohum ve tek öğrenme oranıyla yapılmıştır.
Konuşmacı ayrıklığı kullanılan veri kümesinde doğrulanamamaktadır. Uçtan uca
sesli ölçüm tamamlanamamıştır. macOS üzerinde konuşma tanıma yalnızca duman testi
düzeyinde denenmiştir; uygulama/site açma işlevleri Linux ve Windows'ta gerçek
ortamda sınanmamıştır.

## 8. Sonuç ve gelecek çalışma

### 8.1 Yapılanlar

Tamamen yerel çalışan, güvenlik sınırları açıkça tanımlı bir Türkçe sesli komut
asistanı geliştirilmiştir. Sistem metin ve ses girişiyle uçtan uca çalışmakta,
otomatik testleri ağ bağlantısı ve model dosyası olmadan koşmaktadır. Üç katmanın
başarımı ayrı ayrı ölçülmüş, hazır konuşma tanıma modeli hazırlanan Türkçe veriyle
uyarlanmış ve uyarlama öncesi/sonrası aynı dondurulmuş test kümesinde
karşılaştırılmıştır.

Ölçülen başlıca değerler: niyet doğruluğu 0,722 ve işlem başarı oranı 0,694
(tutulmuş küme, referans metinle); konuşma tanıma kelime hata oranı 0,2572
(`base`) ve 0,1350 (`small`); uyarlama sonrası 0,3035.

### 8.2 Yapılmayanlar

Hedefte belirtilen "temiz ses koşullarında %90 doğru işlem seçimi" değerine
ulaşılmamıştır; tutulmuş kümede ölçülen değer 0,694'tür. Uyarlama başarımı
iyileştirmemiştir. Uçtan uca sesli ölçüm tamamlanamamıştır. Linux ve Windows'ta
gerçek ortamda uygulama/site açma sınaması yapılmamıştır.

Bilinçli olarak kapsam dışı bırakılanlar: görev ve not silme, düzenleme,
tamamlama; serbest komut çalıştırma; keyfî adres açma; sürekli dinleme ve
uyandırma sözcüğü; arama sonucundan ilk öğeyi seçme. Bu kararlar güvenilirlik ve
sınanabilirlik gerekçesiyle alınmış ve karar kayıtlarına yazılmıştır.

### 8.3 Gelecek çalışma

Öncelikli iş, hedef alana ait seslendirilmiş komut kümesinin toplanıp uçtan uca
sesli ölçümün tamamlanmasıdır. Uyarlama tarafında denenmesi gerekenler: hedef
alana yakın veriyle uyarlama, daha düşük öğrenme oranı, kodlayıcının dondurulması
ve tam ince ayar yerine düşük ranklı uyarlama. Kural tabanlı çözümleyicinin eş
anlamlı fiil dağarcığı genişletilebilir; hata çözümlemesi bu öbeğin tek başına
beş hatadan sorumlu olduğunu göstermektedir. Platform tarafında `record`
komutunun ara sıra durdurulamaması (macOS) giderilmeli, uygulama/site açma her üç
işletim sisteminde daha geniş biçimde sınanmalıdır.

## 9. Ekler

**Ek A — Kurulum ve çalıştırma.** Ortam kurulumu, çevrimdışı mod, ses ve konuşma
tanıma seçenekleri: `docs/setup.md`.

**Ek B — Komut kataloğu.** Desteklenen komut örnekleri, niyet karşılıkları ve
davranış notları: `README.md` komut tablosu.

**Ek C — Test ve sürekli tümleştirme.** Test listesi, platform doğrulama tablosu
ve bulgular: `docs/testing.md`.

**Ek D — Ekip ve görev dağılımı.** Üye tanımları ve iş paketleri: Bölüm 3.1–3.2
ve `docs/team_tasks.md`.

**Ek E — Gönüllü izin formu.** Katılım, saklama, geri çekilme ve ayrı bulut izni:
`docs/consent_form_tr.md`.

**Ek F — Karar kayıtları.** 13 karar kaydının tam metni: `docs/decisions.md`;
özet tablo: `docs/report_tables.md` Tablo 1.

**Ek G — Ölçüm raporları.** Tüm deney kayıtları: `experiments/reports/`.

## Kaynakça

Ardila, R., Branson, M., Davis, K., Henretty, M., Kohler, M., Meyer, J., Morais,
R., Saunders, L., Tyers, F. M., & Weber, G. (2020). *Common Voice: A
Massively-Multilingual Speech Corpus.* LREC 2020. arXiv:1912.06670.

Conneau, A., Ma, M., Khanuja, S., Zhang, Y., Axelrod, V., Dalmia, S., Riesa, J.,
Rivera, C., & Bapna, A. (2022). *FLEURS: Few-shot Learning Evaluation of
Universal Representations of Speech.* arXiv:2205.12446.

Mercan, Ö. B., Çepni, S., Taşar, D. E., & Ozan, Ş. (2023). *Performance
Comparison of Pre-trained Models for Speech-to-Text in Turkish: Whisper-Small and
Wav2Vec2-XLS-R-300M.* arXiv:2307.04765.

Polat, H., Turan, A. K., Koçak, C., & Ulaş, H. B. (2024). *Implementation of a
Whisper Architecture-Based Turkish Automatic Speech Recognition (ASR) System and
Evaluation of the Effect of Fine-Tuning with a Low-Rank Adaptation (LoRA) Adapter
on Its Performance.* Electronics, 13(21), 4227.

Qwen Takımı (2024). *Qwen2.5 Technical Report.* arXiv:2412.15115.

Radford, A., Kim, J. W., Xu, T., Brockman, G., McLeavey, C., & Sutskever, I.
(2022). *Robust Speech Recognition via Large-Scale Weak Supervision.*
arXiv:2212.04356.

Safaya, A., & Erzin, E. (2022). *Experiments on Turkish ASR with Self-Supervised
Speech Representation Learning.* arXiv:2210.07323.
