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

## 4. Presidio as an optional extra layer (rules + Presidio PER/LOC)
`PII_PRESIDIO=1` unions Presidio's PERSON/LOCATION spans (`gateway/presidio_layer.py`, `en_core_web_sm`, threshold 0.0, off by default) with our rules; identifiers stay with our rules. If enabled but broken, the text is `UNVERIFIED` (routed local). Same data, same metrics code (`python bench/run_bench.py <set> --presidio`).

| Set | Detector | ALL recall | Leak rate | Clean sentences falsely flagged | False-positive spans |
|---|---|---|---|---|---|
| v3 held-out | rules only | 57% | 14/111 (13%) | 2/40 | 9 |
| v3 | Presidio alone (all types) | 70% | 6/111 (5%) | 23/40 | 95 |
| v3 | **rules + Presidio** | **78% (188/241)** | **5/111 (5%)** | 15/40 | 50 |
| v2 held-out | rules only | 62% | 3/26 (12%) | 4/12 | 6 |
| v2 | Presidio alone | 67% | 3/26 (12%) | 4/12 | 24 |
| v2 | **rules + Presidio** | **75%** | **1/26 (4%)** | 6/12 | 16 |
| PT-BR (30+10) | rules only | 28% | 17/30 (57%) | 0/10 | 0 |
| PT-BR | Presidio-en alone | 93% | 1/30 (3%) | 9/10 | 28 |
| PT-BR | **rules + Presidio** | **83% (38/46)** | **1/30 (3%)** | 5/10 | 9 |
| v1 (tuned on) | rules + Presidio | 100% | 0/45 | 7/12 (rules alone: 0/12) | 32 |

**Reading:** the combination has the best recall and lowest leak of the rule-based options on every held-out set, and fewer false alarms than Presidio alone because only PERSON/LOCATION are taken from it — but it **raises false alarms vs our rules** (v3: 2/40 → 15/40; v1: 0/12 → 7/12). A false alarm costs utility (the request is answered by the local model, not Claude), not privacy. It still misses 22% of v3 entities and 17% of PT entities; it is not a replacement for the local-model layer (rules + 8B: 99%, unmeasured combined with Presidio). The PT set was not tuned on, but Presidio's English model on Portuguese names is luck of capitalisation patterns, not a validated Portuguese detector. Synthetic data, small sets.

**Cost (`bench/measure_resources.py`, this 4-core/15 GB sandbox, v3 sentences):**
| Mode | Peak RSS of the Python process | First call | Median / p95 per detect() |
|---|---|---|---|
| rules only | 29 MB | 0.0 s | 0.1 ms / 0.2 ms |
| rules + Presidio | **159 MB** (+130 MB) | 1.0 s (model load) | 3.8 ms / 5.3 ms |

The lab server has **1 GB RAM** and also runs the local model and Caddy: +130 MB is material and **has not been measured on the server** (slower CPU, other processes). Latency here is small next to model inference. Enable on the server only after measuring `free -m` before/after.

## Code change in this round
`NER_MODEL` now defaults to `LOCAL_MODEL` (then `qwen3:8b`), so the server no longer needs a separate NER model installed (test added).
