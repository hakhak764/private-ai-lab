# 10 — Hybrid gateway v0.2 (2026-12-11)

Phase 4 completed in code: [`gateway/router.py`](../gateway/router.py) + [`gateway/app.py`](../gateway/app.py). 26 tests pass (`pytest`).

## Routing policy (first match wins — privacy always beats cost/quality)
| # | Condition | Route | `reason` |
|---|---|---|---|
| 1 | PII found, or the PII layer could not verify | local | `pii_detected` |
| 2 | client sent `mode: "local"` | local | `client_requested_local` |
| 3 | `ANTHROPIC_API_KEY` not set | local | `frontier_not_configured` |
| 4 | client sent `mode: "frontier"` (PII-free by rule 1) | Claude | `client_requested_frontier` |
| 5 | difficulty = hard | Claude | `hard_no_pii` |
| 6 | difficulty = easy | local | `easy_stays_local` |

`mode: "frontier"` can never override rule 1: a prompt with PII stays local whatever the client asks.

## What changed from v0.1
- **Difficulty router** (new): transparent heuristic, no model call, nothing sent anywhere. Cues: code, technical terms, analysis/comparison, long-form writing (English/French/Arabic), length, multiple questions. Score ≥ 3 = hard; one passing keyword is not enough, several distinct ones are.
- **Fallback:** if Claude fails, the prompt (PII-free by construction) is answered by the local model; logged as `frontier_failed_fallback_local`, `fell_back: true`.
- **Audit log** now records `difficulty`, `difficulty_score`, `difficulty_cues`, `fell_back` and Claude `usage` (input/output tokens). Still never the prompt itself; chain verification unchanged.
- `mode` is validated (`auto | local | frontier`), anything else → 422.
- Claude still receives `redact(prompt)` (defence in depth), even though rule 1 already keeps PII-bearing prompts local.

## Honest limits
- The difficulty score is a keyword heuristic, not a measured classifier. It will misjudge some prompts in both directions; scores and cues are logged so it can be tuned on real traffic. Threshold and cues are untested against a labelled set.
- Tokens are logged, not a currency cost: prices change, so convert tokens to cost at reporting time.
- Not yet redeployed: run `infra/deploy-gateway.sh` and set `ANTHROPIC_API_KEY` in the service environment to enable the Claude route on the server. Tests use mocked transports; no real Claude or Ollama call was made in this session.

> Update 2026-12-12: an adversarial review changed several defaults (frontier is now fail-closed, keyed audit log, limits). See [`11-hardening-v0.3.md`](11-hardening-v0.3.md).
