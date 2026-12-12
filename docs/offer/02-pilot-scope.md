# Pilot — 2 weeks

**Goal:** show on the client's own kind of data that sensitive text stays private, and give the client a proof report they can verify without trusting us.

## What we need from the client (before day 1)
- An NDA, and a named technical contact.
- **100–300 sample prompts or document excerpts**, preferably real but anonymised or synthetic-from-real, in the languages actually used. They are used only for measurement and are deleted at the end unless agreed otherwise.
- A place to deploy: a VM ([sizing to confirm: the lab server has 1 GB and runs only a 0.5B model; RAM needed for the model the client wants is not measured here]) in the client's cloud account or on-premises, with outbound access only to the external model API if that route is wanted.
- A list of what counts as sensitive for them (ID formats, account numbers, internal project names).

## What we deliver
| Week | Deliverable |
|---|---|
| 1 | Gateway deployed, hardened (non-root service, sandboxing, TLS, per-client keys), private model running. Detector measured on the sample: recall per entity type and **leak rate** (share of sensitive samples where nothing was detected). |
| 2 | Tuning for client-specific formats; routing rules agreed; staff/app integration through the HTTP API for one use case; **first proof report** from real pilot traffic, verified together with the client; written findings and residual risks. |

## Acceptance criteria (agreed in writing at the start)
1. Proof-report invariants I1–I4 hold over the whole pilot (no PII-bearing request sent externally; every external call accounted for; log chain intact against an off-box anchor; metadata-only log).
2. Leak rate on the client sample ≤ **[threshold, agreed after the baseline — we do not promise 0%]**.
3. The client can re-verify the log with the delivered command and their own copy of the anchor.
4. Written list of what was missed, with examples, and what each miss would have cost.

## Out of scope
Compliance certification or legal opinion; fine-tuning models; integrations beyond the HTTP API; 24/7 SLA; guarantees about third-party model providers; data classification of documents at rest.

## Known limits we state up front
- Detection quality outside Arabic-script/French/English/Brazilian formats, or for names absent from lexicons, depends on the local-model layer and must be measured on the client sample.
- Rules alone catch only part of the names; the gateway therefore refuses to send anything outside unless the local-model layer is running.
- A fully compromised server can stop logging. Key custody and the off-box anchor limit what can be rewritten, not what can be prevented.

## Risks to the pilot
Samples arrive late or unrepresentative · client cannot provision a VM · private model too weak for the client's languages (then we measure and recommend a larger one) · expectations of "100% detection".
