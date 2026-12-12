# 11 — Review-driven hardening, gateway v0.3 (2026-12-12)

An adversarial review of v0.2 (probes actually run, not guessed) found leaks and weaknesses. This step fixes what can be fixed and measured without the server; what could not be is listed at the end. 62 tests pass.

## Findings → fixes
| # | Finding (probed) | Fix |
|---|---|---|
| 1 | Production ran rules only (`PII_LLM` unset): ~40% of names caught, yet unmatched prompts could go to Claude (fail-open) | **Fail-closed:** nothing goes to Claude unless the local-LLM PII layer is active (`REQUIRE_PII_LLM=1` default). If that layer errors → `UNVERIFIED` → local |
| 2 | Evasions undetected: `9 8 9 1 8 6 9 8`, digits spelled out (EN/AR), zero-width chars, full-width digits, `john [at] acme [dot] com`, `+33` | `normalize.py` (strip Cf/zero-width, NFKC, drop diacritics/tatweel, with an index map back to the original text) + new patterns (`NUMSEQ`, `SPOKEN_NUMBER`, obfuscated e-mail, more country codes). All now detected |
| 3 | Plain `SHA-256(prompt)` in the log let me recover a phone number from the hash in 0.01 s | `prompt_hmac` = HMAC-SHA256 with a secret key |
| 4 | A rewritten + re-hashed log verified as intact; deleting the last entries was invisible | Chain is HMAC-keyed + `seq`; `verify_audit --print-anchor` / `--anchor N:HASH` detect tail truncation (anchor must be stored **off** the server) |
| 5 | Local-LLM PII call blocked the event loop (~7 s/request freezes every client) | Detection runs in `asyncio.to_thread`; redaction reuses the entities (no second LLM call) |
| 6 | No size limit, rate limit, quota; failed logins unlogged; `/health` leaked config | `MAX_PROMPT_CHARS` (8000), `RATE_LIMIT_PER_MIN` (30/client), failed-auth throttle per source IP + `auth_failed` audit events (wrong key never logged), `FRONTIER_DAILY_TOKENS`, `/health` minimal, details at authenticated `/v1/status` with counters |
| 7 | Audit chain forked with >1 worker | `flock` on the log + last line re-read under the lock (tested with 4 processes) |
| 8 | Unpinned deps, no CI, thin systemd sandbox, key location undefined | `requirements.txt` pinned, GitHub Actions (pytest + benchmark guard), deploy script: `REF` pin, `/etc/gateway/gateway.env` (640) for secrets, extra sandbox options, legacy-log rotation, prints an anchor |
| 9 | Date `2026-12-11` was flagged as a phone number (existing bug) | ISO-date guard |

## Measurements
- Rules-only benchmark, old vs new detector: **no regression** on v1 (100% / leak 0%), v2 (62% / 12%) and v3 (57% / 13%); +1 entity on v3. Caveat: that entity (`+33`) was a miss documented in `docs/09`, so v3 is no longer a clean held-out set for it. `FROZEN_v0.4.sha256` is intentionally left untouched: it describes v0.4, and `pii.py`/`names.py` changed.
- **Router, hand-labelled set (`bench/router_labelled.tsv`, 48 prompts): 88%.** Easy prompts: 26/26 kept local. Hard prompts: 16/22 sent to Claude. All 6 misses are open-ended hard questions with no keyword ("why do my pods restart…", a GDPR question). The first 36 prompts scored 100% only because I wrote them knowing the cues; the adversarial 12 were added afterwards and not tuned on. The set is small and written by the router's author — treat 88% as an upper bound.
- Optional `DIFFICULTY_LLM=1`: the private local model triages "easy" prompts that may be hard. **Implemented and tested with mocks only; its accuracy is unmeasured**, hence off by default.

## Not done / needs the server or real data
- **Item "better NER model / GPU":** no Ollama or GPU here. `NER_MODEL` is configurable; to evaluate a candidate run `NER_MODEL=<model> python bench/run_bench.py bench/arabic_pii_v3_heldout.txt --llm` on a machine with Ollama, and write a **new** held-out set (v3 is now partly seen).
- The server runs `qwen2.5:0.5b`; the 99% recall in `docs/09` was measured with `qwen3:8b`. With `PII_LLM=1` on the 0.5b model, quality is **unknown** — measure before enabling the Claude route in production.
- `deploy-gateway.sh` was only syntax-checked (`bash -n`). Some systemd options (e.g. `MemoryDenyWriteExecute`) may need relaxing on the real host: check `systemctl status gateway` after deploying.
- Not covered: per-IP throttling at Caddy level, log shipping/alerting, restart-persistent quotas (counters are in memory), prompt-injection handling of model output, no re-identification of placeholders in Claude's answer.

## Operating notes
1. Deploy, then edit `/etc/gateway/gateway.env`: `PII_LLM=1`, `ANTHROPIC_API_KEY=…`, restart the service.
2. After each deploy and daily: `python -m gateway.verify_audit /var/lib/gateway/audit.jsonl --key-file …` or `--key-hex $AUDIT_HMAC_KEY --print-anchor`, and keep the printed anchor somewhere the server cannot write.
3. Back up `AUDIT_HMAC_KEY` separately: without it the log cannot be verified.
