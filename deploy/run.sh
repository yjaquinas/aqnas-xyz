#!/bin/bash
# deploy/run.sh — Deploy aqnas.xyz from main branch
# Called by GitHub Actions via SSH or manually on the server.
set -euo pipefail

export PATH="$HOME/.local/bin:$PATH"

APP_DIR="/opt/aqnas-xyz/aqnas-xyz"
HEALTH_URL="http://127.0.0.1:8011/health"
HEALTH_TIMEOUT=10
HEALTH_RETRIES=5

echo "=== Deploying aqnas.xyz ==="

# --------------------------------------------------------------------------
# 1. Pull latest code
# --------------------------------------------------------------------------
echo "[1/6] Pulling latest from main..."
cd "$APP_DIR"
git pull origin main

# --------------------------------------------------------------------------
# 2. Install/update dependencies
# --------------------------------------------------------------------------
echo "[2/6] Syncing dependencies..."
uv sync --frozen

# --------------------------------------------------------------------------
# 3. Build Tailwind CSS
# --------------------------------------------------------------------------
echo "[3/6] Building Tailwind CSS..."

if ! command -v tailwindcss &> /dev/null; then
  echo "  tailwindcss not found — installing standalone CLI..."
  ARCH=$(uname -m)
  case "$ARCH" in
    aarch64|arm64) TW_ARCH="linux-arm64" ;;
    x86_64)        TW_ARCH="linux-x64" ;;
    *)             echo "FATAL: Unsupported architecture $ARCH"; exit 1 ;;
  esac
  TW_VERSION="v4.2.2"
  mkdir -p "$HOME/.local/bin"
  curl -fsSL "https://github.com/tailwindlabs/tailwindcss/releases/download/${TW_VERSION}/tailwindcss-${TW_ARCH}" \
    -o "$HOME/.local/bin/tailwindcss"
  chmod +x "$HOME/.local/bin/tailwindcss"
  echo "  Installed tailwindcss $(tailwindcss --version 2>&1 | head -1)"
fi

tailwindcss --input app/static/src/input.css --output app/static/style.css --minify

if [[ ! -f app/static/style.css ]]; then
  echo "FATAL: Tailwind build produced no output"
  exit 1
fi

# --------------------------------------------------------------------------
# 4. Update Caddy config (if changed)
# --------------------------------------------------------------------------
echo "[4/6] Checking Caddy config..."
if ! diff -q infra/aqnas-xyz.caddy /etc/caddy/conf.d/aqnas-xyz.caddy &>/dev/null; then
    echo "  aqnas-xyz.caddy changed — copying and reloading Caddy..."
    sudo cp infra/aqnas-xyz.caddy /etc/caddy/conf.d/aqnas-xyz.caddy
    sudo systemctl reload caddy
    echo "  Caddy reloaded."
else
    echo "  Caddy config unchanged — skipping."
fi

# --------------------------------------------------------------------------
# 5. Restart the application service
# --------------------------------------------------------------------------
echo "[5/6] Restarting aqnas-xyz service..."
sudo systemctl restart aqnas-xyz

# --------------------------------------------------------------------------
# 6. Post-deploy health check
# --------------------------------------------------------------------------
echo "[6/6] Running health check..."

attempt=0
while [[ $attempt -lt $HEALTH_RETRIES ]]; do
    attempt=$((attempt + 1))
    sleep 2

    http_code=$(curl -s -o /dev/null -w "%{http_code}" --max-time "$HEALTH_TIMEOUT" "$HEALTH_URL" 2>/dev/null || echo "000")

    if [[ "$http_code" == "200" ]]; then
        echo "Health check passed (HTTP $http_code) on attempt $attempt."
        echo ""
        echo "=== Deploy successful ==="
        exit 0
    fi

    echo "  Attempt $attempt/$HEALTH_RETRIES: HTTP $http_code (waiting...)"
done

echo ""
echo "=== Deploy FAILED — health check did not return 200 ==="
echo "Diagnostics:"
echo "  systemctl status aqnas-xyz"
echo "  journalctl -u aqnas-xyz -n 50 --no-pager"
systemctl status aqnas-xyz --no-pager || true
exit 1
