#!/bin/bash
cd "$(dirname "$0")"

# Set a dev password if not already set
export ADMIN_PASSWORD="${ADMIN_PASSWORD:-local-dev-password-minimum-32-characters-long}"

uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
