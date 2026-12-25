#!/usr/bin/env bash
# مرحلهٔ ۰۳ — اجرای سرور توسعه روی گوشی.
# اجرا: bash scripts/termux/03-run-dev.sh
# پیش‌فرض 127.0.0.1:8000 است (فقط خود گوشی). برای دسترسی از شبکهٔ خانه:
#   OFFICE_HOST=0.0.0.0 bash scripts/termux/03-run-dev.sh
# §22.1: کلیدها فقط در محیط سرور می‌مانند و هیچ کلیدی به مرورگر نمی‌رود.
set -euo pipefail
source "$(dirname "$0")/lib.sh"

cd "$OFFICE_HOME"
load_office_env

PORT="${PORT:-8000}"
HOST="${OFFICE_HOST:-127.0.0.1}"
PY="$(venv_python)"

[[ -x "$PY" ]] || die ".venv پیدا نشد؛ اول bash scripts/termux/02-app-setup.sh را اجرا کن."

if [[ -z "${GROQ_API_KEY:-}" && -z "${OPENROUTER_API_KEY:-}" && -z "${VENICE_API_KEY:-}" ]]; then
  warn "هیچ کلید مدلی تنظیم نشده است؛ زنجیره با Pollinations رایگان کار می‌کند."
fi

mkdir -p data
log "سرور: http://$HOST:$PORT  (برای توقف: Ctrl+C)"
exec "$PY" -m uvicorn app.main:app --host "$HOST" --port "$PORT" --reload
