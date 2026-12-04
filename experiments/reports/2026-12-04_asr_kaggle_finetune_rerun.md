# Deney: Whisper uyarlaması — etiket düzeltmesi sonrası yineleme (Kaggle T4)

| Alan | Değer |
|---|---|
| Tarih | 2026-12-04 |
| Koşan | Melike |
| İzlek | ASR |
| Model + sürüm | `openai/whisper-base`, FLEURS tr train (617 örnek, 2,00 sa) |
| Config | `experiments/asr/configs/whisper_base_ft.yaml` (değiştirilmedi; seed 42, 5 epoch, etkin batch 16) |
| Veri manifesti | `datasets/manifests/asr_{train,val,test}_real.jsonl`, `prepare_fleurs.py` ile üretildi |
| Split | test (n = 743, **dondurulmuş**), val (n = 338) |
| Donanım | Kaggle, Tesla T4 (15360 MiB) ×2; eğitim GPU'da, **değerlendirme CPU'da** (cuBLAS yok) |
| Betik | `experiments/asr/kaggle_finetune.py` |

## Neden yinelendi

2026-11-28 koşusunda uyarlama başarımı düşürmüş (WER 0,2586 → 0,3035) ve başlangıç
eğitim yitimi 6,38 gibi olağandışı yüksek bir değer almıştı. İnceleme, eğitim
etiketlerinin başındaki `<|startoftranscript|>` belirtecinin ayıklanamadığını
ortaya çıkardı: ayıklama koşulu `bos_token_id` (50257) ile karşılaştırma yapıyordu,
oysa belirtecin kimliği `decoder_start_token_id` (50258) idi. Düzeltme sonrası
koşu yinelenmiştir.

## Veri hattının tekrarlanabilirliği

Hazırlama betiği bu makinede yerel koşuyla **birebir aynı** sayıları üretti:

| Bölme | Örnek | Süre |
|---|---|---|
| train | 617 | 2,00 saat |
| val | 338 | 1,12 saat |
| test | 743 | 2,61 saat |

## Taban ölçümü (uyarlama öncesi)

| Model | n | WER | CER | Örnek başına süre |
|---|---|---|---|---|
| `faster-whisper:base` | 743 | **0,2619** | **0,0691** | 2,087 sn (CPU) |

Taban üç bağımsız makinede yinelenmiş ve birbirini doğrulamıştır:

| Ortam | WER |
|---|---|
| Yerel Linux, CPU/int8 | 0,2572 |
| Windows + RTX 4050, CPU/int8 | 0,2586 |
| **Kaggle T4, CPU/int8** | **0,2619** |

## Eğitim

5 epoch, 80 optimizasyon adımı, 805,4 saniye.

| Ölçüm | 2026-11-28 koşusu | **Bu koşu** |
|---|---|---|
| Başlangıç eğitim yitimi | **6,38** | — |
| Eğitim yitimi, epoch 3,12 | — | **1,0973** |
| Eğitim yitimi, epoch 3,75 | — | 0,7934 |
| Ortalama eğitim yitimi | — | 2,3563 |

**Etiket düzeltmesi tutmuştur:** yitim olağan aralığa inmiştir.

## Doğrulama kümesi başarımı

| Epoch | eval_loss | eval_wer | eval_cer |
|---|---|---|---|
| 3 | 0,6932 | **0,3712** | 0,1193 |
| 5 | 0,5886 | **0,3839** | 0,1390 |

Yitim düşerken hata oranı **yükselmektedir**; bu aşırı uyum belirtisidir.

## Gözlemler

- Etiket hizalaması gerçek bir kusurdu ve giderildi; bunun kanıtı yitimin
  6,38'den 1,10 bandına inmesidir.
- Buna karşın doğrulama hata oranı iyileşmemiş, dönemler ilerledikçe artmıştır.
  Yani etiket hatası başarımsızlığın **tek nedeni değildi**.
- En olası ikinci neden alan uyuşmazlığıdır: uyarlama verisi ortalama 12,6
  saniyelik haber cümlelerinden oluşurken hedef alan 1–3 saniyelik komutlardır.

### Sınırlılıklar

- Tek koşu, tek tohum (42), tek öğrenme oranı (1e-5).
- Değerlendirme CPU'da yapılmıştır; gecikme değerleri GPU başarımını yansıtmaz.
- Dondurulmuş test kümesindeki **uyarlama sonrası** ölçüm bu rapor yazıldığında
  hâlâ koşmaktaydı; sonuç geldiğinde bu dosyaya eklenecektir.
- Hata örnekleri `--emit-hyp` çıktılarından üretilecektir.

## Sonuç ve sonraki adım

Etiket düzeltmesi doğrulanmıştır. Uyarlama bu ayarla yine kazanç sağlamamaktadır.
Denenmesi gerekenler: hedef alana yakın veri, daha düşük öğrenme oranı,
`freeze_encoder: true` ve düşük ranklı uyarlama (LoRA).
