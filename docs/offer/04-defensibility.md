# What is defensible — and what is not

## Honest starting point
The gateway code is small. Someone with an AI coding assistant could rebuild a routing proxy in a weekend, and open-source PII tools (e.g. Presidio) exist. Selling "a proxy" is not a business. The value must come from things that are **not code**, or not quickly copyable.

## What is hard to copy
1. **Evidence, not claims.** A hash-chained, keyed, off-box-anchored log; a record of exactly what left (keyed fingerprint + size); machine-checked invariants in a report the client re-verifies. Most vendors say "we never send PII"; this one lets the client check.
2. **Measured detection in the client's languages.** A benchmark of Gulf / Egyptian / Levantine / Maghrebi Arabic, Arabizi, French and mixed text; a protocol that freezes the detector before the held-out set is written; **leak rate** as the headline metric instead of F1. This is slow to build and credible only because failures are published (see `docs/08`, `docs/09`, `docs/11`).
3. **Fail-closed semantics** as a product rule: when the system is unsure, the data stays private.
4. **Operations and trust.** Hardened deployment in the client's environment, a monthly proof report, a person who speaks the language and is reachable in the same time zone. Clients buy this, not the repo.
5. **Real labelled data.** With consent, anonymised client samples make the benchmark better for the next client. Nobody can copy that from outside.

## What is not a moat
The router, the redaction regexes, the FastAPI service, the hash chain as an idea. Assume they will be copied. Publishing the demo is still right: it is the credibility.

## Weaknesses to fix before claiming more
| Weakness | Status |
|---|---|
| Benchmarks are synthetic; v3 is partly seen after fixes | Need real, consented samples |
| Comparison against a generic tool (Presidio) | **Done, `docs/13`**: Presidio default has higher recall than our rules on v3 names/places (70% vs 57%) with many false alarms; ours is better on identifiers and precision. No superiority claim. Added Presidio as an optional layer: best rule-based recall/leak, at the cost of more false alarms (`docs/13` §4) |
| The deployed small model (`qwen2.5:0.5b`) is unmeasured; the 99% figure used an 8B model | Still **not measured** (sandbox cannot download models); command in `docs/13` §3 |
| Portuguese names/addresses | Measured on 30 sentences: rules leak 57% (17/30); Presidio-pt finds 88% of names. Depends on the local-model layer, unmeasured in Portuguese |
| Difficulty router: 88% on a small author-written set; misses open-ended hard questions | Collect real labelled prompts |
| Single maintainer, no independent security test, no certification | Third-party review is the next credibility step |
| The log is written by the gateway itself | Mitigated by anchor + key custody, not eliminated |

## Detection update (Tunisia-first rules, `docs/16`)
Unseen-name probe: 31% → 46% recall, leak 54% → 41%. The headline 98% on the Tunisian set is an artefact of the author writing both names and lexicons; the probe is the number to trust. Real consented Tunisian samples remain the missing evidence.

## Next steps that build the moat (in order)
1. Deploy and measure the real server model; publish the numbers whatever they are.
2. ~~Compare with a generic tool~~ done (`docs/13`); repeat on client data.
3. Get 2–3 consented design-partner samples (mini-audits) in different countries.
4. Independent review of the gateway and deployment.
5. Only then widen the claims (new languages, sectors, compliance mapping with local counsel).
