#!/usr/bin/env bash
# کتابخانهٔ مشترک اسکریپت‌های Termux. با source فراخوانی می‌شود:
#   source "$(dirname "$0")/lib.sh"

if [[ -n "${OFFICE_LIB_LOADED:-}" ]]; then
  return 0
fi
OFFICE_LIB_LOADED=1

OFFICE_HOME="${OFFICE_HOME:-$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)}"
export OFFICE_HOME
STAGE_LOG="${STAGE_LOG:-$OFFICE_HOME/data/logs/stages.log}"

if [[ -t 1 ]]; then
  C_RESET=$'\033[0m'
  C_INFO=$'\033[36m'
  C_OK=$'\033[32m'
  C_WARN=$'\033[33m'
  C_ERR=$'\033[31m'
else
  C_RESET=""
  C_INFO=""
  C_OK=""
  C_WARN=""
  C_ERR=""
fi

log() { printf '%s[stage]%s %s\n' "$C_INFO" "$C_RESET" "$*"; }
ok() { printf '%s[ ok ]%s %s\n' "$C_OK" "$C_RESET" "$*"; }
warn() { printf '%s[warn]%s %s\n' "$C_WARN" "$C_RESET" "$*" >&2; }
die() {
  printf '%s[fail]%s %s\n' "$C_ERR" "$C_RESET" "$*" >&2
  exit 1
}

record() {
  mkdir -p "$(dirname "$STAGE_LOG")"
  printf '%s %s\n' "$(date -u +%FT%TZ)" "$*" >>"$STAGE_LOG"
}

in_termux() { [[ -n "${TERMUX_VERSION:-}" || -d /data/data/com.termux ]]; }
in_proot_ubuntu() { [[ -r /etc/os-release ]] && grep -qi '^ID=ubuntu' /etc/os-release; }

have() { command -v "$1" >/dev/null 2>&1; }

require() {
  have "$1" || die "ابزار «$1» نصب نیست. اول مرحلهٔ ۰۰ را اجرا کن: bash scripts/termux/00-bootstrap.sh"
}

# نصب بستهٔ Termux فقط اگر نصب نباشد.
pkg_ensure() {
  local name="$1"
  if dpkg -s "$name" >/dev/null 2>&1; then
    return 0
  fi
  log "نصب بستهٔ Termux: $name"
  yes | pkg install -y "$name" >/dev/null
}

# بارگذاری کلیدها از ~/.office_env بدون چاپ مقدار.
load_office_env() {
  local file="${OFFICE_ENV_FILE:-$HOME/.office_env}"
  if [[ -r "$file" ]]; then
    # shellcheck disable=SC1090
    source "$file"
    ok "کلیدها از $file خوانده شد"
  else
    warn "فایل $file نیست؛ مرحلهٔ ۰۴ را اجرا کن: bash scripts/termux/04-secrets.sh"
  fi
}

venv_python() {
  if [[ -x "$OFFICE_HOME/.venv/bin/python" ]]; then
    printf '%s' "$OFFICE_HOME/.venv/bin/python"
  else
    printf '%s' "${PYTHON:-python3}"
  fi
}
