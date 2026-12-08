# 04 — Cloud server hardening (2026-12-08)

## Server
DigitalOcean droplet, 1 vCPU / 1 GB, Amsterdam (AMS3), Ubuntu 24.04 LTS. Old trading droplet destroyed after a code-only backup.

## Hardening applied
- Dedicated SSH key for the server (`do_lab`), separate from the GitHub key; SSH config alias `lab`.
- Non-root sudo user; root login disabled.
- Password and keyboard-interactive authentication disabled — public keys only. `MaxAuthTries 3`.
  Placed in `sshd_config.d/00-hardening.conf` so it overrides `50-cloud-init.conf` (sshd keeps the first value it reads).
- Changes validated with `sshd -t` and kept a second SSH session open as a lockout safety net.
- ufw: default deny incoming, allow only OpenSSH.
- fail2ban on sshd (systemd backend): 5 failures in 10 min → 1 h ban.
- unattended-upgrades for automatic security patches; rebooted to load the new kernel and verified every control survives a reboot.

## Evidence
- Root login → `Permission denied (publickey)`; password login → `Permission denied (publickey)`.
- Within the first hour online, the server logged 7 failed SSH attempts — automated internet scanners started immediately.
