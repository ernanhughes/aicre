#!/bin/sh
# AIRCE one-command offline demonstration (Linux/macOS).
# Demo mode: loopback only, isolated database, offline fixture/cassette
# provider, no paid inference, ephemeral identities.
set -eu
REPO=$(dirname "$0")
cd "$REPO"

for cmd in python3 npm; do
  if ! command -v "$cmd" >/dev/null 2>&1; then
    echo "Missing prerequisite: $cmd is required but was not found on PATH."
    exit 1
  fi
done
if ! command -v python >/dev/null 2>&1; then
  echo "Note: 'python' not found; using 'python3' for the server."
  alias python=python3 2>/dev/null || true
fi

export AIRCE_MODE=demo
export AIRCE_DEMO_DB="${TMPDIR:-/tmp}/airce-demo.sqlite3"
export AIRCE_PROVIDER=fixture
unset AIRCE_AUTHORIZE_PAID_CALLS || true
if [ ! -f frontend/dist/index.html ]; then
  echo "Building frontend (first launch only)..."
  (cd frontend && npm ci && npm run build)
fi

echo "Demo diagnostics:"
echo "  AIRCE_MODE=$AIRCE_MODE"
echo "  AIRCE_DEMO_DB=$AIRCE_DEMO_DB"
echo "  Provider: fixture/offline-recorded, paid inference disabled"
echo "Starting demo server on http://127.0.0.1:8000/app/ ..."
if command -v xdg-open >/dev/null 2>&1; then
  (xdg-open http://127.0.0.1:8000/app/ >/dev/null 2>&1 &)
elif command -v open >/dev/null 2>&1; then
  (open http://127.0.0.1:8000/app/ >/dev/null 2>&1 &)
fi
python -m uvicorn airce.api:app_factory --factory --host 127.0.0.1 --port 8000
