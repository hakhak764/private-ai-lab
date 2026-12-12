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
| Rules-only detection of Arabic names/places | **Weak, say so** | v3: 57% overall, leak 13% (`docs/13`); identifiers (phone/ID/IBAN/card) 100% on v3 |
| Detection with optional Presidio layer | **Say only**: v3 78% recall / 5% leak, v2 75% / 4%, PT 83% / 3% (synthetic, small); false alarms rise (v3 15/40); memory +130 MB measured off-server only | `docs/13` §4 |
| Better than generic tools (Presidio) | **Not allowed** | `docs/13`: Presidio default had higher recall on v3 names/places (70% vs 57%) but 23/40 false alarms; our advantage is identifiers, precision, routing and audit — not shown on recall |
| Generic tools miss Portuguese names | **Not allowed** | `docs/13`: Presidio-pt found 23/26 names on the PT set |
| Portuguese detection | **Say only**: CPF/CNPJ and Brazilian phones are detected by rules; names/addresses rules leak 57% (17/30); relies on local-model layer that is unmeasured in Portuguese | `bench/pt_br_pii_v1.txt` (30 sentences: wide error bars) |
| Difficulty router accuracy | **Say only** "88% on a 48-prompt author-written set" | `bench/run_router_bench.py` |
| Customers, references, certifications, prices, legal wording | **Nothing exists in this repo** | Filled only by the owner / counsel |
