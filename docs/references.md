# Kaynakça

Rapor Bölüm 3 (İlgili çalışmalar) ve Bölüm 5 (Veri) bu listeden beslenir.

**Kural:** Buraya yalnızca **gerçekten kullandığımız ya da okuduğumuz** kaynaklar girer.
Her girdinin künyesi yayımlanmış kaynaktan doğrulanmıştır (başlık, yazar, yıl,
arXiv/DOI). Doğrulanamayan atıf yazılmaz — `docs/report_outline.md` bu kuralı koyuyor.

Durum sütunu: **kullanıldı** = projede doğrudan kodu/verisi/modeli kullanıldı ·
**okundu** = metin okundu, rapora atıf yapılacak · **eklenecek** = ilgili üye okuyup
künyesini doğrulayacak.

---

## ASR — model ve yöntem

**[1]** Radford, A., Kim, J. W., Xu, T., Brockman, G., McLeavey, C., & Sutskever, I. (2022).
*Robust Speech Recognition via Large-Scale Weak Supervision.* arXiv:2212.04356.
<https://arxiv.org/abs/2212.04356>
→ **kullanıldı.** Whisper'ın kendisi. 680.000 saatlik çok dilli zayıf gözetimli eğitim.
ADR-008'in dayanağı: hazır modelin sıfırdan eğitime tercih edilmesi.

**[2]** Polat, H., Turan, A. K., Koçak, C., & Ulaş, H. B. (2024).
*Implementation of a Whisper Architecture-Based Turkish Automatic Speech Recognition (ASR)
System and Evaluation of the Effect of Fine-Tuning with a Low-Rank Adaptation (LoRA)
Adapter on Its Performance.* Electronics, 13(21), 4227.
<https://doi.org/10.3390/electronics13214227>
→ **okundu (tam metin; künye Crossref'ten doğrulandı).** Türkçe için Whisper + LoRA
uyarlaması; beş Türkçe veri kümesinde (METU MS, TNST, FLEURS, Mozilla CV, TASRT) uyarlama
öncesi/sonrası karşılaştırma. Bizim 6.6 ve 7.2 bölümlerimizin en yakın karşılaştırma noktası.
Raporda kullanılan sayılar (tam metinden):
- Tablo 3, FLEURS, uyarlamasız: base WER 0,31 / CER 0,09; small 0,17 / 0,04;
  large-v2 0,08 / 0,02. (Bizim base: WER 0,2586 / CER 0,0677, FLEURS tr test, n = 743.)
- Tablo 7, medium, Mozilla CV'nin %60'ı ile uyarlama (öğrenme oranı 5e-6, 72 sa):
  FLEURS WER 0,118 → 0,117 (−%0,85); TASRT 0,091 → 0,106 (+%16,48; tabloda "0,91"
  basılmış, yüzde fark 0,091 ile tutarlı). TNST'de CER −%23,40, WER −%2,16.
- Tablo 8, large-v2, FLEURS ve Mozilla CV'nin %80'i ile uyarlama (≈90 sa):
  FLEURS WER 0,083 → 0,047 (−%43,37).
- WER öncesi metin normalizasyonu ve FLEURS'ün hangi bölmesinin test edildiği tam metinde
  belirtilmemiştir; bu yüzden bizim sayılarımızla karşılaştırma yalnızca büyüklük düzeyindedir.

**[12]** Mercan, Ö. B., Çepni, S., Taşar, D. E., & Ozan, Ş. (2023). *Performance Comparison
of Pre-trained Models for Speech-to-Text in Turkish: Whisper-Small and Wav2Vec2-XLS-R-300M*
(Türkçe başlık: *Türkçe Konuşmadan Metne Dönüştürme için Ön Eğitimli Modellerin Performans
Karşılaştırması*). arXiv:2307.04765. <https://arxiv.org/abs/2307.04765>
→ **künye arXiv'den doğrulandı; okundu (İremsu).** Whisper-small,
Common Voice 11.0 Türkçe ile ince ayar: WER 0,16 / CER 0,04 (öğrenme oranı 1e-5, batch 32;
2000. adımda aşırı öğrenme gözlenmiş). Eğitimde hiç bulunmayan çağrı merkezi kayıtlarında
(≈3 sa) her iki model de yüksek WER vermiş (değer yalnızca şekilde, metinde sayı yok).
Alan uyuşmazlığı yorumumuzun (7.2) dış dayanağı. arXiv sayfası yayın yeri göstermiyor;
önbasım olarak anılır.

**[13]** Safaya, A., & Erzin, E. (2022). *Experiments on Turkish ASR with Self-Supervised
Speech Representation Learning.* arXiv:2210.07323. <https://arxiv.org/abs/2210.07323>
→ **künye arXiv'den doğrulandı; okundu (İremsu).** 6.500 saatlik
YouTube sesiyle Türkçe HuBERT ön eğitimi, CTC ile ince ayar. Bizim için önemli bulgu:
üç kelime ve daha kısa bölütlerde WER göreli olarak BASE'de %10, LARGE'da %6 artıyor
(Common Voice); yazarlar bunun niyet tanıma ve anahtar sözcük yakalama için önemli olduğunu
belirtiyor. Ayrıca haber alanına yanlılık ve gürültü/aksan karşısında sağlamlık eksikliği.
Teknik rapor; arXiv sayfası yayın yeri göstermiyor.

Not: [8]–[11] numaraları Helin'in NLU kaynakları için ayrılmıştır (PR #91).

**[3]** OpenNMT. *CTranslate2 — Fast inference engine for Transformer models.*
<https://github.com/OpenNMT/CTranslate2> (MIT)
→ **kullanıldı.** `int8` nicemleme ile CPU çıkarımı; çalışma zamanının temeli.

**[4]** SYSTRAN. *faster-whisper.* <https://github.com/SYSTRAN/faster-whisper> (MIT)
→ **kullanıldı.** Whisper'ın CTranslate2 üzerinde yeniden uygulaması. Projede varsayılan
ASR adaptörü (`adapters/asr/faster_whisper_adapter.py`).

## Veri kümeleri

**[5]** Conneau, A., Ma, M., Khanuja, S., Zhang, Y., Axelrod, V., Dalmia, S., Riesa, J.,
Rivera, C., & Bapna, A. (2022). *FLEURS: Few-shot Learning Evaluation of Universal
Representations of Speech.* arXiv:2205.12446. <https://arxiv.org/abs/2205.12446>
→ **kullanıldı.** Uyarlama verimizin kaynağı (ADR-011), CC-BY-4.0.
Künyeden doğrulanan ve bizim veri çözümlememizi açıklayan iki özellik:
102 dilde **n-yönlü paralel** (aynı cümle birden çok dilde/konuşmacıda okunur — test
bölmemizde 743 satıra karşılık 329 benzersiz cümle çıkmasının sebebi budur) ve dil başına
yaklaşık 12 saat konuşma.

**[6]** Ardila, R., Branson, M., Davis, K., Henretty, M., Kohler, M., Meyer, J.,
Morais, R., Saunders, L., Tyers, F. M., & Weber, G. (2020). *Common Voice: A
Massively-Multilingual Speech Corpus.* LREC 2020. arXiv:1912.06670.
<https://arxiv.org/abs/1912.06670>
→ **okundu.** ADR-010'un ilk tercihiydi (CC0). Mozilla Ekim 2025'te veri kümesini Hugging
Face'ten kaldırıp kendi platformuna taşıdığı için erişilemez oldu; ADR-011 ile FLEURS'e
geçildi. Rapor Bölüm 5'te bu geçişin gerekçesi olarak anılır.

## NLU — dil modeli

**[7]** Qwen Takımı (2024). *Qwen2.5 Technical Report.* arXiv:2412.15115.
<https://arxiv.org/abs/2412.15115>
→ **kullanıldı.** Hibrit NLU'nun isteğe bağlı LLM bacağı (ADR-009). Model **eğitilmedi**;
Ollama üzerinden hazır hâliyle, yapılandırılmış JSON üretmek için kullanıldı.
Lisans ayrımı önemlidir: `qwen2.5:1.5b` Apache 2.0, `qwen2.5:3b` Qwen Research License
(ticari kullanım ayrı izin ister) — ayrıntı ADR-009'daki lisans tablosunda.

**[8]** Parikh, S., Vohra, Q., Tumbade, P., & Tiwari, M. (2023). *Exploring Zero and
Few-shot Techniques for Intent Classification.* arXiv:2305.07157 (arXiv sayfasında
belirtilen yer: ACL 2023 Industry Track). <https://arxiv.org/abs/2305.07157>
→ **okundu (Helin; künye arXiv sayfasından doğrulandı).** Sıfır/az örnekle niyet
sınıflandırma. Bölüm 3.3'te qwen2.5 few-shot/zero-shot sonuçlarımızın (6.2) karşılaştırma
noktası.

**[9]** Chen, Q., Zhuo, Z., & Wang, W. (2019). *BERT for Joint Intent Classification and
Slot Filling.* arXiv:1902.10909. <https://arxiv.org/abs/1902.10909>
→ **okundu (Helin; künye arXiv sayfasından doğrulandı).** Ortak niyet/slot modeli ve
niyet ile slot ölçütleri. Slot tam eşleşme ölçütümüzün gerekçesi için. Not: arXiv
sayfası yayın yeri göstermiyor; önbasım olarak anılır.

**[10]** Büyük, O. (2023). *Joint intent detection and slot filling for Turkish natural
language understanding.* Turkish Journal of Electrical Engineering and Computer Sciences,
31(5), 844–859. <https://doi.org/10.55730/1300-0632.4021>
→ **okundu (Helin; künye yayıncı sayfasından doğrulandı).** ATIS'in Türkçe çevirisinde
BERT tabanlı ortak model (sayfadaki özete göre niyet doğruluğu %96,54, slot F1 %91,56).
Türkçe NLU için en yakın karşılaştırma noktası; veri ve görev bizimkinden farklıdır
(çevrilmiş ATIS, eğitilmiş model), doğrudan sayı karşılaştırması yapılmaz.

## NLU — ölçütler

**[11]** Opitz, J., & Burst, S. (2019). *Macro F1 and Macro F1.* arXiv:1911.03347 (v3,
2021). <https://arxiv.org/abs/1911.03347>
→ **okundu (Helin; künye arXiv sayfasından doğrulandı).** "Makro-F1" adı iki farklı
formülü kapsar (sınıf F1'lerinin ortalaması ve ortalama kesinlik/duyarlığın F1'i).
`experiments/nlu/eval_rule_based.py` sınıf başına F1'lerin aritmetik ortalamasını
hesaplar. Not: arXiv sayfası yayın yeri göstermiyor; önbasım olarak anılır.

## Eklenecek — ilgili üye okuyup künyesini doğrulayacak

Aşağıdaki başlıklar Bölüm 3 için gereklidir ama **henüz okunmadığı için künye yazılmadı.**
Okunmadan atıf yapılmaz.

| Konu | Sorumlu | Neden gerekli |
|---|---|---|
| Türkçe ASR literatürü (Whisper dışı yaklaşımlar, eklemeli dil zorlukları) | İremsu | 3.1'in gövdesi; CER'in WER'den belirgin düşük çıkmasının dilbilimsel açıklaması |
| Yapılandırılmış (JSON) çıktı üretimi, küçük dil modelleriyle ([8] yalnızca az örnekli niyet sınıflandırmayı kapsar) | Helin | 3.2'nin gövdesi; hibrit mimarinin literatürdeki yeri |
| Sesli asistanlarda güvenlik/izin modelleri | Melike | 4. bölümdeki güvenlik zincirinin karşılaştırması |

## Yazılım ve araçlar (atıf değil, kullanım kaydı)

- **Ollama** — yerel LLM çalıştırma. <https://ollama.com>
- **sounddevice / PortAudio** — mikrofon yakalama.
- **jiwer** — WER/CER hesaplama. Ölçümlerde `services/text_utils.normalize` ile
  normalize edilmiş metinler üzerinde çalıştırılır.
- **Hugging Face `transformers` + `datasets`** — Whisper uyarlama hattı
  (`experiments/asr/train_whisper.py`). `transformers<5` tavanı konmuştur: 5.x
  `Seq2SeqTrainer` API'sini değiştiriyor.
