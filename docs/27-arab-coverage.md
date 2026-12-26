# What we hide today, country by country

One row per Arab country, one column per kind of sensitive data that a country gives its own shape. The seven other kinds (e-mail, card, password, medical
file, employee number, salary, illness) stand in the tables by language and by shape. The numbers are **values hidden completely / values in the test**. If
one digit of a phone number stays readable, it counts as a miss. 🟢 at least 90%, 🟡 at least 40%, 🔴 less.

This is the starting point, measured on `main` at `b3349d9` without the optional learned tagger, before any rule was added. It is a list of holes, on purpose:
each later change is measured against it.

## After each change

Values hidden completely in the frozen test part, with the false alarms on harmless lines. The tables further down stay as they were at the start.

| change | Arab countries, detector | with table reading | payroll texts, detector | with table reading | false alarms (detector) |
|---|---|---|---|---|---|
| start (`b3349d9`) | 33.1% | 46.4% | 31.7% | 43.1% | 94/488 and 25/136 |
| company, tax, social security, employee and account numbers ([docs/28](28-office-numbers.md)) | 37.8% | 52.6% | 39.6% | 53.1% | 94/488 and 25/136 |
| phones of the 22 countries, birth dates in words, dates no longer taken for phones | 40.8% | 55.4% | 40.1% | 53.9% | 79/488 and 12/136 |
| names in Latin letters: capitals, "Nom : …", given name and family name (`gateway/latin_names.py`) | 49.6% | 62.2% | 49.8% | 58.6% | 79/488 and 12/136 |
| names in Arabic letters for the 22 countries: given names, "بن", family names, cells and labels (`gateway/arabic_names.py`) | 61.3% | 70.3% | 50.6% | 59.4% | 84/488 and 12/136 |
| the gateway itself reads pasted tables, with more titles ([docs/30](30-pasted-tables.md)) | 70.3% | 71.0% | 57.5% | 59.4% | 84/488 and 12/136 |
| salaries, only with the option `HIDE_SALARIES` ([docs/29](29-salaries.md)); nothing changes without it | 71.7% | 72.4% | 89.8% | 89.9% | 84/488 and 34/136 |

"With table reading" is the MCP server, which reads whole files. In the last two rows the detector column holds the gateway as it runs, tables included.

## The detector alone (gateway)

**33.1% of the values are hidden (1,584 of 4,785), and 94 of 488 harmless lines raise a false alarm.** Beside the values, 3.0% of the harmless letters and
digits are hidden too: a rule that masks whole lines would raise the first number, and this one shows it. The planned browser extension gets its rules from
this detector, but was not run here.

**Four kinds are not detected at all: medical file number, employee number, salary and illness (0 of 222), with or without table reading.**

| country | names | places, addresses | phones | national ID | residence | passport | birth date | driving licence | plates | tax | company | social security | IBAN | bank account |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Algeria | 🔴 22/71 | 🟡 11/23 | 🟢 10/11 | 🔴 0/11 | 🔴 0/9 | 🟡 2/5 | 🔴 3/9 | 🔴 0/6 | 🔴 0/6 | 🟡 4/7 | 🔴 0/4 | 🔴 0/7 |  | 🔴 3/8 |
| Bahrain | 🟡 39/89 | 🔴 5/21 | 🟢 12/13 | 🔴 3/9 | 🟢 5/5 | 🟡 4/9 | 🔴 3/12 | 🔴 0/8 | 🔴 0/8 | 🟡 8/9 | 🔴 2/7 | 🔴 1/6 | 🟢 7/7 | 🔴 3/12 |
| Comoros | 🔴 18/95 | 🔴 6/22 | 🔴 1/12 | 🔴 0/9 | 🔴 2/8 | 🔴 2/6 | 🔴 1/6 | 🔴 0/5 | 🔴 0/8 | 🔴 3/9 | 🔴 0/6 | 🔴 1/7 |  | 🔴 0/7 |
| Djibouti | 🔴 15/98 | 🔴 10/26 | 🟡 6/11 | 🔴 2/12 | 🔴 1/8 | 🔴 3/11 | 🟡 3/6 | 🔴 0/6 | 🔴 0/10 | 🟡 5/11 | 🔴 0/7 | 🔴 1/5 | 🟡 6/8 | 🔴 0/7 |
| Egypt | 🔴 16/65 | 🟡 8/16 | 🟢 11/12 | 🟢 6/6 | 🟡 3/4 | 🟡 5/11 | 🟡 4/10 | 🟡 4/6 | 🔴 0/8 | 🔴 1/12 | 🔴 0/3 | 🟡 5/11 | 🟢 7/7 | 🔴 1/7 |
| Iraq | 🔴 36/91 | 🔴 6/16 | 🟡 14/17 | 🔴 1/8 | 🟡 3/6 | 🟡 5/11 | 🔴 2/14 | 🔴 1/12 | 🔴 0/7 | 🔴 1/9 | 🔴 0/5 | 🔴 3/8 | 🟢 10/10 | 🔴 0/5 |
| Jordan | 🔴 21/84 | 🔴 2/23 | 🟡 9/14 | 🟡 8/9 | 🔴 1/5 | 🔴 1/11 | 🔴 1/10 | 🟡 6/9 | 🔴 0/8 | 🔴 2/6 | 🔴 0/5 | 🟡 5/6 | 🟢 8/8 | 🔴 2/12 |
| Kuwait | 🔴 36/96 | 🔴 2/19 | 🟡 13/17 | 🔴 1/4 | 🔴 1/6 | 🔴 1/10 | 🔴 0/6 | 🔴 0/7 | 🔴 0/4 | 🔴 0/11 | 🔴 0/8 | 🔴 0/9 | 🟢 5/5 | 🔴 0/9 |
| Lebanon | 🔴 31/101 | 🔴 5/27 | 🔴 2/8 | 🔴 3/9 | 🔴 0/7 | 🔴 1/7 | 🔴 2/9 | 🔴 1/6 | 🔴 0/10 | 🔴 1/10 | 🔴 0/4 | 🟡 5/8 | 🟢 4/4 | 🔴 1/8 |
| Libya | 🔴 32/107 | 🔴 2/21 | 🟡 13/17 | 🟡 5/11 | 🔴 1/9 | 🔴 3/12 | 🔴 2/10 | 🔴 0/3 | 🔴 2/8 | 🔴 2/9 | 🔴 1/3 | 🔴 1/10 | 🟢 7/7 | 🔴 0/5 |
| Mauritania | 🔴 10/73 | 🔴 7/22 | 🔴 5/14 | 🟡 3/6 | 🔴 3/8 | 🔴 3/10 | 🔴 1/8 | 🔴 1/8 | 🔴 0/4 | 🟢 7/7 | 🔴 0/6 | 🟡 4/6 | 🟢 10/11 | 🔴 0/8 |
| Morocco | 🔴 27/73 | 🟡 7/16 | 🟢 6/6 | 🔴 1/9 | 🔴 0/8 | 🔴 3/12 | 🔴 3/9 | 🟡 4/7 | 🔴 0/8 | 🔴 5/14 | 🔴 0/9 | 🔴 1/9 |  | 🔴 0/7 |
| Oman | 🟡 43/94 | 🔴 1/19 | 🟢 17/18 | 🔴 0/4 | 🔴 3/9 | 🔴 3/10 | 🔴 1/9 | 🟢 5/5 | 🔴 0/8 | 🔴 0/10 | 🔴 0/4 | 🟡 6/11 | 🟢 7/7 | 🔴 1/10 |
| Palestine | 🔴 9/74 | 🔴 0/23 | 🟡 11/17 | 🔴 1/7 | 🟡 6/8 | 🔴 1/14 | 🔴 1/9 | 🔴 0/5 | 🔴 0/5 | 🔴 0/7 | 🔴 1/5 | 🔴 2/6 | 🟡 8/9 | 🔴 1/8 |
| Qatar | 🟡 36/74 | 🔴 2/16 | 🟡 13/15 | 🔴 2/7 | 🟡 1/2 | 🟢 7/7 | 🔴 2/8 | 🔴 0/7 | 🔴 0/7 | 🔴 0/10 | 🔴 0/9 | 🟢 5/5 | 🟢 8/8 | 🟡 3/7 |
| Saudi Arabia | 🟡 40/80 | 🔴 7/20 | 🟡 13/15 | 🟢 6/6 | 🟢 7/7 | 🔴 4/11 | 🔴 3/10 | 🟢 8/8 | 🔴 0/7 | 🔴 2/8 | 🟡 3/5 | 🔴 3/9 | 🟢 7/7 | 🔴 1/9 |
| Somalia | 🔴 8/86 | 🔴 1/16 | 🟡 5/12 | 🔴 0/6 | 🔴 0/5 | 🔴 2/11 | 🔴 0/9 | 🔴 0/7 | 🔴 0/8 | 🔴 1/14 | 🔴 0/5 | 🟡 3/6 | 🟡 4/5 | 🔴 1/9 |
| Sudan | 🔴 16/83 | 🔴 2/24 | 🟡 6/10 | 🔴 1/5 | 🔴 1/4 | 🔴 2/13 | 🔴 2/8 | 🔴 2/6 | 🔴 0/8 | 🔴 3/10 | 🔴 1/4 | 🔴 3/9 | 🟢 6/6 | 🔴 1/7 |
| Syria | 🟡 33/75 | 🔴 2/21 | 🟡 10/17 | 🟡 4/7 | 🔴 0/9 | 🔴 1/8 | 🔴 2/12 | 🟢 7/7 | 🔴 0/6 | 🔴 3/9 | 🟡 2/5 | 🔴 3/9 |  | 🔴 2/8 |
| Tunisia | 🟡 61/75 | 🟡 16/21 | 🟡 8/11 | 🟢 6/6 | 🔴 3/8 | 🔴 1/9 | 🟡 2/4 | 🟡 3/4 | 🟡 8/9 | 🔴 1/6 | 🔴 0/6 | 🔴 0/6 | 🟢 6/6 | 🟡 4/5 |
| UAE | 🟡 48/89 | 🔴 6/22 | 🟢 16/17 | 🟢 5/5 | 🔴 0/4 | 🔴 2/8 | 🔴 1/10 | 🔴 2/7 | 🔴 0/7 | 🔴 3/10 | 🔴 0/3 | 🟡 6/8 | 🟢 8/8 | 🔴 0/8 |
| Yemen | 🔴 25/64 | 🔴 1/20 | 🔴 3/10 | 🟡 5/8 | 🔴 0/3 | 🟢 8/8 | 🔴 1/7 | 🔴 2/7 | 🔴 0/12 | 🔴 1/6 | 🔴 1/4 | 🔴 3/8 | 🟢 5/5 | 🔴 3/13 |
| **all** | 🔴 622/1837 | 🔴 109/454 | 🟡 204/294 | 🔴 63/164 | 🔴 41/142 | 🔴 64/214 | 🔴 40/195 | 🔴 46/146 | 🔴 10/166 | 🔴 53/204 | 🔴 11/117 | 🔴 61/169 | 🟢 123/128 | 🔴 27/179 |

By language (`ar` standard Arabic and dialects, `arz` Arabic typed in Latin letters, `mix` two languages in one line):

| language | names | places, addresses | phones | national ID | residence | passport | birth date | driving licence | plates | tax | company | social security | IBAN | bank account | e-mail | payment card | password, key | medical file | employee number | salary | illness |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ar | 🔴 385/1040 | 🔴 58/303 | 🟡 157/216 | 🔴 36/105 | 🔴 27/78 | 🔴 33/151 | 🔴 25/119 | 🔴 34/93 | 🔴 6/89 | 🔴 36/130 | 🔴 8/57 | 🟡 39/91 | 🟢 59/62 | 🔴 17/107 | 🟢 25/27 | 🟢 26/26 | 🔴 2/28 | 🔴 0/22 | 🔴 0/25 | 🔴 0/44 | 🔴 0/32 |
| arz | 🔴 2/6 | 🔴 3/9 | 🟢 2/2 | 🔴 0/1 | 🟢 1/1 | 🟡 5/6 | 🔴 0/5 | 🔴 0/3 | 🟢 1/1 | 🔴 0/1 |  | 🟡 1/2 | 🟢 1/1 | 🔴 0/1 | 🟢 2/2 | 🟢 2/2 | 🔴 0/1 | 🔴 0/2 | 🔴 0/2 | 🔴 0/1 |  |
| en | 🔴 117/497 | 🔴 8/66 | 🟡 30/46 | 🟡 18/29 | 🔴 6/34 | 🟡 19/38 | 🔴 10/56 | 🔴 6/34 | 🔴 0/49 | 🔴 5/42 | 🔴 3/34 | 🔴 16/52 | 🟢 43/43 | 🔴 5/46 | 🟢 18/20 | 🟡 14/16 | 🟡 5/10 | 🔴 0/20 | 🔴 0/11 | 🔴 0/8 | 🔴 0/12 |
| fr | 🟡 117/292 | 🟡 40/75 | 🟡 13/26 | 🔴 9/29 | 🔴 7/29 | 🔴 7/19 | 🔴 5/15 | 🔴 6/16 | 🔴 3/27 | 🔴 12/31 | 🔴 0/26 | 🔴 5/24 | 🟢 18/20 | 🔴 5/25 | 🟢 12/12 | 🟢 2/2 | 🔴 2/7 | 🔴 0/10 | 🔴 0/9 | 🔴 0/16 | 🔴 0/8 |
| mix | 🟡 1/2 | 🔴 0/1 | 🟡 2/4 |  |  |  |  |  |  |  |  |  | 🟢 2/2 |  |  |  | 🔴 0/1 |  |  |  |  |
| **all** | 🔴 622/1837 | 🔴 109/454 | 🟡 204/294 | 🔴 63/164 | 🔴 41/142 | 🔴 64/214 | 🔴 40/195 | 🔴 46/146 | 🔴 10/166 | 🔴 53/204 | 🔴 11/117 | 🔴 61/169 | 🟢 123/128 | 🔴 27/179 | 🟢 57/61 | 🟢 44/46 | 🔴 9/47 | 🔴 0/54 | 🔴 0/47 | 🔴 0/69 | 🔴 0/52 |

By shape of the text. Links are the weakest (44 of 184, 24%). Tables come next (28%) and hold 40% of all values: the name of the column says what a number is,
and the gateway doesn't read it.

| shape | names | places, addresses | phones | national ID | residence | passport | birth date | driving licence | plates | tax | company | social security | IBAN | bank account | e-mail | payment card | password, key | medical file | employee number | salary | illness |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| chat | 🟡 27/66 | 🔴 14/53 | 🟡 23/27 | 🟡 11/24 | 🔴 3/10 | 🟡 11/20 | 🔴 0/20 | 🔴 2/13 | 🔴 2/19 | 🔴 2/16 | 🔴 2/13 | 🔴 5/15 | 🟢 15/15 | 🔴 2/24 | 🟢 11/11 | 🟢 12/12 | 🔴 1/15 | 🔴 0/10 | 🔴 0/10 | 🔴 0/11 | 🔴 0/11 |
| form | 🟡 97/200 | 🔴 19/63 | 🟡 25/37 | 🟡 3/6 | 🔴 3/15 | 🟡 10/24 | 🟡 26/34 | 🟡 5/11 | 🔴 0/9 | 🟡 8/19 | 🔴 0/8 | 🔴 3/9 | 🟢 10/10 | 🔴 2/17 | 🟢 6/6 | 🟢 4/4 | 🔴 2/6 | 🔴 0/6 | 🔴 0/4 | 🔴 0/4 | 🔴 0/6 |
| link | 🔴 0/13 | 🔴 0/23 | 🔴 4/14 | 🔴 3/12 | 🟡 5/12 | 🔴 2/12 | 🔴 0/8 | 🔴 3/16 | 🔴 0/12 | 🔴 2/9 | 🔴 1/7 | 🟡 5/12 | 🟢 9/10 | 🟡 4/9 | 🟡 2/4 | 🟢 2/2 | 🟢 2/2 | 🔴 0/2 | 🔴 0/2 | 🔴 0/2 | 🔴 0/1 |
| note | 🔴 89/237 | 🟡 29/58 | 🟡 45/63 | 🟡 7/12 | 🟡 4/7 | 🟡 18/24 | 🔴 0/11 | 🔴 3/12 | 🔴 0/9 | 🔴 4/17 | 🔴 1/7 | 🟡 4/9 | 🟢 11/12 | 🔴 0/9 | 🟢 10/10 | 🟢 2/2 | 🔴 0/3 | 🔴 0/2 | 🔴 0/2 | 🔴 0/2 | 🔴 0/6 |
| sentence | 🔴 133/343 | 🔴 32/147 | 🟡 56/83 | 🟡 27/65 | 🔴 11/42 | 🔴 18/70 | 🔴 8/63 | 🔴 10/34 | 🔴 4/60 | 🔴 15/70 | 🔴 6/52 | 🟡 29/59 | 🟢 39/41 | 🔴 7/50 | 🟡 14/16 | 🟡 10/12 | 🔴 4/19 | 🔴 0/13 | 🔴 0/12 | 🔴 0/12 | 🔴 0/14 |
| table | 🔴 276/978 | 🔴 15/110 | 🟡 51/70 | 🔴 12/45 | 🔴 15/56 | 🔴 5/64 | 🔴 6/59 | 🔴 23/60 | 🔴 4/57 | 🔴 22/73 | 🔴 1/30 | 🔴 15/65 | 🟢 39/40 | 🔴 12/70 | 🟢 14/14 | 🟢 14/14 | 🔴 0/2 | 🔴 0/21 | 🔴 0/17 | 🔴 0/38 | 🔴 0/14 |
| **all** | 🔴 622/1837 | 🔴 109/454 | 🟡 204/294 | 🔴 63/164 | 🔴 41/142 | 🔴 64/214 | 🔴 40/195 | 🔴 46/146 | 🔴 10/166 | 🔴 53/204 | 🔴 11/117 | 🔴 61/169 | 🟢 123/128 | 🔴 27/179 | 🟢 57/61 | 🟢 44/46 | 🔴 9/47 | 🔴 0/54 | 🔴 0/47 | 🔴 0/69 | 🔴 0/52 |

## With table reading (MCP server)

The MCP server reads column headers and form labels before it calls the detector: **46.4% (2,220 of 4,785), same false alarms, 2.4% of the harmless text
hidden beside the values.** Tables go from 28% to 59%. Links stay at 24%.

| shape | names | places, addresses | phones | national ID | residence | passport | birth date | driving licence | plates | tax | company | social security | IBAN | bank account | e-mail | payment card | password, key | medical file | employee number | salary | illness |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| chat | 🟡 27/66 | 🔴 14/53 | 🟡 23/27 | 🟡 11/24 | 🔴 3/10 | 🟡 11/20 | 🔴 0/20 | 🔴 2/13 | 🔴 2/19 | 🔴 2/16 | 🔴 2/13 | 🔴 5/15 | 🟢 15/15 | 🔴 2/24 | 🟢 11/11 | 🟢 12/12 | 🔴 1/15 | 🔴 0/10 | 🔴 0/10 | 🔴 0/11 | 🔴 0/11 |
| form | 🟡 97/200 | 🔴 19/63 | 🟡 25/37 | 🟡 5/6 | 🟡 9/15 | 🟢 24/24 | 🟡 26/34 | 🟡 8/11 | 🔴 0/9 | 🟡 9/19 | 🔴 0/8 | 🟡 7/9 | 🟢 10/10 | 🟡 14/17 | 🟢 6/6 | 🟢 4/4 | 🟡 4/6 | 🔴 0/6 | 🔴 0/4 | 🔴 0/4 | 🔴 0/6 |
| link | 🔴 0/13 | 🔴 0/23 | 🔴 4/14 | 🔴 3/12 | 🟡 5/12 | 🔴 2/12 | 🔴 0/8 | 🔴 3/16 | 🔴 0/12 | 🔴 2/9 | 🔴 1/7 | 🟡 5/12 | 🟢 9/10 | 🟡 4/9 | 🟡 2/4 | 🟢 2/2 | 🟢 2/2 | 🔴 0/2 | 🔴 0/2 | 🔴 0/2 | 🔴 0/1 |
| note | 🔴 88/237 | 🟡 29/58 | 🟡 45/63 | 🟡 7/12 | 🟡 4/7 | 🟡 18/24 | 🔴 0/11 | 🔴 3/12 | 🔴 0/9 | 🔴 4/17 | 🔴 1/7 | 🟡 4/9 | 🟢 11/12 | 🔴 0/9 | 🟢 10/10 | 🟢 2/2 | 🔴 0/3 | 🔴 0/2 | 🔴 0/2 | 🔴 0/2 | 🔴 0/6 |
| sentence | 🔴 132/343 | 🔴 32/147 | 🟡 56/83 | 🟡 27/65 | 🔴 11/42 | 🔴 18/70 | 🔴 8/63 | 🔴 10/34 | 🔴 4/60 | 🔴 15/70 | 🔴 6/52 | 🟡 29/59 | 🟢 39/41 | 🔴 7/50 | 🟡 14/16 | 🟡 10/12 | 🔴 4/19 | 🔴 0/13 | 🔴 0/12 | 🔴 0/12 | 🔴 0/14 |
| table | 🟡 581/978 | 🟡 49/110 | 🟢 70/70 | 🟢 43/45 | 🟡 28/56 | 🟢 64/64 | 🟡 47/59 | 🟡 37/60 | 🔴 4/57 | 🔴 27/73 | 🔴 4/30 | 🟡 36/65 | 🟢 40/40 | 🟡 58/70 | 🟢 14/14 | 🟢 14/14 | 🟢 2/2 | 🔴 0/21 | 🔴 0/17 | 🔴 0/38 | 🔴 0/14 |
| **all** | 🟡 925/1837 | 🔴 143/454 | 🟡 223/294 | 🟡 96/164 | 🟡 60/142 | 🟡 137/214 | 🟡 81/195 | 🟡 63/146 | 🔴 10/166 | 🔴 59/204 | 🔴 14/117 | 🟡 86/169 | 🟢 124/128 | 🟡 85/179 | 🟢 57/61 | 🟢 44/46 | 🔴 13/47 | 🔴 0/54 | 🔴 0/47 | 🔴 0/69 | 🔴 0/52 |

## How it is measured

- `bench/arab_coverage/`: 3,949 invented lines, 760 of them harmless, from 1,058 sentence patterns. A third (`dev.jsonl`) is for tuning rules. The rest
  (`test.jsonl`) shares no pattern with it, and is only counted, never read, while rules are written. Both are frozen in
  [`bench/FROZEN_arab_coverage_v1.sha256`](../bench/FROZEN_arab_coverage_v1.sha256). In 20 lines (id ending in `m`) a check digit is wrong on purpose, as when someone mistypes it.
- The lines were written by a separate Claude session that saw the format sheet ([`docs/26-arab-formats.md`](26-arab-formats.md)) and not one detection rule.
- `python bench/run_coverage.py bench/arab_coverage/test.jsonl --markdown` prints these tables; `--layer mcp` prints the second one.

## An outside check

The evaluation set of Bayanat Labs ([arabic-pii-pack](https://github.com/Bayanat-Labs/arabic-pii-pack), CC BY 4.0) was written by other people. On its 1,000
test lines (commit `78fb027`) the same detector hides **1,222 of 1,345 values (90.9%)**. We left out the 38 URLs tagged there, since a URL alone is no
personal value here; counted as missed, they bring it to 88.4%. False alarms: 41 of its 200 harmless lines. It is much easier than ours: e-mails, IBANs,
phones, names and the IDs of five countries, in short sentences, with no table, address, tax, salary or social security number. It also has 50 Saudi and UAE
plates, and we hide none of them. Your own text may do better or worse than either set, so measure on your own documents.

## Limits of these numbers

- **All of it is synthetic.** Real documents are messier. No real person's data was used.
- The model family that wrote the test also wrote the rules. A separate session helps, but it isn't an outside author.
- Some formats are not confirmed by an official source (marks B and C in the format sheet), so some numbers in the test may not look like the real ones.
- No native speaker has checked the dialect lines. Somali, Comorian and Hassaniya are not covered at all.
- The two parts share no sentence pattern, but some values come back: 19 of the 52 illnesses in the test also stand in the tuning part, and 50 of the
  454 places, 43 of the 1,837 names, 4 of the 47 passwords and 3 of the 195 birth dates.
- A cell with 2 to 15 values moves a lot by chance. Read the bottom row first.
