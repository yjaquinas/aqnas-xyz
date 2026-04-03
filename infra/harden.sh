#!/bin/bash
# harden.sh — Ubuntu 24.04 (Arm) VM hardening for aqnas.xyz
# Idempotent: safe to re-run. Requires root.
set -euo pipefail

if [[ $EUID -ne 0 ]]; then
    echo "Error: must run as root (sudo ./harden.sh)"
    exit 1
fi

echo "=== aqnas.xyz VM hardening ==="

# --------------------------------------------------------------------------
# 1. UFW firewall: allow SSH, HTTP, HTTPS only
# --------------------------------------------------------------------------
echo "[1/4] Configuring UFW firewall..."

apt-get install -y -qq ufw > /dev/null 2>&1

# Set default policies (idempotent — ufw accepts these even if already set)
ufw default deny incoming
ufw default allow outgoing

# Allow only the ports we need
ufw allow 22/tcp comment "SSH"
ufw allow 80/tcp comment "HTTP - Caddy"
ufw allow 443/tcp comment "HTTPS - Caddy"

# Enable firewall (--force skips the interactive prompt)
ufw --force enable
echo "  UFW enabled. Rules:"
ufw status verbose

# --------------------------------------------------------------------------
# 2. Fail2ban: protect SSH from brute force
# --------------------------------------------------------------------------
echo "[2/4] Configuring fail2ban..."

apt-get install -y -qq fail2ban > /dev/null 2>&1

# Write a local jail config (overrides are in jail.local, not jail.conf)
cat > /etc/fail2ban/jail.local << 'JAIL'
[DEFAULT]
bantime  = 1h
findtime = 10m
maxretry = 5

[sshd]
enabled  = true
port     = ssh
filter   = sshd
logpath  = /var/log/auth.log
maxretry = 3
bantime  = 1h
JAIL

systemctl enable fail2ban
systemctl restart fail2ban
echo "  fail2ban enabled with SSH jail (maxretry=3, bantime=1h)."

# --------------------------------------------------------------------------
# 3. Disable password-based SSH authentication
# --------------------------------------------------------------------------
echo "[3/4] Disabling password-based SSH..."

SSHD_CONFIG="/etc/ssh/sshd_config"

# Function to set an sshd_config directive idempotently.
# If the directive exists (commented or not), replace it. Otherwise append it.
set_sshd_option() {
    local key="$1"
    local value="$2"
    if grep -qE "^\s*#?\s*${key}\b" "$SSHD_CONFIG"; then
        sed -i "s/^\s*#\?\s*${key}\b.*/${key} ${value}/" "$SSHD_CONFIG"
    else
        echo "${key} ${value}" >> "$SSHD_CONFIG"
    fi
}

set_sshd_option "PasswordAuthentication" "no"
set_sshd_option "ChallengeResponseAuthentication" "no"
set_sshd_option "UsePAM" "yes"
set_sshd_option "PermitRootLogin" "prohibit-password"

# Validate config before restarting
sshd -t
systemctl restart sshd
echo "  Password authentication disabled. Key-based auth only."

# --------------------------------------------------------------------------
# 4. Unattended upgrades for automatic security patches
# --------------------------------------------------------------------------
echo "[4/4] Enabling unattended-upgrades..."

apt-get install -y -qq unattended-upgrades apt-listchanges > /dev/null 2>&1

# Configure auto-upgrades (idempotent — overwrites the file each run)
cat > /etc/apt/apt.conf.d/20auto-upgrades << 'AUTOUPGRADE'
APT::Periodic::Update-Package-Lists "1";
APT::Periodic::Unattended-Upgrade "1";
APT::Periodic::Download-Upgradeable-Packages "1";
APT::Periodic::AutocleanInterval "7";
AUTOUPGRADE

# Ensure security updates are enabled (Ubuntu 24.04 default, but be explicit)
cat > /etc/apt/apt.conf.d/50unattended-upgrades << 'UNATTENDED'
Unattended-Upgrade::Allowed-Origins {
    "${distro_id}:${distro_codename}";
    "${distro_id}:${distro_codename}-security";
    "${distro_id}ESMApps:${distro_codename}-apps-security";
    "${distro_id}ESM:${distro_codename}-infra-security";
};

Unattended-Upgrade::AutoFixInterruptedDpkg "true";
Unattended-Upgrade::MinimalSteps "true";
Unattended-Upgrade::Remove-Unused-Kernel-Packages "true";
Unattended-Upgrade::Remove-Unused-Dependencies "true";
Unattended-Upgrade::Automatic-Reboot "false";
UNATTENDED

systemctl enable unattended-upgrades
systemctl restart unattended-upgrades
echo "  Unattended security upgrades enabled (no auto-reboot)."

# --------------------------------------------------------------------------
# Done
# --------------------------------------------------------------------------
echo ""
echo "=== Hardening complete ==="
echo "  - UFW: ports 22, 80, 443 only"
echo "  - fail2ban: SSH jail active"
echo "  - SSH: password auth disabled"
echo "  - Unattended-upgrades: security patches auto-applied"
echo ""
echo "Verify with:"
echo "  ufw status"
echo "  fail2ban-client status sshd"
echo "  sshd -T | grep passwordauthentication"
echo "  systemctl status unattended-upgrades"
