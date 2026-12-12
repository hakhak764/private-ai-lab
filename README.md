# Private AI Lab

🇫🇷 [Version française](README.fr.md)

A privacy-aware AI gateway, built step by step while learning DevOps and cybersecurity.

**The problem:** companies want frontier-level AI, but cannot send sensitive data (clients, contracts, health, finance) to external APIs. Generic redaction tools are mostly built for English and miss names, numbers and addresses in Arabic, Tunisian/Maghrebi dialect and mixed Arabic-French text.

**The approach:** a gateway that keeps sensitive requests on a private model the company controls, sends only redacted, non-sensitive work to frontier models, and logs every decision in a tamper-evident audit trail.

## Roadmap
- [x] Phase 1 — Workstation + first local LLM (Ollama); small vs medium model comparison
- [x] Phase 2 — Hardened cloud server: key-only SSH, no root, ufw, fail2ban, auto security updates
- [x] Phase 3 — Private AI API behind a reverse proxy with TLS + authentication
- [x] Phase 4 — **Hybrid gateway** (v0.2): PII → private model; hard PII-free requests → Claude after redaction; easy ones stay local; tamper-evident audit log. v0.3 hardening in [`docs/11`](docs/11-hardening-v0.3.md); redeploy pending
- [ ] Phase 5 — **Arabic / Darija / French PII detection** with a measured benchmark against a generic tool
- [~] Phase 6 — Client-ready demo + proof report + offer kit ([`docs/12`](docs/12-phase6-demo-and-offer.md), [`docs/offer/`](docs/offer/)); monitoring and backups still to do

**Try it (no server, no API key):** `python demo/run_demo.py`

## Journal
See [`docs/`](docs/) — one file per step, including the problems hit and how they were solved.
