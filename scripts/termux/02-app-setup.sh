#!/usr/bin/env bash
# مرحلهٔ ۰۲ — محیط پایتون پروژه: venv، نصب وابستگی‌ها، بررسی سالم بودن نصب.
# اجرا: bash scripts/termux/02-app-setup.sh          (فقط اجرا)
#       bash scripts/termux/02-app-setup.sh --dev    (+ pytest برای تست‌ها)
set -euo pipefail
source "$(dirname "$0")/lib.sh"

cd "$OFFICE_HOME"

with_dev=0
[[ "${1:-}" == "--dev" ]] && with_dev=1

if [[ ! -x .venv/bin/python ]]; then
  log "ساخت محیط مجازی در $OFFICE_HOME/.venv"
  python3 -m venv .venv
fi

log "نصب وابستگی‌های پروژه"
.venv/bin/python -m pip install --upgrade pip >/dev/null
if [[ "$with_dev" = "1" ]]; then
  .venv/bin/python -m pip install -r requirements-dev.txt
else
  .venv/bin/python -m pip install -r requirements.txt
fi

log "بررسی importها"
.venv/bin/python - <<'PY'
import fastapi, httpx, uvicorn, dotenv, multipart  # noqa: F401
import app.main  # noqa: F401
print("imports ok")
PY

mkdir -p data
ok "محیط پایتون آماده است"
record "02-app-setup ok (dev=$with_dev)"

if [[ "$with_dev" = "1" ]]; then
  log "اجرای تست‌ها"
  .venv/bin/python -m pytest -q
fi
