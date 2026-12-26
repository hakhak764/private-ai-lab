# Claims register — what may be said, and the evidence

Rule: say only what has evidence here. Update this file whenever a number changes. Evidence paths are in this repo. If a figure here differs
from [BENCHMARK.md](../../BENCHMARK.md), BENCHMARK.md is right and this file is late.

## Before a talk with an accounting or payroll office

| Claim | Status | Evidence / condition |
|---|---|---|
| Respect of GDPR (RGPD) | **Say only**: "it helps an office respect GDPR; it is not enough by itself, and a lawyer has to confirm before you rely on it with a client". **Never** "compliant", "GDPR-ready" or "certified" | Our technical reading of 24 Dec 2026, not legal advice. The papers an office needs: [02-pilot-scope.md](02-pilot-scope.md#before-any-real-personal-data) |
| Masked text is anonymous | **Not allowed.** Say "pseudonymised" (FR "pseudonymisé"): it is still personal data | GDPR article 4(5); jobs, salaries, dates and company names stay readable |
| Real client data in a demo, mini-audit or pre-audit | **Not accepted for now.** Invented data only, even if the client agrees or has changed the names | `docs/21` |
| "Nothing leaves your computer" | **Only** for what the office runs on its own machine, such as the playground. **Not allowed** for the free pre-audit: the sample comes by e-mail and is run in a cloud environment | `docs/21` |
| Browser extension | **Say only**: "it hides names, phones, IDs and bank details before your message goes to ChatGPT, Claude and 13 other AI sites. We tried it in a real browser on stand-in pages, not yet on the live sites, and it is not in a store. It misses some names, and illness, pictures and (unless you turn that option on) salaries go out as they are, so you read each message before you send it." Show it with the setting "Hide, then wait for me to check" | `docs/BROWSER_EXTENSION.md`, pull requests 51 and 53 (25 Dec 2026) |
| Ready for real payroll data | **Not allowed.** Say only: "on 2,337 invented values from payroll texts, half are hidden completely (50.6%), 59.4% when the tool reads column titles; names 556 of 608" and, in the same breath, "illness and company names stay visible, and so do salaries unless you turn that option on; with it, 168 of 178 and 256 of 261 amounts were hidden in the last two sets of new invented texts, and unusual wording still gets through" | `docs/27`, `docs/28`, `docs/29`, `bench/payroll/`: written by the same model family as the rules, so expect less on real files |
| Every kind of data in 22 Arab countries | **Say only**: "on an invented set, 61% of the values are hidden completely, 70% when the tool reads column titles"; the holes are listed country by country | `docs/27`, same caution |

## Everything else

| Claim | Status | Evidence / condition |
|---|---|---|
| Requests with detected PII are answered by the local model; none goes external | **Allowed** | `tests/test_router.py`, demo invariant I1; holds for what the detector finds — a missed value can leave, as in our own pre-audit example (request 24) |
| Every external attempt (even failed) is recorded as keyed fingerprint + size | **Allowed** | `gateway/audit.py`, invariant I2, `demo/run_demo.py` |
| The log is tamper-evident | **Allowed** | HMAC chain; verified by `gateway.verify_audit` |
| Tail deletion / rewrite is detected "even if the operator tries" | **Only with condition** | Only if the client stores the anchor **off the server** and the key is not given to the operator. Without that, the operator who holds the key and the file can rewrite history |
| Fail-closed when the name/place layer is down | **Allowed** | tests; frontier is disabled while the LLM layer is inactive (`REQUIRE_PII_LLM=1`) |
| Leak rate 0% / "99% detection" | **Not allowed generally** | 99% / 0 of 111 is rules + `qwen3:8b` on the author's synthetic v3 set (`docs/09`). Not measured with the server model `qwen2.5:0.5b` |
| Rules-only detection of Arabic names/places | **Weak, say so** | On our own v3 set 3 of 111 sentences are missed, names 85 of 121, places 45 of 63; on public Arabic news half the sentences are missed (`BENCHMARK.md`). Phones, IDs, IBANs and cards: all caught on that set, which we wrote; formats outside it are missed (`docs/27` counts them by country), so do not quote a percentage for identifiers |
| Tunisian name/place detection (rules v0.9) | **Say only**: "on names outside our lists, rules alone missed 2% of sensitive sentences on a synthetic set of 53 that we wrote, and that existed while the rules were improved"; **never** quote the 98% v4 figure; bare names with no cue are still missed; lists and client term lists do better | `docs/16`, `docs/22` |
| Bare names / Arabic names with no cue (rules v0.9) | **Say only**: "on a new frozen synthetic set of names outside our lists (40 sensitive + 20 clean lines, author-written), rules alone missed 5% of sensitive sentences, 75% before this round, with no rise in false alarms (1/20)"; same author wrote set and rules, so optimistic; always with the public figures of the next row | `docs/22` |
| Name detection on public corpora | **Say only**: "on public news text, rules alone find nothing in 52% of the Arabic and 32% of the French sentences with a person or place; the local-model layer and client lists are there to lower that"; never present our own sets as independent | `BENCHMARK.md` (22 Dec 2026, rules v0.9) |
| Learned tagger (optional) | **Say only**: "an optional small learned layer cuts missed person/place sentences from 52% to 13% in Arabic and from 32% to 9% in French, on public news; on dialect chat the gain is unproven (trained partly on our own synthetic sentences)"; +24 MB RAM sandbox-measured, not on the server | `BENCHMARK.md`, `docs/18` |
| Tunisian IDs | **Allowed**: CIN (8 digits), +216 phones, TN IBAN/RIB and matricule fiscal are detected by format rules (all caught on the author-written test sets; formats outside those sets can be missed — never state 100%) | `docs/16`, `tests/test_tunisia_rules.py` |
| Detection with optional Presidio layer | **Say only**, and say it is old: v3 78% recall / 5% leak, v2 75% / 4%, PT 83% / 3% (synthetic, small, measured with earlier rules and not since); false alarms rise (v3 15/40); memory +130 MB measured off-server only | `docs/13` §4 |
| Better than generic tools (Presidio) | **Not allowed** | `BENCHMARK.md`: on public news the default Presidio misses fewer sentences than our rules alone (Arabic 12% vs 52%, French 6% vs 32%), with far more false alarms (80% vs 9%, 24% vs 6%). With the tagger: close on leaks, fewer false alarms. Say it with both numbers or not at all |
| Generic tools miss Portuguese names | **Not allowed** | `docs/13`: Presidio-pt found 23/26 names on the PT set |
| Portuguese detection | **Say only**: CPF/CNPJ and Brazilian phones are detected by rules; rules v0.9 miss 1 of 30 sentences on a set we wrote and had seen (17 of 30 before), so it is optimistic; no outside measure, and the local-model layer is unmeasured in Portuguese | `docs/22`, `bench/pt_br_pii_v1.txt` (30 sentences: wide error bars) |
| Difficulty router accuracy | **Say only** "88% on a 48-prompt author-written set" | `bench/run_router_bench.py` |
| Secrets / API keys / passwords never go to the external model | **Say only**: detected by format and label rules and routed local (24/24 on the author's synthetic set; probes show misses: PINs, passwords written in free prose; split keys and `-pPASS` shell flags are now caught, docs/20) | `docs/15` |
| Client confidential terms protected | **Allowed with condition**: only terms the client lists (`TERMS_DIR`); code/contracts with no listed term and no secret are NOT detected | `docs/15` |
| Model answers are checked | **Say only**: scanned for formats/terms; flagged, and redacted only for the external model's answers | `docs/15`, `tests/test_secrets_injection.py` |
| Prompt-injection protection | **Not allowed as "protection"**; allowed: "literal injection phrases are flagged and kept off the external model" (13/16 attacks, 1/16 benign flagged on a 32-line set) | `bench/run_injection_bench.py` |
| Resistance to disguised values (base64, spelled digits, spaced letters…) | **Say only**: 58 of 59 author-written disguised attacks are kept local (1 known miss: health text with no identifier); author-written, not independent | `BENCHMARK.md`, `bench/redteam.py`, `docs/20` |
| Runs on the client's own inference engine (Magnitude / any OpenAI-compatible local server) | **Say only**: "supported by configuration; the private route refuses non-private hosts". **No** speed, accuracy or memory claim until measured on a client server | `docs/22`, `tests/test_local_backend.py` |
| Tunisian CIN, matricule fiscal and car plates | **Say only**: "detected by format rules (labelled or fully formatted); 17/17 on a 23-sentence set we wrote after the rules, so optimistic"; place names are flagged in 2 of its 6 harmless sentences; unlabelled short forms are missed | `docs/23`, `bench/tn_ids_v1.txt`, `tests/test_tn_ids.py` |
| Prices | **As written** in `01-offer.md` and `06-pre-audit-gratuit-fr.md`, set by the owner on 22 Dec 2026 | Changed only by the owner |
| Customers, references, certifications, legal wording | **Nothing exists in this repo** | Filled only by the owner / counsel |
