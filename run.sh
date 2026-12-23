#!/usr/bin/env bash
set -euo pipefail
PORT="${PORT:-12000}"
RELOAD_ARGS=()
if [ "${OFFICE_AUTO_RELOAD:-1}" = "1" ]; then
  RELOAD_ARGS+=(--reload)
fi
exec "${PYTHON:-python3}" -m uvicorn app.main:app --host 0.0.0.0 --port "$PORT" "${RELOAD_ARGS[@]}"
