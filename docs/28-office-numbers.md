# Company, tax, social security, employee and account numbers

The first users are small accounting and payroll offices in Tunisia with clients in France, Morocco and Algeria. Their texts are full of numbers that identify
a person or a company and have no check digit: a CNSS number, a Moroccan RC, an employee's matricule. `gateway/rules/labelled_numbers.py` (MIT) finds them by
the word beside them, in French, Arabic and English.

| type | examples of labels | shape |
|---|---|---|
| `TAXID` | matricule fiscal, MF, المعرف الجبائي, IF, NIF, n° TVA, الرقم الضريبي, TRN | Tunisian `1234567/A/B/M/000`, with slashes, dots, hyphens, spaces or nothing between the parts; French VAT number, also without a label when its key is right; else 6 to 20 digits |
| `COMPANYID` | SIREN, SIRET, RCS, RC, RNE, ICE, NIS, article d'imposition, السجل التجاري, trade licence | 4 to 15 digits; SIRET with spaces, ICE and the Algerian register number also without a label |
| `SOCIALID` | CNSS, CNRPS, CNAS, CASNOS, URSSAF, n° de sécurité sociale, رقم الضمان الاجتماعي, رقم الانخراط | 6 to 20 digits |
| `STAFFID` | matricule, employee number, badge, الرقم الوظيفي, المعرف الداخلي | 3 to 12 digits, with letters before or after (`E-3845`, `4512-A`) |
| `ACCOUNT`, `RIB` | RIB, CCP, compte, account number, رقم الحساب | 8 to 28 digits (10 after a bare "compte"); a RIB of 23 or 24 digits also without a label when it is divisible by 97; `name@instapay` |

**A label never uncovers what the older rules hide.** "Salarié n° 0661 234567" is a phone, not employee 0661: when an older rule (phone, card, IBAN, ID card)
finds more of the same number, its result stays (`_keep_older` in `gateway/pii.py`). An amount or a date beside the number stays readable.

Lists count too: `matricules 4512, 4513 et 4517` hides all three. Only the number is replaced: `N° CNSS : 12345678-90` becomes `N° CNSS : [SOCIALID_1]`. These words are also read as column titles.

## Before and after

Values hidden completely, on [`bench/payroll/`](../bench/payroll/): 771 invented lines (208 harmless), written by a separate Claude session that saw no rule
and frozen before this change. Test part only. A value counts whatever type it gets: a tax number hidden as an account is hidden.

| kind | values | detector: before | after | with table reading: before | after |
|---|---|---|---|---|---|
| tax | 77 | 30 | 76 | 37 | 76 |
| company | 78 | 29 | 68 | 32 | 71 |
| social security | 146 | 40 | 98 | 67 | 135 |
| employee | 63 | 0 | 15 | 11 | 60 |
| bank account | 55 | 26 | 52 | 26 | 52 |
| all kinds, names and salaries included | 2,337 | 741 | 925 | 1,007 | 1,241 |
| harmless lines with a false alarm | 136 | 25 | 25 | 26 | 25 |

On the test set of the 22 Arab countries ([docs/27](27-arab-coverage.md)): tax 53 to 114 of 204, company 11 to 49 of 117, social security 61 to 92 of 169,
bank account 27 to 88 of 179, employee number 0 to 19 of 47, and no new false alarm. On 25,519 real sentences of public corpora (news and the web, French,
Arabic, English and Turkish, 2.5 million characters) the new rules fire 0 times. On the outside set of Bayanat Labs nothing changes: 1,222 of 1,345.

## What still gets through

- **A number with no word beside it**, or with a word we don't know: "la pharmacie refuse ma carte, pourtant 8344230983 est bien à jour".
- **Pasted tables whose titles we don't know**, or that have none. The gateway and the coding plugins read tables since 26 December 2026, as the MCP
  server and the browser extension did before: see [docs/30](30-pasted-tables.md).
- **A comma table with unquoted decimal commas** ("4512,Sami,1450,500"): the columns no longer line up, so an amount can be hidden or an employee number shown.
- **Columns made of single spaces**, as in some payslips copied from a PDF. Two spaces or more between the columns are read.
- **Amounts.** Salaries, bonuses and deductions stay visible unless you turn on `HIDE_SALARIES` ([docs/29](29-salaries.md)).
- Labels we don't know, or a label more than 24 characters away from its number.
- A list after a label in the singular, unless it has "et", "and" or "و": "matricule 4512, 1850" is an employee and a salary.
- "salarié 4512" without "n°", and "Patente 350000" without "n°" or ":", because these are usually amounts.
- The other way round: an amount without a currency right after a label, like "Cotisations CNSS : 1 250 000", is taken for a number and hidden.
- A column of amounts named after the fund ("CNSS", "الضمان الاجتماعي") is hidden like a column of its numbers, with table reading.
- A number glued to the next one by a comma only, in a comma table pasted as plain text: "SIRET 393029875 59718,2026" can leave its last digits visible.
- Short employee numbers (one or two digits), and years: "matricule 2024" is read as a year.
- Company names. Put your clients' names in the term list ([docs/15](15-secrets-terms-output-injection.md)).

## Limits of these numbers

All texts are invented. The rules were tuned on the other part of the same set (`dev.jsonl`), whose patterns differ but whose author is the same, so expect
less on real files. The shapes of the Tunisian CNSS, Algerian CNAS and NIS numbers are not confirmed by an official source ([docs/26](26-arab-formats.md)):
the rules therefore look at the label, not at the exact length.

Sources of the shapes with a check: SIREN, SIRET and French VAT key, python-stdnum; the ICE, published examples listed in docs/26. The key of a French RIB
makes its 23 digits divisible by 97. We assume the same for the 24 Moroccan digits, without an official source: if that is wrong, such a number only needs its
label.

## For the browser extension

Its JavaScript detector is generated from these files: run `python extension-tools/py2js.py` and add names for `SOCIALID`, `COMPANYID`, `STAFFID` and
`ACCOUNT` in `extension/core/placeholder.js`. The new column titles are in `gateway/rules/tables.py`, whose hand-written port
`extension/detector/tables.js` needs the same changes (`_LEAST_DIGITS`, `LONGID`) before the script accepts it. A trial run of the detector compiled, and both
detectors agreed on every line of the benchmarks.

## Reviews

Eleven rounds by separate sessions that wrote none of the code, one after the other, each followed by fixes: two code reviews, one security review, and eight
rounds that looked for anything main hides and this change shows. The last two found only rare cases. What they found became tests: about 200 cases and 3,000
random pairs of label and value in `tests/test_labelled_numbers.py`. After the last fixes, the reviewers' generators ran again with new seeds: on 28,000
random texts with valid check digits, no value that main hides on purpose was shown.
