# Salaries and the other amounts of a payslip

For a payroll office the salary is what must not leak, and an amount has no shape of its own: 1 450,750 can be a wage or a pallet of tiles.
`gateway/rules/salaries.py` (MIT) decides from what stands around it, in French, Arabic (standard and dialects), English, and the main words of Spanish,
German, Italian, Turkish and Portuguese.

**Off by default, on purpose.** An AI can't check, compare or add up amounts it doesn't see, and that is often the very question. Turn it on when the
text only has to be reworded, translated or explained.

| where | how |
|---|---|
| browser extension | Settings, "Salary amount" |
| gateway, MCP server, coding plugins | `HIDE_SALARIES=1` (`true`, `yes` and `on` work too) |

`Salaire net de Mme [PER_1] : 1 450,750 DT` becomes `Salaire net de Mme [PER_1] : [AMOUNT_1] DT`. The currency stays, and the extension puts the real amounts back
in the answer. In the gateway a text with such an amount counts as private: the model on your own server answers it, and nothing is sent out. The coding
plugins keep the real amounts in the session's file with the other values ([docs/CODING_AGENTS.md](CODING_AGENTS.md)).

## How it decides

- A line or sentence that speaks of pay ("salaire", "touche", "راتب", "net pay") is *hot*, and so are the rows near it: the rest of a payslip, the names under
  "Salaires de novembre :". In a hot row every number that can be an amount is hidden; in a hot sentence, what is written as an amount or
  stands beside a word of pay.
- In a table the titles decide: "Nom; Matricule; Net" hides the third column and leaves the second to the other rules.
- An invoice, a quote or a new heading ("Stock :") ends it. A sentence that only tells the minimum wage, a tax scale or the average of a country stays
  readable, because that is nobody's secret: it has to consist of plain words only, with one figure for each time it names the law. With any other word
  ("plus que le SMIC : 1 910 €"), a second figure, or on a payslip, all its figures are hidden.
- It runs last and takes only what nothing else hid, so turning it on uncovers nothing in the same text. In a later text of an MCP session,
  a random jumble of numbers can lose a value that would be recognised again without the option; in ordinary lists we found none.

## Before and after

Amounts of pay hidden completely, option on. The two frozen sets are older than the rules; their texts were never read while the rules were written, but
their totals were looked at several times and guided one or two choices.

| set | amounts | before | with the option |
|---|---|---|---|
| payroll texts, test part ([docs/28](28-office-numbers.md)) | 868 | 59 (by accident) | 809 |
| 22 Arab countries, test part ([docs/27](27-arab-coverage.md)) | 69 | 0 | 64 |

Of everything private in the payroll texts, names and numbers included, the gateway hides 89.8% with the option and 57.5% without it, the MCP server 89.9%
and 59.4%, the coding plugins 79.6% and 45.4% (they let more through on purpose, to leave code readable).

**The fairer number comes from texts that somebody else wrote after the rules.** Separate sessions (AI, like the author of the rules) each wrote new
payslips, exports, e-mails and chats before they read the code. What they found was fixed, and the next one started from new texts again:

| round | hidden completely | harmless texts with something hidden |
|---|---|---|
| 1 | 314 of 398 (79%) | 10 of 75 |
| 2, harder texts, before a rewrite | 253 of 364 (70%) | 5 of 113 |
| 3 | 370 of 445 (83%) | 11 of 122 |
| 4 | 456 of 507 (90%) | 2 of 123 |
| 5 | 611 of 669 (91%) | 3 of 131 |
| 6, in Excel files as well | 474 of 536 (88%); 434 in Excel files | 15 of 149 |
| 7, 68 tables and 88 texts | 657 of 707 (93%) | 5 of 126 |
| 8, 20 tables and 145 texts | 350 of 373 (94%) | 5 of 121 |
| 9, 62 tables and 82 texts | 501 of 542 (92%) | 2 of 120 |
| 10, mostly about safety, 50 texts | 146 of 154 (95%) | 0 of 40 |
| 11, pay beside the minimum wage and tax scales, 47 texts | 78 of 84 (93%) | 1 of 32 |
| 12, comma files, exports, mail and chat, 59 texts | 173 of 178 (97%) | 0 of 40 |
| 13, the same kinds, 62 texts | 192 of 201 (96%) | 1 of 40 |
| 14, the same kinds, 62 texts | 168 of 178 (94%) | 2 of 50 |
| 15, 60 documents an accounting office handles most | 256 of 261 (98%) | 2 of 40 |

Every round still found something, the last ones too: when the fifteenth varied the wording and the layout on purpose, much more came through than in its
60 documents. The fixes after it were tested by us, not by another round.

Tables, payslips, contracts and declarations are nearly complete (517 of 545 in the tables of round 7); chat and loose sentences are where it misses (107 of 155 in round 6).
All of it is invented text, so expect less on real files.

**False alarms.** On harmless payroll lines, 34 of 136 have something hidden with the option, 12 without. Of the 100 harmless lines of
the pasted tables ([docs/30](30-pasted-tables.md)) it is 35 with the option and 31 without. On 25,519 public sentences of news and web pages in
French, English, Arabic and Turkish it hides 24 amounts, about a third of them real salaries in job offers and mail.

## What still gets through

- Amounts written in words ("mille quatre cents dinars").
- A list of names and amounts with no word of pay anywhere ("Nom;Montant" or "Nom;Octobre;Novembre", then the rows): it could be customers.
- A table pasted with one cell on each line and only "Brut" and "Net" as titles; the reason of an amount behind it ("Karim;200;avance").
- Pay with no word that says so ("Lotfi 45/j", "il me reste 2 496 € après l'URSSAF"), or with a word of dialect or a turn of phrase we don't know: people
  have many ways to say what they earn, and each review found a few more.
- One-digit amounts, percentages of pay, and "0".
- An amount below 100 with no currency in a sentence.
- A round amount ("1 200,000") repeated in a later message that doesn't speak of pay. One with odd decimals ("1 450,750") is recognised again by the extension.
- A digit typed onto a placeholder.
- In the gateway, the MCP server and the coding plugins, an amount written with a code inside: `2&nbsp;480,00` keeps its first digit, `2\u00a0150,00` in a JSON
  file stays visible in the plugins. The extension reads both.
- An amount inside an encoded piece of text (base64, `%20`).
- What the amount gives away without a figure: a garnishment, sick leave, a family allowance.

A sheet of one megabyte (some 15,000 rows) holds the page up for about six seconds with the option on, one and a half without; an ordinary payroll takes no time you notice.

In rows of numbers without titles ("1450;Rim Zouari", "1042;1850;1497") a number before the first name stays, because it may be the number of the person.

And hidden though it is no salary: a list with commas right below a line about pay ("Vis,M8,3400"), days or targets in a table of employees by month, the premium
of an insurance, the total of a payroll tax return, fees with withholding tax, "to be paid: ..." in a line right below a payslip.
