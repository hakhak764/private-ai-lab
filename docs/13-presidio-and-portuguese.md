# Comparison with Presidio, Portuguese measurement, and what is still unmeasured

Everything below was produced by `bench/compare_presidio.py` and `bench/run_bench.py` (same metrics code, `bench/metrics.py`). Reproduce:
```
python bench/run_bench.py bench/arabic_pii_v3_heldout.txt -v                    # ours, rules only
python -m venv /tmp/pv && /tmp/pv/bin/pip install -r bench/requirements-compare.txt
/tmp/pv/bin/python -m spacy download en_core_web_sm        # and pt_core_news_sm for Portuguese
/tmp/pv/bin/python bench/compare_presidio.py bench/arabic_pii_v3_heldout.txt --threshold 0.0
```
Presidio is **not** a project dependency. Caveats that apply to every number: all sets are synthetic and author-written; our rules were developed in the style of v1/v2; Presidio was used untuned with its default recognizers and one spaCy model (no Arabic model exists in its default setup); small sets, wide error bars.

## 1. Arabic/mixed sets — ours (rules only) vs Presidio default (`en_core_web_sm`)
| Set | Tool | ALL recall | Leak rate (PII sentences with nothing found) | Clean sentences falsely flagged | False-positive spans |
|---|---|---|---|---|---|
| v1 (seen, tuned on) | ours rules | 100% (86/86) | 0/45 | 0/12 | 6 |
| v1 | Presidio thr 0.0 | 69% | 2/45 (4%) | 9/12 | 53 |
| v2 held-out | ours rules | 62% (32/52) | 3/26 (12%) | 4/12 | 6 |
| v2 held-out | Presidio thr 0.0 | 67% | 3/26 (12%) | 4/12 | 24 |
| v3 held-out | ours rules | 57% (138/241) | 14/111 (13%) | 2/40 | 9 |
| v3 held-out | Presidio thr 0.0 | 70% (168/241) | 6/111 (5%) | 23/40 | 95 |
| v3 held-out | Presidio thr 0.5 | 59% | 12/111 (11%) | 23/40 | 79 |

Ours + 8B local model on v3 (`docs/09`): 99% (239/241), leak 0/111, false alarms 5/40. That figure is for `qwen3:8b`, **not** for the model on the server.

**Reading, without spin**
- Rules only, on v3, Presidio default finds **more** than our rules (70% vs 57%; leak 5% vs 13%) but flags 23 of 40 clean sentences (ours: 2/40). Ours is better on identifiers (phones, national IDs, IBAN, cards: 100% on v3) and precision; Presidio is better on names/places in Latin script. We have **not** shown that our system beats Presidio on recall.
- The measured advantage is only the combination: rules + local-model layer (99%/0% leak with the 8B model) plus fail-closed routing and the audit trail. Whether the small server model reaches that is unmeasured (section 3).
- Presidio can be tuned (custom recognizers, Arabic models); this is its generic starting point.

## 2. Portuguese (pt-BR) — `bench/pt_br_pii_v1.txt` (30 PII lines + 10 clean, written once before scoring, never tuned on)
| Tool | PER | LOC | PHONE | NATID (CPF/CNPJ) | ALL | Leak rate | Clean falsely flagged |
|---|---|---|---|---|---|---|---|
| Ours, rules only | 1/26 (4%) | 0/7 | 3/4 | 4/4 | 13/46 (28%) | 17/30 (**57%**) | 0/10 |
| Presidio `pt_core_news_sm`, thr 0.0 | 23/26 (88%) | 7/7 | 4/4 | 1/4 | 39/46 (85%) | 1/30 (3%) | 5/10 |
| Presidio `en_core_web_sm`, thr 0.0 | 24/26 (92%) | 7/7 | 4/4 | 3/4 | 43/46 (93%) | 1/30 (3%) | 9/10 |

**Reading:** our rules are **very weak on Portuguese names and addresses** (57% of sensitive sentences leave nothing detected). They cover CPF/CNPJ and Brazilian phones. For Portuguese, privacy rests on (a) the local-model layer and (b) fail-closed routing; neither is measured on Portuguese yet. The earlier statement that generic tools "miss" Portuguese names is **not supported**: on this set, Presidio found names well (with many false alarms). The NER prompt in `gateway/llm_ner.py` lists Arabic/English/French only; it was not changed (no tuning without a fresh second set).

## 3. `qwen2.5:0.5b` — not measured
This sandbox cannot download models (`registry.ollama.ai`, `ollama.com`, `huggingface.co` are blocked) and has no Ollama. Command for a machine with Ollama (the server):
```
NER_MODEL=qwen2.5:0.5b python bench/run_bench.py bench/arabic_pii_v3_heldout.txt --llm
NER_MODEL=qwen2.5:0.5b python bench/run_bench.py bench/pt_br_pii_v1.txt --llm
```
Treat any claim about the deployed model as unproven until these two numbers exist. A 0.5B model is expected to be much weaker than 8B; that is a hypothesis, not a result.

## Code change in this round
`NER_MODEL` now defaults to `LOCAL_MODEL` (then `qwen3:8b`), so the server no longer needs a separate NER model installed (test added).
