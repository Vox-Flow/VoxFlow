# Deney: Uçtan uca işlem başarı oranı — referans metin (güncel kod)

| Alan | Değer |
|---|---|
| Tarih | 2026-12-04 |
| Koşan | Melike |
| İzlek | Uçtan uca (metin girişi) |
| Model + sürüm | kurallı çözümleyici (LLM yok) @ c951ca3 |
| Veri manifesti | `nlu_dev_v1.jsonl` (66) ve `nlu_test_v2.jsonl` (36) |
| Split | geliştirme ve **dondurulmuş** test |
| Seed | yok (deterministik) |
| Donanım | Linux x86_64, CPU; model çalıştırılmadı |

## Neden bu ölçüm yeniden yapıldı

`2026-11-01_e2e_reference_text_v1.md` **bayattır**: 0,9394 değeri #21, #37 ve #38
numaralı düzeltmelerden önceki koda aittir. Aynı küme güncel kodla yeniden
koşulmuştur.

## Metrikler

| Küme | n | Niyet doğruluğu | İşlem başarı oranı |
|---|---|---|---|
| `nlu_dev_v1` (geliştirme) | 66 | 1,000 | **1,000** |
| `nlu_test_v2` (**tutulmuş**) | 36 | 0,722 | **0,694** |

Eski ölçüm (0,9394) geliştirme kümesinde alınmıştı; güncel kodla aynı küme 1,000
vermektedir. **Rapora giren sayı tutulmuş kümeden gelir: 0,694.**

## Gözlemler

Geliştirme kümesinde işlem başarısı ile niyet doğruluğu aynıdır (1,000); tutulmuş
kümede işlem başarısı (0,694) niyet doğruluğunun (0,722) **altındadır**. Aradaki
fark, niyeti doğru bulunduğu hâlde işlemin yanlış tamamlandığı örneklerden gelir —
örneğin `bu akşam için spor salonu görevi ekle` cümlesinde niyet doğru
(`create_task`) ama başlık `bu akşam spor salonu` olarak çıkarılmakta, tarih
ifadesi başlıktan ayrılmamaktadır.

Bu, projenin ana savının sayısal karşılığıdır: **niyet doğruluğu işlem başarısına
eşit değildir.**

### Hata örnekleri (protokol en az 3 istiyor)

| Girdi | Beklenen | Gerçekleşen |
|---|---|---|
| `bu akşam için spor salonu görevi ekle` | başlık "spor salonu", tarih "bu akşam" | başlık "bu akşam spor salonu", tarihsiz |
| `görev listemi aç` | `list_tasks` | `open_app` — "aç" fiili uygulama kuralını tetikliyor |
| `gerek yok` (bekleyen başlık varken) | `cancel` | `create_task` — ifade başlık sanılıyor |
| `alarm kur` | `unsupported` ("yapamıyorum") | `unknown` ("anlamadım") |

### Sınırlılıklar

- Yalnızca kurallı çözümleyici ölçülmüştür; hibrit sağlayıcı için Ollama bu
  makinede kurulu değildi. `eval_pipeline.py --provider hybrid` desteği vardır.
- Ölçüm **referans metinle** yapılmıştır, yani ASR hatası içermez. Gerçek sesle
  yapılan ölçüm ayrı bölümdedir.
- n = 36; %95 güven aralığı geniştir (kabaca ±0,15).

## Sonuç ve sonraki adım

Rapora girecek değerler: niyet doğruluğu **0,722**, işlem başarı oranı **0,694**.
Bu sayı sesli ölçümün **üst sınırıdır**: ASR hatası eklendiğinde başarı bu değerin
üstüne çıkamaz.
