# 23 — Tunisian identifiers: CIN, matricule fiscal, car plates

New rule detectors in `gateway/pii.py` (regex, no model):

| Type | What | Rule |
|------|------|------|
| `NATID` | CIN (8 digits) | existing: any 8 digits starting 0 or 1. New: any 8 digits right after a label (`CIN`, `بطاقة التعريف`, `carte d'identité`, with optional `n°` / `رقم`) |
| `TAXID` | matricule fiscal | existing 3-part form. New: 4-part form `1234567/B/A/M/000` (letters and `/` optional-spaced); short form `1234567A` **only after its label** (`MF`, `matricule fiscal`, `المعرف الجبائي`) |
| `PLATE` | car plate | `<1-4 digits> تونس|TUN <1-4 digits>` in either order (spaces optional, case-insensitive); `RS` plus 5-6 digits |

Sources: formats written from public descriptions of the Tunisian formats. The reference library named by the owner (`degache.js`) was **not read and its licence was not checked** — no code or data from it is used. All test values are invented. A lawyer / the owner should confirm formats against an official source before any client claim.

## Measured (rules only; `bench/tn_ids_v1.txt`, 23 sentences, written by the authors after the detectors — optimistic)

| | before | after |
|---|---|---|
| PII sentences with nothing detected | 7/17 (41%) | 1/17 (6%) |
| Values caught (overlap) | 10/17 (59%) | 16/17 (94%) |
| Clean sentences with an alarm | 2/6 | 2/6 (place names only) |

Still not caught: a short matricule without its label (`7654321B`). Caught only partly: a plate written `تونس 123 4567` (the word is flagged as a place; the digits are not), and an unlabelled CIN starting with 2-9 is flagged as a phone, not as an ID (still kept local).
No regression on the older sets: v1 0%, v2 4%, v3 5% (2/40), v4 0% (2/20), names_unlisted_v2 9% (1/14), pt_br 7% (1/10), probe 13%, secrets 0%; router 88%. Tests: `tests/test_tn_ids.py` (12 positives, 6 negatives). Evidence, not certification.
