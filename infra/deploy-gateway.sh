#!/usr/bin/env bash
# Deploys the gateway on the lab server, behind Caddy.
#   Internet -> Caddy (TLS) -> gateway 127.0.0.1:8080 (keys, PII routing, audit) -> Ollama 127.0.0.1:11434
# Usage (as root): bash deploy-gateway.sh <client-name>
set -euo pipefail
CLIENT="${1:-demo-client}"
REPO="https://github.com/hakhak764/private-ai-lab.git"
APP="/opt/private-ai-lab"
DOMAIN="104-248-193-220.sslip.io"
LOCAL_MODEL="qwen2.5:0.5b"

apt-get install -yq python3-venv git >/dev/null

# Dedicated unprivileged system user — the gateway never runs as root
id gateway &>/dev/null || useradd --system --home /var/lib/gateway --shell /usr/sbin/nologin gateway

if [ -d "$APP/.git" ]; then git -C "$APP" pull --ff-only; else git clone -q "$REPO" "$APP"; fi
python3 -m venv "$APP/.venv"
"$APP/.venv/bin/pip" install -q fastapi uvicorn httpx

install -d -o gateway -g gateway -m 750 /var/lib/gateway      # audit log lives here
install -d -o root    -g gateway -m 750 /etc/gateway          # keys live here
[ -f /etc/gateway/keys.json ] || echo '{}' > /etc/gateway/keys.json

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
ExecStart=$APP/.venv/bin/uvicorn gateway.app:app --host 127.0.0.1 --port 8080
Restart=on-failure
# systemd sandboxing
NoNewPrivileges=true
ProtectSystem=strict
ProtectHome=true
PrivateTmp=true
ReadWritePaths=/var/lib/gateway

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
echo ""
echo "=== CLIENT KEY for '$CLIENT' — shown only once, save it on your laptop:"
echo "$KEY"
