<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/logo/datamuzzle-logo-on-dark.png">
    <img src="docs/assets/logo/datamuzzle-logo-transparent.png" alt="DataMuzzle logo: a fox with a padlock muzzle" width="220">
  </picture>
</p>

# DataMuzzle

[![License: AGPL v3](https://img.shields.io/badge/License-AGPL_v3-blue.svg)](LICENSE)
[![Tests](https://github.com/hakhak764/DataMuzzle/actions/workflows/tests.yml/badge.svg)](https://github.com/hakhak764/DataMuzzle/actions/workflows/tests.yml)
![Python 3.13](https://img.shields.io/badge/python-3.13-blue.svg)

🇫🇷 [Version française](README.fr.md)

**Self-hosted privacy gateway for LLMs. It strips personal data from prompts before they reach OpenAI, Anthropic or any
external model, keeps sensitive requests on a private model, and records what left in a tamper-evident audit log. Built for
Arabic, Maghrebi and Gulf dialects, French, English and mixed-language text, and measured in public, failures included.**

![Five real cases, bank, clinic, developer, Libya and law firm: what the user typed, and what the external LLM receives](docs/assets/datamuzzle-examples.png)

More: [20 realistic examples](docs/EXAMPLES.md) across banks, clinics, law firms, HR and developers, in Arabic, French and English, with what each one leaves visible and the two it misses.

## Try it in 60 seconds

No model, no API key, nothing leaves your machine. Open the page, paste a prompt, see what gets masked.

With Docker:

```bash
git clone https://github.com/hakhak764/DataMuzzle && cd DataMuzzle
docker compose up            # then open http://127.0.0.1:8000
```

Without Docker (Python 3.13):

```bash
git clone https://github.com/hakhak764/DataMuzzle && cd DataMuzzle
pip install -r requirements.txt
uvicorn demo.playground.app:app --port 8000          # then open http://127.0.0.1:8000
python demo/playground/redact.py "Call Wei Zhang on 415-555-0132"   # or straight from the terminal
```

The playground runs the rules layer only, the same detector the gateway uses. It is a local demo page with no authentication:
do not expose it on the internet.

## Use it in your browser

Write to ChatGPT, Claude, Gemini or twelve other AI chats as usual. When you send, the DataMuzzle extension swaps names, phones,
IDs, bank details and passwords for placeholders. The AI answers with the placeholders, and you read the answer with the real
values, in a window the site can't look into. No account, no server, no network access.

![A message is typed and sent; the chat receives placeholders; the answer is read with the real values](docs/assets/extension/demo.gif)

It is not in a store yet. In Chrome, Edge or Brave on a computer: download this repository, open `chrome://extensions`, switch on
**Developer mode**, press **Load unpacked** and choose the `extension` folder. Firefox works too.

It runs in a real browser in our tests, on stand-in pages with the same kinds of editor, not yet on the live sites. Like every use
of the rules, it misses some names. All 15 sites, numbers, limits, security design and a comparison with similar extensions:
[docs/BROWSER_EXTENSION.md](docs/BROWSER_EXTENSION.md).

## Use it inside Claude Code and OpenCode

Your coding agent reads `.env` files, customer CSVs and logs, and sends them to a model provider. The DataMuzzle plugin
masks keys, passwords and personal data on your machine first, and puts the real values back in the files the agent
writes. Plain Python 3, no model download, about 80 ms per check.

```bash
claude plugin install datamuzzle --marketplace hakhak764/DataMuzzle   # Claude Code 2.1.275+
opencode plugin add github:hakhak764/DataMuzzle                         # OpenCode 2.6+
```

| what Claude reads in `.env` | what the model receives |
|---|---|
| `STRIPE_SECRET_KEY=sk_live_51HxYzAbCdEfGhIjKlMnOp` | `STRIPE_SECRET_KEY=[DM_SECRET_1]` |
| `PAYOUT_IBAN=TN59 1000 6035 1835 9847 8831` | `PAYOUT_IBAN=[DM_IBAN_1]` |
| `SUPPORT_PHONE=+216 98 452 117` | `SUPPORT_PHONE=[DM_PHONE_1]` |
| `CACHE_TTL=1734567890` | `CACHE_TTL=1734567890` |

Other tools already guard coding agents, mostly for English data and secrets. DataMuzzle's edge is Arabic and French text
and the IDs, phones and IBANs of the Maghreb, Egypt, the Levant and the Gulf. On a set we wrote ourselves (so optimistic)
it catches all 52 values, which only guards against a step back. Comparison, numbers and limits: [docs/CODING_AGENTS.md](docs/CODING_AGENTS.md).

## Use it in Claude Desktop, Cursor and other MCP apps

The DataMuzzle MCP server lets an AI app read a local file with the secrets and personal data already masked, or save a masked copy.
No tool gives the values it found back to the model.

```bash
claude mcp add datamuzzle -- uvx --from git+https://github.com/hakhak764/DataMuzzle datamuzzle-mcp --allow-dir .
```

It does not protect what you paste into a chat: the model has read that before it can call a tool. A coding agent can also open the
original with its own file reader; for automatic protection there, use the plugin above. Like every use of the rules, it misses some
values, names above all. Settings for other apps, design and limits: [docs/MCP.md](docs/MCP.md).

## Before and after

Real output of the rules layer (`gateway.pii.redact`), no model involved. All values are invented.

| case | what the user typed | what the external model receives |
|---|---|---|
| Clinic | Compte rendu: la patiente Leïla Mansouri, née le 12/03/1987, CIN 08123456, suivie pour un diabète de type 2. Contacter le Dr Youssef Gharbi au 71 234 567 avant le renouvellement. | Compte rendu: la patiente `[PER_1]`, née le `[DOB_1]`, `[NATID_1]`, suivie pour un diabète de type 2. Contacter le `[PER_2]` au `[PHONE_1]` avant le renouvellement. |
| HR | HR note: employee Ahmed Al-Mansoori (ID EMP-20931) asks to change his salary account to AE94 0260 0010 1555 5555 555. Personal email: ahmed.m@gmail.com. Passport number: N1234567. | HR note: employee `[PER_1]` (ID `[STAFFID_1]`) asks to change his salary account to `[IBAN_1]`. Personal email: `[EMAIL_1]`. Passport number: `[PASSPORT_1]`. |
| Developer | Voici mon .env: STRIPE_KEY=sk_live_51HxYzAbCdEfGhIjKlMnOp, DB_PASSWORD=Tunis2026!, et le token GitHub ghp_aBcDeFgHiJkLmNoPqRsTuVwXyZ0123456789. | Voici mon .env: STRIPE_KEY=`[SECRET_1]`, DB_PASSWORD=`[SECRET_2]`, et le token GitHub `[SECRET_3]`. |
| Gulf | عزيزي فريق الدعم، أنا عبدالله القحطاني، رقم الهوية 1012345678، وجوالي 0551234567. أرجو تحويل المبلغ إلى SA03 8000 0000 6080 1016 7519. | عزيزي فريق الدعم، أنا `[PER_1]`، رقم الهوية `[NATID_1]`، وجوالي `[PHONE_1]`. أرجو تحويل المبلغ إلى `[IBAN_1]`. |
| Maghreb | Bonjour, je suis Nadia Benjelloun, CIN BE123456, RIB MA64 0115 1900 0001 2050 0053 4921. Mon numéro: 06 12 34 56 78. | Bonjour, je suis `[PER_1]`, `[NATID_1]`, RIB `[IBAN_1]`. Mon numéro: `[PHONE_1]`. |
| Office | ناقش المدير مع رنيم الكبيسي خطة الربع القادم، وأرسلت تقريرها إلى أمل. | ناقش المدير مع `[PER_1]` خطة الربع القادم، وأرسلت تقريرها إلى أمل. |

Left visible on purpose: the diagnosis and the salary request, which the model needs (the router can keep such a request on
your private model). **Missed** by the rules layer, and shown as missed: the lone first name أمل, which is also the word for hope. Every case, with notes: [docs/EXAMPLES.md](docs/EXAMPLES.md).

The mapping (`[PER_1]` → the real name) never leaves the gateway. With the default routing, a prompt with personal data does not
go out at all: the private model answers it. Masking is what makes the PII-free remainder safe to send.

## Honest numbers

**Leak** = sentences containing a person or place where nothing was detected, so the sentence would travel unprotected.
**False alarms** = clean sentences flagged for nothing. Public, human-annotated test splits, not written by us. Full method and
every command: [`BENCHMARK.md`](BENCHMARK.md).

| public test set | Microsoft Presidio (default) | DataMuzzle, rules only | DataMuzzle, rules + learned tagger |
|---|---|---|---|
| Arabic news, CLEANANERCorp (677 sentences with PII, 101 clean): leak / false alarms | 12% / 80% | 52% / 9% | 13% / 12% |
| French newspapers, Europeana (1,517 / 1,483): leak / false alarms | 6% / 24% | 32% / 6% | 9% / 7% |

What this means:

- **Rules alone are not a name detector for open text.** They miss half the Arabic news sentences with a name or place.
- On Arabic, Presidio's low leak comes from flagging 4 in 5 clean sentences. The optional tagger reaches the same leak with a
  seventh of the false alarms. On French, Presidio leaks less than we do.
- Phones, emails, IBANs, cards and national IDs are caught by patterns and checksums, far more reliably than names. Names and
  places are the hard part, for every tool.
- Dialect (Tunisian Darija, Arabizi, Arabic-French mixing) has no public labelled corpus. Our own dialect sets score much better,
  but we wrote them, so [`BENCHMARK.md`](BENCHMARK.md) reports them as counts and marks them optimistic.
- Attack replay runs on every pull request (invented data): 1 of 59 disguised values gets through, 13 of 16 prompt injections
  are flagged, 0 of 30 sentences with a secret go undetected.

## Quickstart

Python 3.13. No server, no API key, runs in seconds:

```bash
git clone https://github.com/hakhak764/DataMuzzle
cd DataMuzzle
pip install -r requirements-dev.txt
python demo/run_demo.py        # end-to-end demo: routing, capture of what would leave, audit tampering checks
pytest -q                      # the full test suite
```

Use the detector directly:

```python
from gateway.pii import redact
safe_text, mapping = redact("Call Wei Zhang on 415-555-0132")
# safe_text == "Call [PER_1] on [PHONE_1]"
```

Run the gateway:

```bash
python -m gateway.add_key my-app            # prints a client key once; only its hash is stored
export ANTHROPIC_API_KEY=...                 # optional: without it, everything stays on the private model
uvicorn gateway.app:app --port 8080          # private model: Ollama on localhost by default (LOCAL_BACKEND=ollama|openai)
curl -s localhost:8080/v1/chat -H "Authorization: Bearer <key>" -H "Content-Type: application/json" \
     -d '{"prompt": "Compare a monolith and microservices for a five-person team", "mode": "auto"}'
```

## How it works

```mermaid
flowchart LR
    C[Client app] -->|prompt + key| D
    subgraph G[Gateway, on your server]
        D[Detect: rules, checksums,<br/>optional tagger or local model] --> R{Route}
        R --> A[(Tamper-evident<br/>audit log)]
    end
    R -->|personal data found,<br/>or detector unsure| P[Private model<br/>Ollama or OpenAI-compatible, local]
    R -->|no personal data,<br/>easy task| P
    R -->|no personal data,<br/>hard task| M[Masked, then frontier model<br/>Claude]
```

Routing, first match wins, privacy always before cost or quality:

1. Personal data found, or a configured detection layer did not answer: **private model**. A client cannot override this.
2. The client asked for local: private model.
3. No frontier key configured: private model.
4. Hard PII-free task, or the client asked for frontier: masked, then the frontier model.
5. Easy PII-free task: private model.

Every decision goes into an HMAC-chained audit log, with a keyed fingerprint and the size of exactly what left the machine, not
the text itself. `python -m gateway.verify_audit` detects edited, deleted or forged entries, and entries cut from the end when
checked against an anchor kept off the server.

## What it is, and what it is not

- **It is** a gateway and a detector library you run yourself, with per-client keys, rate limits, a daily frontier-token quota,
  prompt-injection and output checks, and benchmarks you can rerun.
- **It is not** a compliance certificate, a hosted service, or a guarantee that nothing leaks. The numbers above say how often it
  fails.
- **Not done yet:** no production deployment, no paying client, no independent evaluation on real client messages, and only partial address
  detection (street cue words such as "rue" or "street").

## Coverage

| kind | examples |
|---|---|
| Phones | Gulf, Egypt, Levant, Maghreb (Libya included), EU, UK, US, Brazil; digits in any script, spaced out or spelled in words |
| Bank and card | IBAN for 88 registry countries (mod-97), Tunisian RIB, card numbers (Luhn) |
| National IDs | Emirates ID, Saudi ID, Egyptian ID, Tunisian CIN, French NIR, US SSN, UK NINO, Spanish DNI and NIE, Italian codice fiscale, Aadhaar, Brazilian CPF and CNPJ, Moroccan CIN/CNIE after its label; Qatari QID, Kuwaiti civil ID, Bahraini CPR, Libyan and Jordanian national numbers after their label |
| Other identifiers | passports and dates of birth (after a label), Tunisian tax ID and car plates, emails, encoded blobs (base64, hex) |
| Company and payroll | tax, VAT, company register, social security, employee and bank account numbers, after a French, Arabic or English label ([`docs/28`](docs/28-office-numbers.md)); salaries and the other amounts of a payslip when you ask for it ([`docs/29`](docs/29-salaries.md)) |
| Names and places | Arabic, dialect, Arabizi, French, English: rules and lists, plus an optional learned tagger ([`docs/18`](docs/18-learned-tagger.md)) and an optional local-model layer |
| Secrets | API keys, tokens, passwords, private keys, and each client's own confidential terms |

## Configuration

Environment variables, all optional. The common ones:

| variable | what it does |
|---|---|
| `ANTHROPIC_API_KEY`, `FRONTIER_MODEL` | enable the frontier route |
| `LOCAL_BACKEND`, `OLLAMA_URL`, `LOCAL_BASE_URL`, `LOCAL_MODEL` | private model: Ollama or any OpenAI-compatible local server ([`docs/22`](docs/22-local-backends.md)) |
| `TAGGER_MODEL` | path to the learned name and place tagger (weights not in git; training takes about 45 seconds) |
| `PII_LLM`, `REQUIRE_PII_LLM` | use the local model as a second detection layer, and fail closed if it is down |
| `TERMS_DIR` | each client's own confidential terms to mask |
| `HIDE_SALARIES` | `1` hides the amounts people earn too; off by default, because an AI can't add up what it doesn't see ([`docs/29`](docs/29-salaries.md)) |
| `FRONTIER_DAILY_TOKENS`, `RATE_LIMIT_PER_MIN` | per-client quota and rate limit |
| `KEYS_FILE`, `AUDIT_FILE`, `AUDIT_HMAC_KEY` | where client key hashes and the audit log live |

Server setup and hardening: [`docs/14-deploy-runbook.md`](docs/14-deploy-runbook.md).

## Contributing

The most useful contributions:

1. **Labelled dialect data.** A consented, anonymised sample of real Tunisian, Libyan, Gulf or other Arabic-dialect messages is
   the biggest gap in the benchmark. Open an issue first, and never paste real personal data into an issue.
2. **Country packs.** New identifier formats with a checksum, added to the MIT rule packs in `gateway/rules/` (German tax ID, Dutch BSN, Polish PESEL, Turkish TC Kimlik), each
   with valid and invalid test values.
3. **Bypasses.** Found a way to sneak personal data past the detector? Report it privately as [`SECURITY.md`](SECURITY.md) says.

Details are in [`CONTRIBUTING.md`](CONTRIBUTING.md); bypasses go through [`SECURITY.md`](SECURITY.md). Rule for every detector change: write the test set first, freeze its hash in `bench/FROZEN_*.sha256`, then change the rules,
and report the numbers before and after.

## Project journal

Built step by step while learning DevOps and cybersecurity. One file per step in [`docs/`](docs/), including the problems hit and
how they were solved.

- [x] Workstation and first local LLM (Ollama); small and medium model comparison
- [x] Hardened cloud server: key-only SSH, no root, ufw, fail2ban, automatic security updates
- [x] Private AI API behind a reverse proxy with TLS and authentication
- [x] Hybrid gateway with routing and a tamper-evident audit log ([`docs/10`](docs/10-hybrid-gateway-v0.2.md), [`docs/11`](docs/11-hardening-v0.3.md))
- [x] Arabic, dialect and French detection, measured against a generic tool ([`BENCHMARK.md`](BENCHMARK.md))
- [~] Client-ready demo and proof report ([`docs/12`](docs/12-phase6-demo-and-offer.md)); deployment, monitoring and backups still to do

## License

- **Core gateway and detection engine:** [GNU AGPL-3.0](LICENSE). You can use, change and share the code. If you run a modified
  version as a network service, you must offer its source to the people who use it. For use under other terms, for example
  inside a closed commercial product, commercial licensing is available on request from Private AI Lab, the project's maker: open an issue.
- **Browser extension** in [`extension/`](extension/): AGPL-3.0 as a whole, because it contains the detection engine; the code around the
  detector may be reused under MIT ([details](extension/LICENSE.md)).
- **Detection rule packs** in [`gateway/rules/`](gateway/rules/) (identifier and phone formats with their checksums): [MIT](gateway/rules/LICENSE),
  so anyone can reuse them freely, in any project.
- **Coding-agent plugins and MCP server** in [`integrations/`](integrations/): [MIT](integrations/LICENSE).
  They call the AGPL detector; running them on your own machine puts no obligation on you.
