#!/usr/bin/env bash
# Deploys the gateway on the lab server, behind Caddy.
#   Internet -> Caddy (TLS) -> gateway 127.0.0.1:8080 (keys, PII routing, audit) -> Ollama 127.0.0.1:11434
# Usage (as root): bash deploy-gateway.sh <client-name>
#   Optional env: REF=<tag|commit|branch> (default main; pin a reviewed commit in production),
#                 DOMAIN=<host>, LOCAL_MODEL=<ollama model>
set -euo pipefail
CLIENT="${1:-demo-client}"
REPO="https://github.com/hakhak764/private-ai-lab.git"
APP="/opt/private-ai-lab"
REF="${REF:-main}"
DOMAIN="${DOMAIN:-104-248-193-220.sslip.io}"
LOCAL_MODEL="${LOCAL_MODEL:-qwen2.5:0.5b}"

apt-get install -yq python3-venv git >/dev/null

# Dedicated unprivileged system user — the gateway never runs as root
id gateway &>/dev/null || useradd --system --home /var/lib/gateway --shell /usr/sbin/nologin gateway

[ -d "$APP/.git" ] || git clone -q "$REPO" "$APP"
git -C "$APP" fetch -q --tags origin
git -C "$APP" checkout -q "$REF"
git -C "$APP" merge -q --ff-only "origin/$REF" 2>/dev/null || true   # only when REF is a branch
python3 -m venv "$APP/.venv"
"$APP/.venv/bin/pip" install -q -r "$APP/requirements.txt"

install -d -o gateway -g gateway -m 750 /var/lib/gateway      # audit log lives here
install -d -o root    -g gateway -m 750 /etc/gateway          # keys live here
[ -f /etc/gateway/keys.json ] || echo '{}' > /etc/gateway/keys.json

# Secrets for the service (never in the unit file, never in git): audit HMAC key + optional Anthropic key.
# Put ANTHROPIC_API_KEY=... and PII_LLM=1 in this file by hand; frontier stays OFF until both are set.
if [ ! -f /etc/gateway/gateway.env ]; then
  echo "AUDIT_HMAC_KEY=$(openssl rand -hex 32)" > /etc/gateway/gateway.env
fi
chown root:gateway /etc/gateway/gateway.env && chmod 640 /etc/gateway/gateway.env

# An audit log written by an older version (plain SHA-256 chain) cannot be verified with the HMAC key: keep it aside.
if [ -f /var/lib/gateway/audit.jsonl ] && ! head -1 /var/lib/gateway/audit.jsonl | grep -q '"seq"'; then
  mv /var/lib/gateway/audit.jsonl "/var/lib/gateway/audit.legacy-$(date +%Y%m%d%H%M%S).jsonl"
fi

cat > /etc/systemd/system/gateway.service <<EOF
[Unit]
Description=Private AI Gateway
After=network.target ollama.service

[Service]
User=gateway
Group=gateway
WorkingDirectory=$APP
Environment=LOCAL_MODEL=$LOCAL_MODEL
Environment=KEYS_FILE=/etc/gateway/keys.json
Environment=AUDIT_FILE=/var/lib/gateway/audit.jsonl
EnvironmentFile=/etc/gateway/gateway.env
ExecStart=$APP/.venv/bin/uvicorn gateway.app:app --host 127.0.0.1 --port 8080
Restart=on-failure
# systemd sandboxing
NoNewPrivileges=true
ProtectSystem=strict
ProtectHome=true
PrivateTmp=true
ReadWritePaths=/var/lib/gateway
PrivateDevices=true
ProtectKernelTunables=true
ProtectKernelModules=true
ProtectKernelLogs=true
ProtectControlGroups=true
ProtectClock=true
ProtectHostname=true
RestrictNamespaces=true
RestrictRealtime=true
RestrictSUIDSGID=true
LockPersonality=true
MemoryDenyWriteExecute=true
SystemCallArchitectures=native
CapabilityBoundingSet=
RestrictAddressFamilies=AF_INET AF_INET6 AF_UNIX
UMask=0077

[Install]
WantedBy=multi-user.target
EOF

# Caddy now forwards everything to the gateway (the gateway does authentication)
cat > /etc/caddy/Caddyfile <<EOF
$DOMAIN {
	reverse_proxy 127.0.0.1:8080

	log {
		output file /var/log/caddy/lab-access.log
	}
}
EOF
caddy validate --config /etc/caddy/Caddyfile --adapter caddyfile >/dev/null

# Create the client key (only its hash is stored), then lock down permissions
KEY=$(cd "$APP" && "$APP/.venv/bin/python" -m gateway.add_key "$CLIENT" /etc/gateway/keys.json | tail -1 | sed 's/.*: //')
chown root:gateway /etc/gateway/keys.json
chmod 640 /etc/gateway/keys.json

systemctl daemon-reload
systemctl enable --now gateway >/dev/null 2>&1
systemctl restart gateway
systemctl reload caddy
sleep 4
echo "=== gateway: $(systemctl is-active gateway)   caddy: $(systemctl is-active caddy)"
echo "=== local health: $(curl -s 127.0.0.1:8080/health)"
echo "=== store this audit anchor OFF the server (detects deleted log tail):"
# run from $APP: `python -` puts the current directory on sys.path, and `gateway` lives in $APP
( cd "$APP" && "$APP/.venv/bin/python" - <<'PY'
from gateway.audit import anchor
import os
p = "/var/lib/gateway/audit.jsonl"
print(anchor(p) if os.path.exists(p) else "(no entries yet)")
PY
) || echo "(anchor unavailable: run  cd $APP && .venv/bin/python -m gateway.verify_audit /var/lib/gateway/audit.jsonl --key-hex <AUDIT_HMAC_KEY> --print-anchor )"
echo ""
echo "=== CLIENT KEY for '$CLIENT' — shown only once, save it on your laptop:"
echo "$KEY"
