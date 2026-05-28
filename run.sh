#!/bin/bash
# run.sh — local development entry point
# Starts the Tailwind watcher (if input.css exists) and uvicorn with --reload.
set -euo pipefail

cd "$(dirname "$0")"

TAILWIND_INPUT="app/static/src/input.css"
TAILWIND_OUTPUT="app/static/style.css"

# Dev-only default admin password. Production sets the real value via
# /opt/aqnas-xyz/.env; this fallback just lets the app boot locally.
# (auth.py requires ADMIN_PASSWORD, min 8 chars, or the app won't start.)
export ADMIN_PASSWORD="${ADMIN_PASSWORD:-12341234}"

# Start Tailwind watcher in background (skip if no input.css)
if [[ -f "$TAILWIND_INPUT" ]]; then
    tailwindcss --input "$TAILWIND_INPUT" --output "$TAILWIND_OUTPUT" --watch &
    TW_PID=$!
    trap 'kill $TW_PID 2>/dev/null' EXIT
    echo "Tailwind watcher running (pid=$TW_PID)"
fi

# Start the FastAPI dev server with auto-reload on :8000
uv run uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
