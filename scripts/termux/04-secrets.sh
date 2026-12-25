#!/usr/bin/env bash
# مرحلهٔ ۰۴ — نگهداری کلیدها بیرون از مخزن.
# اجرا: bash scripts/termux/04-secrets.sh          (ساخت یا افزودن کلید)
#       bash scripts/termux/04-secrets.sh --check  (فقط بررسی، بدون چاپ مقدار)
#
# قواعد: فایل ~/.office_env با مجوز 600، هیچ مقداری چاپ نمی‌شود، هیچ کلیدی
# داخل مخزن یا git نوشته نمی‌شود (§22.1).
set -euo pipefail
source "$(dirname "$0")/lib.sh"

ENV_FILE="${OFFICE_ENV_FILE:-$HOME/.office_env}"

if [[ "${1:-}" == "--check" ]]; then
  if [[ ! -r "$ENV_FILE" ]]; then
    die "$ENV_FILE نیست؛ بدون آرگومان اجرا کن تا ساخته شود."
  fi
  # shellcheck disable=SC1090
  source "$ENV_FILE"
  printf '%-22s %s\n' "VARIABLE" "STATUS"
  for name in GROQ_API_KEY VENICE_API_KEY GEMINI_API_KEY OPENROUTER_API_KEY CLOUDFLARE_API_TOKEN MOBILERUN_API_KEY COMPOSIO_API_KEY; do
    value="${!name:-}"
    if [[ -n "$value" ]]; then
      printf '%-22s تنظیم شده (%d کاراکتر)\n' "$name" "${#value}"
    else
      printf '%-22s خالی\n' "$name"
    fi
  done
  exit 0
fi

if [[ ! -e "$ENV_FILE" ]]; then
  umask 077
  : >"$ENV_FILE"
  log "فایل $ENV_FILE ساخته شد"
fi
chmod 600 "$ENV_FILE"

add_key() {
  local name="$1" hint="$2" value
  if grep -q "^export $name=" "$ENV_FILE" 2>/dev/null; then
    read -r -p "$name از قبل هست؛ بازنویسی شود؟ [y/N] " answer
    [[ "${answer,,}" == "y" ]] || {
      ok "$name دست‌نخورده ماند"
      return 0
    }
    grep -v "^export $name=" "$ENV_FILE" >"$ENV_FILE.tmp"
    mv "$ENV_FILE.tmp" "$ENV_FILE"
    chmod 600 "$ENV_FILE"
  fi
  read -r -s -p "$name ($hint): " value
  echo
  if [[ -z "$value" ]]; then
    warn "$name خالی ماند"
    return 0
  fi
  printf 'export %s=%q\n' "$name" "$value" >>"$ENV_FILE"
  ok "$name ثبت شد (${#value} کاراکتر)"
}

add_key GROQ_API_KEY "gsk_..."
add_key VENICE_API_KEY "از venice.ai"
add_key GEMINI_API_KEY "از Google AI Studio"
add_key OPENROUTER_API_KEY "اختیاری"

chmod 600 "$ENV_FILE"
record "04-secrets ok"
echo
ok "برای استفاده در همین شل:  source $ENV_FILE"
warn "این فایل هرگز نباید commit شود؛ .gitignore آن را پوشش می‌دهد."
