# 06 — Privacy-aware gateway v0.1 (2026-12-08)

FastAPI service in front of the models. Code: [`gateway/`](../gateway/), 12 tests in [`tests/`](../tests/).

## What it does
- **Per-client API keys**, stored as SHA-256 hashes only (`keys.json` is git-ignored).
- **PII detection v0** (rule-based): Tunisian phones in all common formats, Arabic-Indic digits, CIN, RIB, IBAN, Luhn-checked cards, emails.
- **Routing:** any PII → private local model, always. No PII → frontier API if configured (prompt redacted anyway, defence in depth), else local.
- **Tamper-evident audit log:** JSON lines hash-chained with SHA-256; the prompt itself is never stored (hash + length + PII types only).

## Live run (laptop, qwen3:8b on CPU)
| Request | Route | PII detected | Latency |
|---|---|---|---|
| Darija text with phone + IBAN | local | IBAN, PHONE | 26.4 s (cold load) |
| "What is a firewall?" | local (frontier not configured) | — | 9.0 s |

Audit verification: intact log ✅; one edited field ❌ detected; deleted line ❌ detected.

## Gaps found by the live run
- The name "محمد" in a Darija sentence was **not** detected — names/addresses in Arabic, Darija and mixed Arabic-French need Phase 5.
- 8B summarises Darija poorly; CPU latency 9-26 s — fine for a lab, GPU needed for production.
