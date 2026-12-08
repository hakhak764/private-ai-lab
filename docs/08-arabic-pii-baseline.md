# 08 — Arabic-first PII benchmark: baseline (2026-12-08)

**Market focus:** enterprises in the Gulf, Egypt, the Levant and Maghreb (and European firms with Arabic-speaking customers) that want to use frontier AI without leaking customer data.

**Benchmark v1** ([`bench/arabic_pii_v1.txt`](../bench/arabic_pii_v1.txt)): 57 fully synthetic sentences — Gulf, Egyptian, Levantine and Maghrebi Arabic, Arabizi/Franco, English and French code-switching; 12 sentences contain no PII. All names, numbers and addresses are invented.

## Baseline — rule-based detector v0
| Type | Caught | Recall |
|---|---|---|
| CARD | 2/2 | 100% |
| EMAIL | 6/6 | 100% |
| IBAN | 5/5 | 100% |
| PHONE | 9/15 | 60% |
| NATID | 1/4 | 25% |
| **PER (names)** | **0/39** | **0%** |
| **LOC (addresses)** | **0/15** | **0%** |
| **All** | 23/86 | **27%** |

**Leak rate: 49%** — almost half of the sentences containing PII had nothing detected and would have reached an external AI unprotected. False alarms on clean sentences: 0/12.

Next: international phone/ID formats (SA, AE, QA, EG, LB, JO, MA, DZ), then Arabic/Arabizi name and address detection, re-measured on the same benchmark.
