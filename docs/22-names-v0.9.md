# Names v0.9: bare names and Arabic names with no cue

**Goal.** Close the two gaps `docs/16` left open: a bare name with no title or cue ("Kerboua a rappelé"), and an Arabic full name with no kinship/title cue ("زكية الخضراوي اتصلت"). Regex only: no model, no extra memory.

## Protocol
1. A new set, `bench/names_unlisted_v3.txt` (40 PII + 20 clean), was written in one pass and frozen (`bench/FROZEN_names_v3.sha256`) **before** any rule change. `bench/check_unlisted.py`: 0 gold PER/LOC spans contain a lexicon word. Clean lines are chosen to trap the new rules: nisba adjectives (الطبي، الإلكتروني، الجهوي), ي-final nouns (المحامي), brands and capitalised French nouns ("Facture refuse…").
2. Baseline measured on v0.7 rules, then the rules were written.
3. **Caveat:** the same author wrote the set and the rules, after seeing the set's sentences. The frozen set stops later edits to the set, not bias in the rules. Treat v3 numbers as optimistic. No independent corpus was re-run this round (the public corpora in `docs/17` need Hugging Face, which is blocked in this environment).

## What changed (`gateway/names.py`, `_v09_rules`)
- **A4.** Arabic word without ال + an ال…ي nisba surname with a stem of 4+ letters. A stoplist removes ~150 nisba adjectives and ي-final nouns, and a list of nouns that start an idafa (قانون، ملف، طلب…). A conjunction glued to the name ("ونادرة") is stripped.
- **L6.** A capitalised Latin word after a role word (`de, à, avec, pourquoi, chez, mta3, m3a, 3ayet…`), or opening the sentence right before a verb (`a rappelé`, `demande`, `refuse`, `7ab`, `9al`, `ma`…). Brands, months, cities and ~120 common French capitalised words are excluded. Bare "a" only counts before a past participle, so Portuguese "Qual a diferença" is not hit.
- Both rules are **weak** (shape only): when the local-model layer is on, it must confirm them.

## Results (rules only)
| Set | Before (v0.7) | After (v0.9) |
|---|---|---|
| **names_unlisted_v3 (frozen, new)** | leak 75% (30/40) · FA 1/20 | **leak 5% (2/40)** · FA 1/20 |
| names_unlisted_v2 (frozen) | leak 9% (5/53) · FA 1/14 | leak 2% (1/53) · FA 1/14 |
| v3 Arabic held-out | leak 5% (5/111) · FA 2/40 · 13 FP spans | leak 3% (3/111) · FA 2/40 · 14 FP spans |
| old probe | leak 13% (5/39) · FA 0/5 | leak 8% (3/39) · FA 0/5 |
| v4 · v2 · v1 · dev · PT | 0% · 4% · 0% · 0% · 7% | 0% · 0% · 0% · 0% · 3% (FA unchanged on all) |
| Red team (disguised values) | 57/59 kept local | 58/59 (the unlisted Arabic name is now caught; health text with no identifier still leaks) |
| Post-hoc clean probe (36 everyday call-centre lines, written after the rules) | 3/36 flagged | 3/36 flagged (same three, none from v0.9) |

Router bench unchanged (88%). Tests: 186 pass.

## Still missed
- An Arabic name whose surname is not a ي nisba ("صفاء الحشيشة") or a single Arabic given name with no cue.
- A bare Latin name with no role word and no verb after it.
- Old false alarms remain: "طلب العميل تعويض", "الأستاذ الجامعي قدّم" (from the v0.7 kin/title rule).

## What may be said
See `docs/offer/05-claims-register.md`. Short form: "on a new frozen set of names outside our lists, written by us, rules alone now miss 5% of sensitive sentences (75% before this round); written by the same author, so optimistic; not yet measured on public corpora."
