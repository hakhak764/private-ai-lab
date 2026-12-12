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
| No comparison against a generic tool on the same set yet (promised in the roadmap) | **Not done** — do not claim superiority until measured |
| The deployed small model (`qwen2.5:0.5b`) is unmeasured; the 99% figure used an 8B model | Measure on the server first |
| Portuguese and other non-Arabic names depend entirely on the local-model layer | Measure per language before selling it |
| Difficulty router: 88% on a small author-written set; misses open-ended hard questions | Collect real labelled prompts |
| Single maintainer, no independent security test, no certification | Third-party review is the next credibility step |
| The log is written by the gateway itself | Mitigated by anchor + key custody, not eliminated |

## Next steps that build the moat (in order)
1. Deploy and measure the real server model; publish the numbers whatever they are.
2. Run the same benchmark through one generic tool and publish the comparison with method.
3. Get 2–3 consented design-partner samples (mini-audits) in different countries.
4. Independent review of the gateway and deployment.
5. Only then widen the claims (new languages, sectors, compliance mapping with local counsel).
