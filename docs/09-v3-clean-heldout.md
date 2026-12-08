# 09 — Clean held-out result: v3 (2026-12-08)

**Protocol:** detector v0.4 frozen first (SHA-256 of `pii.py`, `names.py`, `llm_ner.py` in [`bench/FROZEN_v0.4.sha256`](../bench/FROZEN_v0.4.sha256), verified OK on the run machine), *then* v3 was written: 151 synthetic sentences, 241 entities, 15 countries (Gulf, Egypt, Levant, Iraq, Maghreb, Libya), Arabizi/Franco, English/French corporate text, 40 clean sentences with **new** trap words never mentioned in prompts or lexicons.

| v3 (held-out, clean) | Rules only | **Rules + qwen3:8b (on-device)** |
|---|---|---|
| PER recall | 40% | **99%** (120/121) |
| LOC recall | 52% | **100%** (63/63) |
| Structured (phone, ID, IBAN, card, email) | 98% | 98% |
| **All entities** | 57% | **99%** (239/241) |
| **Leak rate** | 13% | **0%** (0/111) |
| False alarms on clean sentences | 2/40 | 5/40 |
| Time | <1 s | 1036 s (~7 s/sentence, laptop CPU) |

**Missed:** `+33` French mobile (country code not in rules); `7amza` (Arabizi name with a digit).

**Over-flagging (manual review of 38 extra spans):** ~20 are fragments of real addresses (harmless — more of the address gets redacted); ~18 are true false positives — generic nouns tagged as places/names (العقد، المخزن، الفرع، الطرد، warehouse, moshkela), an organisation (بنك الكويت الوطني), and dialect "هادي" ("this") read as a name.

**Interpretation:** security goal met on this set — nothing leaked. The cost is over-redaction, which can degrade answers when non-sensitive prompts are sent to a frontier model. Next: precision filter for generic nouns, measured on a *new* held-out set; GPU or a small dedicated model for latency.
