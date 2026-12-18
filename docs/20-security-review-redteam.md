# 20 — Security review and red team (v0.8)

Scope: the gateway code, the PII/secret detectors, and the deploy scripts in `infra/`. Method: read the code, then attack the real gateway
(`bench/redteam.py`: 59 prompts, each hiding one sensitive value in a disguise, run through the actual `/v1/chat` handler with a mock
external model; **any** external call for such a prompt counts as a bypass; 2 control prompts must go external, so the test is not blind).
Evidence, not certification. Measured here in a sandbox, not on the server.

## Findings, by severity

| # | Severity | Finding | Evidence | Status |
|---|----------|---------|----------|--------|
| 1 | High | Disguised values reached the external model: digits spelled in French, phone / IBAN in base64, phone in hex or %-escapes, emoji keycap digits, ALL-CAPS name after "client", name with spaced letters, split `sk-ant-` key, French "mot de passe du serveur est X", `mysql -pSECRET`, 15-digit NIR | red team: **14 of 59** | Fixed: **2 of 59** left (see below) |
| 2 | Medium | Denial of service: the EMAIL regexes were quadratic on long runs of `[\w.+-]`; an 8000-char prompt (the allowed maximum) kept one worker busy | worst detector time **1454 ms → 57 ms** (`"ab"*4000`: 1454 → 11 ms) | Fixed (lookbehind) |
| 3 | Medium | `infra/setup-caddy.sh` (legacy) exposes Ollama directly behind one shared key: no PII check, no audit | code reading | Now refuses to run unless `ALLOW_LEGACY=1` |
| 4 | Low | No request-size cap before the body reaches Python (the 8000-char limit is checked after the body is read) | code reading | Caddy `request_body max_size 64KB` added in `deploy-gateway.sh` (checked by the script's `caddy validate`) |
| 5 | Low | In-memory rate-limit table never evicted: many source addresses grow memory | code reading | Evicted when > 5000 keys |
| 6 | Info | `_source_ip` trusts the first `X-Forwarded-For`. Safe only while the gateway listens on 127.0.0.1 behind Caddy | code reading | Documented; do not expose port 8080 |
| 7 | Info | `deploy-gateway.sh` defaults to `REF=main` and `pip install` without hashes (supply chain); systemd unit has no `SystemCallFilter`; `MemoryDenyWriteExecute` untested with spaCy; `gateway.env` readable by the service group (log HMAC key can be read by the service itself) | code reading | **Not changed** (cannot be tested here). Owner: pin `REF` to a commit, run `systemd-analyze security lab-gateway` and read the score |

## What is still NOT detected (known limits)

- A person's name that is in no list, has no cue word and is written in Arabic (`name unlisted arabic`): the optional tagger (docs/18) helps, rules do not.
- Health information with no name or number in it (`health only`): the router has no "health term" category. A recommended opt-in category, default off.
- Anything encoded twice, or in a cipher: only one level of base64 / hex / %-escape is decoded.
- Free-text meaning ("the patient from the third floor"): out of reach of pattern rules.

## Fix list (all measured against `bench/redteam.py`)

| Fix | Files | Red team after |
|-----|-------|----------------|
| Emoji keycap digits; French number words (dix … soixante, cent); French NIR; split / spaced letters collapsed | `normalize.py`, `pii.py` | 14 → 6 (with the items below) |
| Secrets: label with filler words, `-pPASS` / `--password X` flags, key split by spaces | `secrets.py` | |
| ALL-CAPS name after a strong cue | `names.py` | |
| base64 / hex / %-escape blobs decoded once and rescanned (`ENCODED`) | `pii.py` | 6 → **2** |

## No regression (before = after)

pytest 99 → 103 passed; router 88% (42/48); detection benches unchanged: v1 0% leak, v2 4%, v3 5% (2/40 false alarms), v4 0% (2/20), names_unlisted_v2 9% (1/14), PT 7% (1/10), probe 13%; secrets bench 0% leak, 1 false positive both before and after.
Cost of the decoder: it only looks at blobs of 16+ characters that decode to readable text, at most 20 per prompt; worst-case time on 10 pathological inputs stays under 60 ms.

Run: `python bench/redteam.py` and `python -m pytest -q tests/test_redteam.py`.

## Replay on every pull request

`bench/attack_replay.py` runs the red team, the injection set and the secrets set (invented data, no network, no secrets) in the `tests` workflow and writes the numbers to the job summary.
It fails the build if a new disguised value gets through (only the two documented limits are allowed), if injection detection drops below 13/16, if any secret sentence is missed, or if the detector takes 1 s or more on a pathological input.
The same gates are in `tests/test_attack_replay.py`. Own runner chosen over promptfoo: no new dependency or licence to check; the attack sets stay in the repo.
