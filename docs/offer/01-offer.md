# Private AI with proof

**For companies that want AI on real work but cannot send client, patient, contract or financial data to an outside API.**

## The problem
- Staff already paste sensitive text into public AI tools. Nobody can show what left the company.
- Generic redaction tools are built mainly for English; in our own synthetic tests they flagged many harmless sentences and had no Arabic model out of the box (see `docs/13`). Names in Gulf, Egyptian, Levantine and Maghrebi Arabic, Arabizi and mixed-language messages are where a measured, per-language approach matters.
- "We take privacy seriously" is not evidence. Auditors, regulators and boards ask for evidence.

## What you get
1. **A gateway in your own environment** (your cloud region, your VM or on-premises). One API for staff and applications.
2. **A private model for everything sensitive.** If personal data, secrets (keys, passwords) or terms the client has listed are detected — or the detector cannot be sure — the request is answered on your infrastructure and nothing leaves.
3. **Frontier models only for hard, non-sensitive work**, after redaction, and only when you enable it. Off by default.
4. **Fail-closed by design.** If the context layer that finds names and places is down, nothing is sent out.
5. **A proof report you can re-check yourself**, produced from a tamper-evident log: what stayed private, what left (a keyed fingerprint and size of every external payload), and machine-checked invariants such as "no request containing personal data was sent externally". **If** the client keeps the anchor (a short hash) outside the server and the audit key stays out of the operator's hands, rewriting or deleting history becomes detectable; without that, it is not guaranteed.
6. **Detection measured on *your* language and *your* formats** — with the miss rate reported, not hidden. Today's published numbers and their limits: [05-claims-register.md](05-claims-register.md).

## What it is not
- Not a compliance certificate and not legal advice; it is technical evidence your counsel and auditors can use.
- Not a promise of 100% detection. Detection is measured on a sample and the leak rate is reported; residual risk is stated in every report.
- Not a replacement for access control, DLP or staff training.

## Engagement
| Step | What | Price |
|---|---|---|
| Mini-audit | You send ~20 anonymised sample prompts; we return a one-page report of what would have left | [free / TBD] |
| Pilot (2 weeks) | See [02-pilot-scope.md](02-pilot-scope.md) | [TBD] |
| Production | Hardened deployment in your environment, handover, runbook | [TBD] |
| Monitoring | Monthly proof report, detector re-measurement, updates | [TBD / month] |

## Why trust the claims
Run the demo yourself: `python demo/run_demo.py`. It uses the real gateway code, captures every payload that would leave the machine, searches it for the sensitive values, and then tries to tamper with the log. Its limits are printed at the end.
