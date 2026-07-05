#!/bin/bash
# deploy/run.sh — Deploy aqnas-xyz from main branch
# Called by GitHub Actions via SSH or manually on the server.
set -euo pipefail

export PATH="$HOME/.local/bin:$PATH"

# ── Project config ────────────────────────────────────────────────────
APP_DIR="/opt/aqnas-xyz/aqnas-xyz"
SERVICE="aqnas-xyz"
PORT=8011
HEALTH_PATH="/health"
HEALTH_TIMEOUT=10
HEALTH_RETRIES=5
# ──────────────────────────────────────────────────────────────────────

cd "$APP_DIR"
echo "=== Deploying $SERVICE ==="

# 1. Sync to remote main
#
# Uses `sg` to activate the aqnas-xyz group for the wrapped command.
# Without this, git's writes inside .git/objects/ can land as deploy:deploy
# (despite the setgid bit on the repo dir), and the service user can't read.
# Uses `git reset --hard` rather than `git pull` so origin/main is truth.
echo "[1/5] Syncing to origin/main..."
sg "$SERVICE" -c "git fetch origin main && git reset --hard origin/main"

# 2. Install/update dependencies
echo "[2/5] Syncing dependencies..."
uv sync --frozen --no-dev

# 3. Sync Caddy config (if changed)
echo "[3/5] Checking Caddy config..."
CADDY_SRC="$APP_DIR/infra/${SERVICE}.caddy"
CADDY_DST="/etc/caddy/conf.d/${SERVICE}.caddy"
if [[ -f "$CADDY_SRC" ]] && ! diff -q "$CADDY_SRC" "$CADDY_DST" &>/dev/null; then
    echo "  Caddy config changed — copying and reloading..."
    sudo cp "$CADDY_SRC" "$CADDY_DST"
    sudo systemctl reload caddy
    echo "  Caddy reloaded."
else
    echo "  Caddy config unchanged or missing — skipping."
fi

# 4. Restart the application service
echo "[4/5] Restarting $SERVICE service..."
sudo systemctl restart "$SERVICE"

# 5. Health check
echo "[5/5] Running health check..."
attempt=0
while [[ $attempt -lt $HEALTH_RETRIES ]]; do
    attempt=$((attempt + 1))
    sleep 2
    http_code=$(curl -s -o /dev/null -w "%{http_code}" --max-time "$HEALTH_TIMEOUT" \
        "http://127.0.0.1:$PORT$HEALTH_PATH" 2>/dev/null || echo "000")
    if [[ "$http_code" == "200" ]]; then
        echo "Health check passed (HTTP $http_code) on attempt $attempt."
        echo "=== Deploy successful ==="
        exit 0
    fi
    echo "  Attempt $attempt/$HEALTH_RETRIES: HTTP $http_code (waiting...)"
done

echo "=== Deploy FAILED — health check did not return 200 ==="
echo "Diagnostics:"
echo "  systemctl status $SERVICE"
echo "  journalctl -u $SERVICE -n 50 --no-pager"
systemctl status "$SERVICE" --no-pager || true
exit 1
