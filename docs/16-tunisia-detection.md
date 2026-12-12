# Tunisia-first detection upgrade (rules v0.6) — measured, with the limits of the measurement

Goal: raise detection of names/places in Tunisian Arabic (Arabic script), Arabizi and French **without a bigger model**. All sets are synthetic and written by the author of the rules; read the caveats before quoting a number.

## What changed (`gateway/names.py`, `gateway/pii.py`)
- Lexicons: Tunisian/Maghrebi first names (Arabic + Latin), family names, ~120 Tunisian places (governorates, Tunis suburbs and neighbourhoods; multi-word and numbered: "Lac 2", "El Menzah 9").
- Context rules: explicit cues ("je m'appelle", "اسمي", "mon nom est", "contactez/appelez", "ya X", "3ayetli X", "Si/Sidi/Hajj X", Mme/M./Dr), kinship cues ("أخي/بنتي/خالتي + name-shaped pair"), `Ben/Bent + Capitalised` (except places like "Ben Arous"), more address cues (lotissement, hôpital, clinique, عيادة, ولاية…).
- Precision: common words that are also names ("سعيد" happy, "نور" light, "أمل" hope…) are no longer flagged on their own — only with a title/cue or a known family name next to them.
- Tunisian tax ID (matricule fiscal `1234567/A/M/000`) → `TAXID`. CIN (8 digits), `+216` phones and TN IBAN/RIB were already covered.

## Protocol
1. `bench/tn_heldout_v4.txt` (108 lines) written **before** touching any rule; hash frozen (`bench/FROZEN_v4_before.sha256`); baseline measured.
2. Rules developed only against `bench/tn_dev.txt` (a different file).
3. v4 measured once after development (and again after a precision tweak triggered by a unit test, not by v4).
4. **The v4 result is inflated**: the author wrote v4 names/places and then wrote lexicons from the same head, so many v4 names are literally in the lexicons. Two controls were added: an ablation that removes the new lexicons (`bench/ablate_lexicons.py`) and a probe of names/places deliberately outside every lexicon (`bench/tn_unlisted_probe.txt`, checked by `bench/check_unlisted.py`; 1 of its 59 gold PER/LOC spans still contains a lexicon word).

## Results (rules only unless stated; recall = ALL entities, leak = PII sentences with nothing detected, FA = clean sentences flagged)
| Set | Before | After |
|---|---|---|
| v4 Tunisian "held-out" (88 PII + 20 clean) — **inflated by lexicon overlap** | 47% · leak 30% (26/88) · FA 5/20 | 98% · leak 0% · FA 2/20 |
| v4 with the new lexicons removed (context rules only) | — | 54% · leak 23% (20/88) · FA 2/20 |
| **Probe: names/places in no lexicon** (39 PII + 5 clean) — *the realistic number for unseen names* | 31% · leak 54% (21/39) · FA 0/5 | **46% · leak 41% (16/39)** · FA 0/5 |
| v3 Arabic (Gulf/Egypt/Levant/Maghreb, partly seen) | 57% · leak 13% · FA 2/40 | 66% · leak 7% · FA 2/40 |
| v2 held-out | 62% · leak 12% · FA 4/12 | 69% · leak 8% · FA 0/12 |
| v1 (tuned earlier) | 100% · leak 0% · FA 0/12 | 99% (85/86) · leak 0% · FA 0/12 |
| dev (tuned on — not evidence) | 63% | 99% |
| Portuguese (30 PII + 10 clean) | 28% · leak 57% | unchanged: no Portuguese rules added |

With the optional Presidio layer (`PII_PRESIDIO=1`, +~130 MB RAM, English model): v4 99% · leak 0% · FA 10/20; **probe 69% · leak 15% (6/39)** · FA 1/5; v3 83% · leak 4% · FA 16/40. Presidio alone on the probe: 69% · leak 15% · FA 4/5.

## Honest reading
- The improvement on **names the rules have never seen is real but modest**: recall 31% → 46%, leak 54% → 41%. For a client whose staff names are not in the lexicons, rules alone still miss roughly 4 in 10 sensitive sentences. The 98% figure must not be used in sales material.
- Lexicon coverage is the lever that works: it is only as good as the names/places the lexicon holds. A client-specific name/place list (`TERMS_DIR`, `docs/15`) is the cheap way to close the gap for known people and sites.
- On unseen names the English-model Presidio layer beat our rules (leak 15% vs 41%) at the cost of many false alarms on general text; it is optional because of memory (1 GB server) and was not measured on the server.
- Fail-closed routing (names unverified without the local-model layer → no external model) and the local-model layer remain the real protection; the local model on the server is still **unmeasured** (`infra/measure-detector.sh`).
- No Tunisian real-world sample was used. The v4 clean lines include trap words (سعيد, نور, أمل, "Salem"); false alarms on 20 clean lines are a tiny sample.
- Not done: Portuguese rules; phone numbers written in words in Derja; Arabic names with attached prefixes beyond و/ل/ب/ف.
