# Claims register — what may be said, and the evidence

Rule: say only what has evidence here. Update this file whenever a number changes. Evidence paths are in this repo.

| Claim | Status | Evidence / condition |
|---|---|---|
| Requests with detected PII are answered by the local model; none goes external | **Allowed** | `tests/test_router.py`, demo invariant I1; holds for what the detector finds — not a promise of 100% detection |
| Every external attempt (even failed) is recorded as keyed fingerprint + size | **Allowed** | `gateway/audit.py`, invariant I2, `demo/run_demo.py` |
| The log is tamper-evident | **Allowed** | HMAC chain; verified by `gateway.verify_audit` |
| Tail deletion / rewrite is detected "even if the operator tries" | **Only with condition** | Only if the client stores the anchor **off the server** and the key is not given to the operator. Without that, the operator who holds the key and the file can rewrite history |
| Fail-closed when the name/place layer is down | **Allowed** | tests; frontier is disabled while the LLM layer is inactive (`REQUIRE_PII_LLM=1`) |
| Leak rate 0% / "99% detection" | **Not allowed generally** | 99% / 0 of 111 is rules + `qwen3:8b` on the author's synthetic v3 set (`docs/09`). Not measured with the server model `qwen2.5:0.5b` |
| Rules-only detection of Arabic names/places | **Weak, say so** | v3: 66% overall, leak 7% after v0.6 (was 57% / 13%, `docs/13`, `docs/16`); identifiers (phone/ID/IBAN/card): all caught on the author's v3 set, but a separate probe of 26 everyday phone formats missed 8 (e.g. `(055) 123 4567`, `415-555-2671`) — do not quote a percentage for identifiers |
| Tunisian name/place detection (rules v0.7) | **Say only**: "on names outside our lists, rules alone missed 9% of sensitive sentences on a frozen synthetic set (53 lines, author-written; 30% before this round)"; **never** quote the 98% v4 figure; bare names with no cue are still missed; lists and client term lists do better | `docs/16` |
| Name detection on public corpora | **Say only**: "on public news corpora (Arabic, French) rules alone still miss ~6 in 10 sentences with a person/place; the local-model layer and client lists are the protection"; never present our own sets as independent | `docs/17` |
| Learned tagger (v0.8, optional) | **Say only**: "an optional small learned layer cut missed person/place sentences from ~59% to ~11–15% on public news corpora (Arabic, French); on dialect chat the gain is unproven (trained partly on our own synthetic sentences)"; +24 MB RAM sandbox-measured, not on the server | `docs/18` |
| Tunisian IDs | **Allowed**: CIN (8 digits), +216 phones, TN IBAN/RIB and matricule fiscal are detected by format rules (all caught on the author-written test sets; formats outside those sets can be missed — never state 100%) | `docs/16`, `tests/test_tunisia_rules.py` |
| Detection with optional Presidio layer | **Say only**: v3 78% recall / 5% leak, v2 75% / 4%, PT 83% / 3% (synthetic, small); false alarms rise (v3 15/40); memory +130 MB measured off-server only | `docs/13` §4 |
| Better than generic tools (Presidio) | **Not allowed** | `docs/13`: Presidio default had higher recall on v3 names/places (70% vs 57%) but 23/40 false alarms; our advantage is identifiers, precision, routing and audit — not shown on recall |
| Generic tools miss Portuguese names | **Not allowed** | `docs/13`: Presidio-pt found 23/26 names on the PT set |
| Portuguese detection | **Say only**: CPF/CNPJ and Brazilian phones are detected by rules; names/addresses rules leak 57% (17/30); relies on local-model layer that is unmeasured in Portuguese | `bench/pt_br_pii_v1.txt` (30 sentences: wide error bars) |
| Difficulty router accuracy | **Say only** "88% on a 48-prompt author-written set" | `bench/run_router_bench.py` |
| Secrets / API keys / passwords never go to the external model | **Say only**: detected by format and label rules and routed local (24/24 on the author's synthetic set; probes show misses: PINs, passwords written in free prose; split keys and `-pPASS` shell flags are now caught, docs/20) | `docs/15` |
| Client confidential terms protected | **Allowed with condition**: only terms the client lists (`TERMS_DIR`); code/contracts with no listed term and no secret are NOT detected | `docs/15` |
| Model answers are checked | **Say only**: scanned for formats/terms; flagged, and redacted only for the external model's answers | `docs/15`, `tests/test_secrets_injection.py` |
| Prompt-injection protection | **Not allowed as "protection"**; allowed: "literal injection phrases are flagged and kept off the external model" (13/16 attacks, 1/16 benign flagged on a 32-line set) | `bench/run_injection_bench.py` |
| Resistance to disguised values (base64, spelled digits, spaced letters…) | **Say only**: 57 of 59 author-written disguised attacks are kept local (2 known misses: unlisted Arabic name, health text with no identifier); author-written, not independent | `bench/redteam.py`, `docs/20` |
| Runs on the client's own inference engine (Magnitude / any OpenAI-compatible local server) | **Say only**: "supported by configuration; the private route refuses non-private hosts". **No** speed, accuracy or memory claim until measured on a client server | `docs/22`, `tests/test_local_backend.py` |
| Tunisian CIN, matricule fiscal and car plates | **Say only**: "detected by format rules (labelled or fully formatted); 16/17 on a 23-sentence author-written set, optimistic"; unlabelled short forms are missed | `docs/23`, `bench/tn_ids_v1.txt`, `tests/test_tn_ids.py` |
| Customers, references, certifications, prices, legal wording | **Nothing exists in this repo** | Filled only by the owner / counsel |
