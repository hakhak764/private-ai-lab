# 12 — Phase 6 start: runnable proof + offer kit (2026-12-12)

Goal: something a prospect can verify **without our server**, plus the material to sell it.

## Built
- [`demo/run_demo.py`](../demo/run_demo.py) — runs the real gateway in-process with two simulated upstreams (private model; a "Claude" recorder). 14 scenes in Gulf/Egyptian/Libyan Arabic, French, English and Brazilian Portuguese, including evasion attempts. It prints the **egress capture** (everything that would leave the machine, verbatim), searches it for the sensitive values, builds a proof report, tries 5 ways to tamper with the log, and shows the fail-closed behaviour. Exit code ≠ 0 if anything fails; it runs in CI.
- **Egress ledger** in the audit log: keyed fingerprint + size of every external payload (including failed attempts that fell back locally).
- [`gateway/report.py`](../gateway/report.py) — proof report from the log with four machine-checked invariants (I1 no PII sent out · I2 every external call accounted for · I3 intact keyed chain/anchor · I4 metadata only). Tests inject violations to show each invariant can fail.
- Brazil: CPF/CNPJ (check digits validated), `(11) 91234-5678`, `+55` — rules only; Portuguese names need the local-model layer and are **unmeasured**.
- [`docs/offer/`](offer/) — offer, pilot scope, outreach drafts (EN/AR/PT-BR), defensibility analysis with the weaknesses, sample proof report.

## Found by building it
The first demo run failed invariant I2: a request where Claude was unreachable had still *sent* its payload before failing, and the invariant wrongly treated that as local. The log was right; the checker was wrong. Failed external attempts now count as egress.

## Verified
- 71 tests pass; demo exits 0; rules-only PII benchmarks unchanged (v1 100%/0% leak, v2 62%/12%, v3 57%/13%).

## Not done / honest limits
- Upstream models are simulated: **no real Claude or Ollama call was made**. The server is not deployed yet.
- Demo uses the rules layer only; names/places need the local-LLM layer (measure `qwen2.5:0.5b` first, see `docs/11`).
- No comparison against a generic PII tool yet — promised in the roadmap, so no superiority claim is made anywhere.
- Prices, references and legal mapping in the offer kit are placeholders for you and local counsel.
