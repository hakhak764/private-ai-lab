# 07 — Gateway deployed on the server (2026-12-08)

Internet → Caddy (TLS) → gateway 127.0.0.1:8080 (per-client keys, PII routing, audit) → Ollama 127.0.0.1:11434

Deployed with [`infra/deploy-gateway.sh`](../infra/deploy-gateway.sh):
- dedicated unprivileged `gateway` system user; systemd sandboxing (`ProtectSystem=strict`, `ProtectHome`, `PrivateTmp`, `NoNewPrivileges`, write access only to `/var/lib/gateway`);
- code pulled from this repo; keys in `/etc/gateway/keys.json` (`640 root:gateway`, hashes only);
- the old single Caddy key was retired — authentication moved into the gateway (one key per client).

## Verification from the internet
| Test | Result |
|---|---|
| Health over HTTPS | ✅ |
| Old Caddy key | 401 ✅ |
| French prompt with a phone number | route=local, PHONE detected ✅ |
| Direct access to :8080 | blocked (000) ✅ |
| Server audit log | no phone number stored, chain intact ✅ |
