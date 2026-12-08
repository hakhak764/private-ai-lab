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

## Step 1 — detector v0.2: regional phone / ID / IBAN formats
Added international formats for 14 countries, local mobile formats (SA/AE 05x, EG 01x, MA 06/07, TN 8-digit), UAE Emirates ID, Egyptian national ID, Saudi national ID/iqama, regional IBANs.

| Metric | v0 | v0.2 |
|---|---|---|
| PHONE recall | 60% | 100% |
| NATID recall | 25% | 100% |
| PER / LOC recall | 0% / 0% | 0% / 0% |
| All entities | 27% | 37% |
| **Leak rate** | **49%** | **29%** |
| False alarms (clean sentences) | 0/12 | 0/12 |

Caveat: v1 is also the development set. A separate held-out set (v2) will be written for the final, honest score.

## Step 2 — detector v0.3: rule-based names & places
Generic regional lexicons (Arabic-script and Latin first names, Gulf/Egypt/Levant/Maghreb cities), title cues (أم/أبو/دكتور/Mr/Mme/Eng…), address cues (حي/شارع/نهج/rue/Villa/Tower…), Arabic diacritics handled.

| Metric | v0.2 | v0.3 — dev set (v1) | **v0.3 — held-out (v2)** |
|---|---|---|---|
| PER recall | 0% | 100% | **48%** |
| LOC recall | 0% | 100% | **45%** |
| Numbers / IDs / IBAN / email | 100% | 100% | **100%** |
| All entities | 37% | 100% | **62%** |
| **Leak rate** | 29% | 0% | **12%** |
| False alarms on clean sentences | 0/12 | 0/12 | **4/12** |

**Why the gap matters:** the dev-set score is inflated because the rules were written while looking at it. The held-out set (written after v0.3, never used for tuning) gives the honest number: **62%**.
Misses: names outside the lexicon (هيثم، جواهر، Shamma, Lulwa), places with no cue word (التجمع الخامس، Heliopolis). False alarms: names that are also common words (سعيد "happy", كريم "generous", أمل "hope", جميلة "beautiful").
False alarms are the safe failure (request stays local); leaks are the dangerous one. Rules have hit their ceiling → next layer: context-aware detection with the local LLM (v0.4).
