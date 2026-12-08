#!/usr/bin/env bash
# Puts Caddy in front of Ollama: HTTPS (auto Let's Encrypt) + API-key check.
# Ollama stays bound to 127.0.0.1 and is never exposed directly.
set -euo pipefail
DOMAIN="104-248-193-220.sslip.io"

apt-get install -yq caddy
KEY=$(openssl rand -hex 32)

cat > /etc/caddy/Caddyfile <<EOF
$DOMAIN {
	@nokey not header Authorization "Bearer $KEY"
	respond @nokey "unauthorized" 401

	reverse_proxy 127.0.0.1:11434 {
		header_up Host localhost:11434
	}

	log {
		output file /var/log/caddy/lab-access.log
	}
}
EOF
chown root:caddy /etc/caddy/Caddyfile
chmod 640 /etc/caddy/Caddyfile
caddy validate --config /etc/caddy/Caddyfile --adapter caddyfile

ufw allow 80/tcp
ufw allow 443/tcp
systemctl restart caddy
sleep 5
systemctl is-active caddy
echo ""
echo "=== API KEY — save it now on your laptop, it is shown only once:"
echo "$KEY"
