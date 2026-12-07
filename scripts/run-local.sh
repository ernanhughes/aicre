#!/bin/sh
# AIRCE local demonstration (POSIX sh)
# Fixture provider only. No model traffic, no paid inference.
set -eu
REPO=$(dirname "$(dirname "$0")")
cd "$REPO"
: "${AIRCE_DB:=${TMPDIR:-/tmp}/airce-demo.sqlite3}"
export AIRCE_DB
: "${AIRCE_EDITOR_TOKEN:=$(printf 'e%.0s' $(seq 36))}"
: "${AIRCE_REVIEWER_TOKEN:=$(printf 'r%.0s' $(seq 36))}"
: "${AIRCE_ANALYST_TOKEN:=$(printf 'a%.0s' $(seq 36))}"
: "${AIRCE_ADMIN_TOKEN:=$(printf 'd%.0s' $(seq 36))}"
export AIRCE_EDITOR_TOKEN AIRCE_REVIEWER_TOKEN AIRCE_ANALYST_TOKEN AIRCE_ADMIN_TOKEN
export AIRCE_IDENTITIES="{\"demo-editor\":{\"role\":\"editor\",\"token\":\"$AIRCE_EDITOR_TOKEN\"},\"demo-analyst\":{\"role\":\"analyst\",\"token\":\"$AIRCE_ANALYST_TOKEN\"},\"demo-reviewer\":{\"role\":\"reviewer\",\"token\":\"$AIRCE_REVIEWER_TOKEN\"},\"demo-admin\":{\"role\":\"admin\",\"token\":\"$AIRCE_ADMIN_TOKEN\"}}"
echo "AIRCE_DB=$AIRCE_DB"
echo "Open http://127.0.0.1:8000/app/ after startup. Frontend build required: cd frontend && npm ci && npm run build"
python -m uvicorn airce.api:app_factory --factory --host 127.0.0.1 --port 8000
