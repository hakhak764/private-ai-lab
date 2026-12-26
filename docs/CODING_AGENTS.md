# DataMuzzle for coding agents: Claude Code and OpenCode

Your coding agent reads `.env` files, customer CSVs, logs and command output, and sends all of it to a model provider.
The DataMuzzle plugin masks API keys, passwords and personal data on your machine first, then puts the real values back
in the files the agent writes, so your code still works.

It runs DataMuzzle's own rules layer: plain Python 3, no model download, no network, about 80 ms per check. It is built
for the data that English-first tools skip: Arabic and French text, and IDs, phones and IBANs from the Maghreb, Egypt,
the Levant and the Gulf.

## Install

**Claude Code** (2.1.275 or later; needs `python3`, 3.10 or later, on your PATH; nothing to `pip install`):

```bash
claude plugin install datamuzzle --marketplace hakhak764/DataMuzzle
```

Or inside Claude Code: `/plugin install datamuzzle --marketplace hakhak764/DataMuzzle`. Start a new session afterwards.

**OpenCode** (2.6 or later, same `python3` requirement):

```bash
opencode plugin add github:hakhak764/DataMuzzle
```

## Before and after

Claude reads `/app/.env`. Real output of the hook (`integrations/claude-code/hook.py`), all values invented:

| what is on disk | what the model receives |
|---|---|
| `STRIPE_SECRET_KEY=sk_live_51HxYzAbCdEfGhIjKlMnOp` | `STRIPE_SECRET_KEY=[DM_SECRET_1]` |
| `DATABASE_URL=postgres://app:Qz8vLm3pRw@db.internal:5432/prod` | `DATABASE_URL=postgres://app:[DM_SECRET_2]@db.internal:5432/prod` |
| `SUPPORT_PHONE=+216 98 452 117` | `SUPPORT_PHONE=[DM_PHONE_1]` |
| `PAYOUT_IBAN=TN59 1000 6035 1835 9847 8831` | `PAYOUT_IBAN=[DM_IBAN_1]` |
| `ADMIN_EMAIL=nadia.benjelloun@gmail.com` | `ADMIN_EMAIL=[DM_EMAIL_1]` |
| `PORT=8080` | `PORT=8080` |
| `CACHE_TTL=1734567890` | `CACHE_TTL=1734567890` |

Tables too: in `login;password` over `ada;sunflower`, or in what `psql`, `sqlite3` and `kubectl` print, no label stands beside the value, so the plugin reads the
title of the column:

| what the command prints | what the model receives |
|---|---|
| `login;password;role` | `login;password;role` |
| `ada;sunflower;admin` | `ada;[DM_SECRET_1];admin` |

When Claude then edits the file with `DB_PASSWORD=[DM_SECRET_2]`, the hook writes the real password to disk. The same
value keeps the same placeholder for the whole session, across files, commands and prompts.

A prompt you type is checked too. Claude Code lets a hook stop a prompt but not rewrite it, so DataMuzzle stops it and
shows a masked copy to send instead:

> عميلنا سامي الجريدي رقم هاتفه 22 145 789 وحسابه TN5910006035183598478831، اكتب له رسالة
>
> DataMuzzle stopped this prompt: it holds 3 value(s) that look sensitive (IBAN, PER, PHONE). Nothing was sent. To send
> it without them, copy this masked version: عميلنا [DM_PER_1] رقم هاتفه [DM_PHONE_1] وحسابه [DM_IBAN_1]، اكتب له رسالة

## What it does, agent by agent

| | Claude Code | OpenCode |
|---|---|---|
| Your prompts | stopped, masked copy offered | masked before every model request |
| File reads, command output, search, MCP results | masked (`PostToolUse`) | masked before every model request |
| Real values back in files the agent writes | Write, Edit, MultiEdit, NotebookEdit | write, edit, multiedit, patch |
| Real values back in shell commands | off (turn on: `DATAMUZZLE_RESTORE_SHELL=1`) | off (same setting) |
| If the check cannot run | the tool output is replaced by a "withheld" notice; a prompt is stopped | the request is not sent |

In OpenCode the plugin uses the `context` hook, which sees the whole request just before it goes to the provider, so
everything the model reads passes through DataMuzzle, including earlier turns. Your local session history keeps the
real values.

## How it compares

Several tools already guard Claude Code. Read from each project's code and README on 23 December 2026; we did not run
them, so this says what each one is built to catch, not how well it does.

| | DataMuzzle | [apii](https://github.com/Aajil-Labs/arabic-pii-py) | [Cloakroom](https://github.com/shanjeevrajendran/cloakroom) | [sensitive-canary](https://github.com/coo-quack/sensitive-canary) | [Claude Code Privacy Guard](https://github.com/datumbrain/claude-code-privacy-guard) |
|---|---|---|---|---|---|
| Arabic names | rules + name lists (no model) | NER model, 210 MB download | general PII model | no | no |
| Maghreb, Egypt, Levant IDs and phones | yes | no (GCC only) | phones through its model; no national-ID type | no | no |
| Gulf IDs, phones, IBANs | yes | yes, checksum-validated | IBAN by checksum, phones through its model | IBAN only | no |
| French IDs (NIR) and phones | yes | no | phones through its model | NIR | no |
| Secret formats | about 15 key formats + labelled passwords + entropy | no | about 40 rules + its model | 109 rules from gitleaks and TruffleHog | about 200 rules from gitleaks |
| Real values back in writes | yes | yes | yes, encrypted vault | no (blocks) | no (blocks or redacts) |
| OpenCode | yes | no | no (Codex, Gemini CLI, Cursor) | no | no |
| Model download | none | 210 MB for names | yes, PII-Tracer | none (optional server) | none |

Where DataMuzzle is the better pick: your data is Arabic or French, or comes from North Africa, Egypt, the Levant or the
Gulf, you use OpenCode, or you want nothing to download. Where another tool
is better: secrets-heavy work only (the gitleaks-based tools know far more key formats), encrypted vaults and more agents
(Cloakroom), or names in English text without a name list (Cloakroom's model).

## Honest numbers

From `python bench/run_agent_bench.py` (profile `dev`, the default):

- **Caught 52 of 52** sensitive values on `bench/agent_pii_v1.json`: 17/17 Maghreb, 8/8 Egypt and Levant, 10/10 Gulf,
  4/4 French, 6/6 English, 7/7 secrets. We wrote this set and its names are in our lists by now, so it only guards against
  a step back. On texts the rules were not tuned on, much more gets through: [docs/27-arab-coverage.md](27-arab-coverage.md).
- **Pasted tables:** 523 of 624 values hidden (83.8%) on invented tables written by a session that saw no rule, 150 before tables were read; 75.2% on the first,
  untouched run. 16 of 100 harmless look-alikes had something hidden: [docs/30-pasted-tables.md](30-pasted-tables.md).
- **0 of 8** clean lines flagged (code, git and `ls` output, Arabic and French log lines).
- **Secrets set** (`bench/run_secrets_bench.py`): 29 of 30 lines caught in the `dev` profile, 30 of 30 with every rule on.
- **Code that holds no secrets:** on a 400-file sample of TypeScript, ESLint, Prettier and Playwright sources, measured
  before any tuning on them, 9 files had a false alarm (compiler message keys read as keys, a `0 | 1 | 2` type read as
  an account number). We fixed both causes; 2 files still have one. Author emails and names in code are masked on
  purpose: they are real personal data. Reading tables adds a false alarm in 5 of 6,000 source and documentation files of a Linux machine.
- **Speed:** about 80 ms per hook call, plus about 4 ms per kilobyte of output.

Run it on code you know is clean: `python bench/run_agent_bench.py path/to/src`.

## Limits

- **Numbers need a label.** A bare run of digits (`98452117`) is masked only next to a word such as phone, CIN, IBAN,
  هاتف, جوال or رقم الهوية, or in a phone shape such as `+216 …` or `415-555-0132`. Code is full of timestamps and sizes.
- **Tables need titles we know.** A table without titles, a column simply called "code", and a one-column list of plain words under "password" stay visible.
  So does a single `password: sunflower`: in code, a plain word after "password:" is nearly always a type or a variable. `DATAMUZZLE_PROFILE=full` masks these last two.
- **Names come from lists.** Names that are not in DataMuzzle's lists get through (see the misses above). Places are
  not masked in the `dev` profile, because words like "route" or "Avenue" are everywhere in code; `DATAMUZZLE_PROFILE=full`
  masks them.
- **Claude Code shows the masked text to the model only.** The tool still ran on the real file, and Claude Code's local
  transcript and telemetry can hold the original output. Failed tool calls (`PostToolUseFailure`) are not masked.
- **Shell commands get placeholders, not values,** unless you set `DATAMUZZLE_RESTORE_SHELL=1`. That is deliberate: a
  restored secret in a command can be sent anywhere the command sends it.
- **Auto mode:** Claude Code's classifier may refuse a write whose input the hook changed.
- **The vault is a local file**, readable by your user only (0600), holding the real values of the session. Claude Code
  deletes it when the session ends; OpenCode sessions keep theirs in `~/.cache/datamuzzle` until you delete it.
- **Windows** needs a `python3` command on the PATH.
- **Tested with recorded events, not live sessions.** The hooks are tested with the JSON Claude Code sends; the OpenCode
  plugin is type-checked against `@opencode/plugin` 2.6.7 and tested with fakes and the real Python rules. Please report
  anything that behaves differently in a live session.

## Settings

| variable | default | effect |
|---|---|---|
| `DATAMUZZLE_PROFILE` | `dev` | `full` also masks places and every bare number shape (noisier on code) |
| `HIDE_SALARIES` | off | `1` also masks what people earn ([docs/29](29-salaries.md)) |
| `DATAMUZZLE_PROMPT` | `block` | `off`: Claude Code prompts are not checked |
| `DATAMUZZLE_RESTORE_SHELL` | off | `1`: placeholders in shell commands get their real value |
| `DATAMUZZLE_FAIL_OPEN` | off | OpenCode: `1` sends a request unchecked if the check cannot run |
| `DATAMUZZLE_PYTHON` | `python3` | OpenCode: the Python to run |
| `DATAMUZZLE_STATE_DIR` | plugin data folder or `~/.cache/datamuzzle` | where the session vaults live |
| `DATAMUZZLE_DISABLE` | off | `1`: Claude Code hooks do nothing |

## Licence

The plugin code (`integrations/`, `.claude-plugin/`, `package.json`) is MIT, so you can copy the wiring into your own
tools. The detector it calls (`gateway/`) is AGPL-3.0, with the rule packs in `gateway/rules/` under MIT. Running the
plugin on your own machine puts no obligation on you. See `integrations/LICENSE`.
