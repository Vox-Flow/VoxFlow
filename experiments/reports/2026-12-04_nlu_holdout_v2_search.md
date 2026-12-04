# Deney: `search_site` sonrası tutulmuş kümenin yeniden ölçümü (nlu_test_v2, n=46)

| Alan | Değer |
|---|---|
| Tarih | 2026-12-04 |
| Koşan | Melike (Claude Code ile) |
| İzlek | NLU |
| Model + sürüm | rule_based (LLM yok) |
| Veri manifesti + sürüm | datasets/manifests/nlu_test_v2.jsonl (36 → 46; ADR-012) |
| Split | test, tutulmuş küme; yeni 10 örnek (nlu_v2_037–046) kural yazılırken görülmedi |
| Komut | `uv run python experiments/nlu/eval_rule_based.py datasets/manifests/nlu_test_v2.jsonl` |
| Donanım | Linux x86_64, CPU |

## Metrikler

| Metrik | 2026-11-27 (n=36) | **2026-12-04 (n=46)** |
|---|---|---|
| Niyet doğruluğu | 0,722 | **0,783** |
| Makro-F1 | 0,720 | **0,742** |
| Slot tam eşleşme | 0,694 | **0,739** |
| Ortalama gecikme | 0,19 ms | 0,16 ms |

İlk 36 satırdaki 10 hata aynen durmaktadır (bu PR o kuralları değiştirmedi). Yeni 10
`search_site` örneğinde niyet 10/10, slot 9/10: `google'dan en yakın eczaneyi arar mısın`
→ sorgu "en yakın eczaneyi" (belirtme eki düşürülmedi). Tutulmuş küme olduğu için bu hataya
göre kural ayarlanmadı; geliştirme örnekleri `nlu_search_dev_v1.jsonl` (10/10).

## Sınırlılık
Artış, kolay bir niyetin (sabit "site'da X ara" kalıbı) kümeye eklenmesinden gelir; eski
niyetlerdeki genelleme sorunu değişmedi. Hibrit/Qwen ile yeniden ölçüm yapılmadı.
