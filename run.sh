#!/bin/bash
cd "$(dirname "$0")"

# ${VAR:-default} = use $VAR if set, otherwise use "default"
export ADMIN_PASSWORD="${ADMIN_PASSWORD:-12341234}"

# Start Tailwind watcher in background
tailwindcss --input app/static/src/input.css --output app/static/style.css --watch &
TW_PID=$!

# Kill the Tailwind watcher when this script exits
trap 'kill $TW_PID 2>/dev/null' EXIT

uv run uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
