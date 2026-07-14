#!/usr/bin/env bash
# SeismicDetect AI - local launch (Linux/macOS).
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONPATH="$PWD"
PORT="${1:-8000}"

# Prefer the repo's CPU torch venv if present, else the active interpreter.
PY="../seismicfaultnet/.venv/bin/python"
[ -x "$PY" ] || PY="$(command -v python3 || command -v python)"

echo "Starting SeismicDetect AI on http://127.0.0.1:${PORT}"
exec "$PY" -m uvicorn backend.main:app --host 0.0.0.0 --port "$PORT"
