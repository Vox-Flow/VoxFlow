# Deney: `search_site` eklendikten sonra tutulmuş kümenin korunması (nlu_test_v2, n=36)

| Alan | Değer |
|---|---|
| Tarih | 2026-12-04 |
| Koşan | Melike (Claude Code ile) |
| İzlek | NLU |
| Model + sürüm | rule_based (LLM yok) |
| Veri manifesti | `nlu_test_v2.jsonl` (36, **değiştirilmedi**); `nlu_search_test_v1.jsonl` (10, yeni) |
| Komut | `uv run python experiments/nlu/eval_rule_based.py <manifest>` |
| Donanım | Linux x86_64, CPU |

## Sonuç

| Küme | n | Niyet doğruluğu | Makro-F1 | Slot EM |
|---|---|---|---|---|
| nlu_test_v2 (tutulmuş, develop) | 36 | 0,722 | 0,720 | 0,694 |
| nlu_test_v2 (tutulmuş, feat/search-intent) | 36 | **0,722** | 0,720 | **0,694** |
| nlu_search_test_v1 (yeni özellik) | 10 | 1,000 | – | 0,900 |
| nlu_search_dev_v1 (kural yazılırken kullanılan) | 10 | 1,000 | – | 1,000 |

**search_site eklendikten sonra orijinal 36 örneklik tutulmuş kümede sonuç değişmedi
(0,722).** Yeni özellik kendi 10 örneğinde 10/10 niyet, 9/10 slot üretti
(`google'dan en yakın eczaneyi arar mısın` → sorgu "en yakın eczaneyi", belirtme eki
düşürülmedi; bu hataya göre kural ayarlanmadı).

## Dürüstlük notu
Bu PR'ın ilk sürümünde 10 örnek v2'ye eklenmiş ve 0,722 → 0,783 "artış" raporlanmıştı.
Aynı 36 örnekte sonuç birebir aynıydı; artış yalnızca kolay bir niyetin paydaya
eklenmesinden geliyordu. Ayrıca `search_site` kurallarını ve örnekleri aynı kişi yazdığı için
bu 10 örnek tutulmuş sayılmaz. Bu yüzden v2 36'da bırakıldı, örnekler ayrı manifeste alındı.
