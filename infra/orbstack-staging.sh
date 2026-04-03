#!/bin/bash
# orbstack-staging.sh — Set up OrbStack ubuntu-staging container to mirror production
#
# Prerequisites:
#   OrbStack installed on macOS
#   Create the container first:
#     orb create ubuntu:24.04 ubuntu-staging
#   Then run this script inside the container:
#     orb shell ubuntu-staging
#     bash /home/aquinas/aqnas/infra/orbstack-staging.sh
#
# The host directory /home/aquinas/aqnas is automatically accessible
# inside the OrbStack container at the same path.
set -euo pipefail

if [[ $EUID -ne 0 ]]; then
    echo "Error: must run as root (sudo bash orbstack-staging.sh)"
    exit 1
fi

echo "=== Setting up OrbStack staging environment ==="

# --------------------------------------------------------------------------
# 1. System packages
# --------------------------------------------------------------------------
echo "[1/5] Installing system packages..."
apt-get update -qq
apt-get install -y -qq \
    python3.12 \
    python3.12-venv \
    caddy \
    sqlite3 \
    curl \
    git \
    > /dev/null 2>&1

echo "  Installed: python3.12, caddy, sqlite3, curl, git"

# --------------------------------------------------------------------------
# 2. Install uv (Python package manager)
# --------------------------------------------------------------------------
echo "[2/5] Installing uv..."
if ! command -v uv &> /dev/null; then
    curl -LsSf https://astral.sh/uv/install.sh | sh
    echo "  uv installed."
else
    echo "  uv already installed, skipping."
fi

# --------------------------------------------------------------------------
# 3. Install rclone (for backup script testing)
# --------------------------------------------------------------------------
echo "[3/5] Installing rclone..."
if ! command -v rclone &> /dev/null; then
    curl -LsSf https://rclone.org/install.sh | bash
    echo "  rclone installed."
else
    echo "  rclone already installed, skipping."
fi

# --------------------------------------------------------------------------
# 4. Create aqnas service user and directory structure
# --------------------------------------------------------------------------
echo "[4/5] Creating user and directory structure..."

# Create aqnas user if it does not exist
if ! id -u aqnas &> /dev/null; then
    useradd --system --shell /usr/sbin/nologin --home-dir /opt/aqnas aqnas
    echo "  Created aqnas system user."
else
    echo "  aqnas user already exists, skipping."
fi

# Create directory structure matching production
mkdir -p /opt/aqnas/app
mkdir -p /opt/aqnas/data
mkdir -p /opt/aqnas/backups
mkdir -p /var/log/caddy

# /opt/aqnas/app will be symlinked to the host repo
# Remove the directory if it's empty so we can symlink
if [[ -d /opt/aqnas/app && ! -L /opt/aqnas/app ]]; then
    if [[ -z "$(ls -A /opt/aqnas/app 2>/dev/null)" ]]; then
        rmdir /opt/aqnas/app
    fi
fi

# Create symlink from /opt/aqnas/app to the host-mounted repo
HOST_REPO="/home/aquinas/aqnas"
if [[ -d "$HOST_REPO" && ! -L /opt/aqnas/app ]]; then
    ln -sf "$HOST_REPO" /opt/aqnas/app
    echo "  Symlinked /opt/aqnas/app -> $HOST_REPO"
elif [[ -L /opt/aqnas/app ]]; then
    echo "  /opt/aqnas/app symlink already exists, skipping."
else
    echo "  Warning: $HOST_REPO not found. Symlink not created."
    echo "  The host directory should be accessible at $HOST_REPO inside the container."
fi

# Set ownership
chown -R aqnas:aqnas /opt/aqnas/data
chown -R aqnas:aqnas /opt/aqnas/backups

echo "  Directory structure:"
echo "    /opt/aqnas/app     -> $HOST_REPO (symlink)"
echo "    /opt/aqnas/data    (aqnas:aqnas, for app.db)"
echo "    /opt/aqnas/backups (aqnas:aqnas, for backup files)"

# --------------------------------------------------------------------------
# 5. Install Caddyfile and systemd unit
# --------------------------------------------------------------------------
echo "[5/5] Installing Caddyfile and systemd unit..."

INFRA_DIR="$HOST_REPO/infra"

# Copy Caddyfile
if [[ -f "$INFRA_DIR/Caddyfile" ]]; then
    cp "$INFRA_DIR/Caddyfile" /etc/caddy/Caddyfile
    echo "  Caddyfile installed to /etc/caddy/Caddyfile"
else
    echo "  Warning: $INFRA_DIR/Caddyfile not found, skipping."
fi

# Copy systemd unit
if [[ -f "$INFRA_DIR/aqnas-web.service" ]]; then
    cp "$INFRA_DIR/aqnas-web.service" /etc/systemd/system/aqnas-web.service
    systemctl daemon-reload
    echo "  aqnas-web.service installed and daemon reloaded."
else
    echo "  Warning: $INFRA_DIR/aqnas-web.service not found, skipping."
fi

# Copy backup cron
if [[ -f "$INFRA_DIR/backup-cron" ]]; then
    cp "$INFRA_DIR/backup-cron" /etc/cron.d/aqnas-backup
    chmod 644 /etc/cron.d/aqnas-backup
    echo "  Backup cron installed to /etc/cron.d/aqnas-backup"
else
    echo "  Warning: $INFRA_DIR/backup-cron not found, skipping."
fi

# --------------------------------------------------------------------------
# Done
# --------------------------------------------------------------------------
echo ""
echo "=== Staging environment ready ==="
echo ""
echo "Next steps:"
echo "  1. cd /opt/aqnas/app && uv sync"
echo "  2. For local dev (no Caddy):  uv run uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload"
echo "  3. For full staging (Caddy):  sudo systemctl start caddy && sudo systemctl start aqnas-web"
echo ""
echo "Note: Caddy TLS will not work locally. For staging, use http://localhost:8000 directly."
