#!/usr/bin/env bash
# مرحلهٔ ۰۹ — اتصال GitHub از روی گوشی و پوش کردن کارها.
# اجرا:
#   bash scripts/termux/09-push.sh --login          # ورود یک‌بارهٔ gh
#   bash scripts/termux/09-push.sh -m "پیام کامیت"  # کامیت و پوش شاخهٔ فعلی
#   bash scripts/termux/09-push.sh -m "..." --main  # صریحاً روی main
#
# توکن/رمز هرگز در اسکریپت یا مخزن نوشته نمی‌شود؛ gh خودش در keystore نگه می‌دارد.
set -euo pipefail
source "$(dirname "$0")/lib.sh"

cd "$OFFICE_HOME"

message=""
target_main=0
login=0

while [[ $# -gt 0 ]]; do
  case "$1" in
    -m | --message)
      message="${2:?متن کامیت لازم است}"
      shift 2
      ;;
    --main) target_main=1; shift ;;
    --login) login=1; shift ;;
    -h | --help)
      sed -n '2,9p' "$0"
      exit 0
      ;;
    *) die "گزینهٔ ناشناخته: $1" ;;
  esac
done

if ! have gh; then
  warn "gh نصب نیست"
  if in_termux; then
    pkg_ensure gh
  else
    die "gh را نصب کن: https://cli.github.com"
  fi
fi

if ! gh auth status >/dev/null 2>&1; then
  log "ورود به GitHub (کد را در مرورگر وارد کن)"
  gh auth login --hostname github.com --git-protocol https --web
fi
if [[ "$login" = "1" ]]; then
  gh auth status
  exit 0
fi

if [[ -z "$(git config user.name || true)" ]]; then
  git config user.name "rahmatullah"
fi
if [[ -z "$(git config user.email || true)" ]]; then
  git config user.email "rahmatullah@users.noreply.github.com"
fi

git config --get credential.helper >/dev/null 2>&1 || gh auth setup-git

branch="$(git rev-parse --abbrev-ref HEAD)"
if [[ "$branch" == "main" && "$target_main" = "0" ]]; then
  warn "روی main هستی. برای پوش مستقیم روی main باید --main را بدهی."
  warn "پیشنهاد:  git switch -c fix/<موضوع>  بعد همین اسکریپت را اجرا کن."
  exit 1
fi

if [[ -n "$(git status --porcelain)" ]]; then
  [[ -n "$message" ]] || die "تغییرهای کامیت‌نشده داری؛ با -m \"پیام\" اجرا کن."
  git add -A
  git commit -m "$message"
  ok "کامیت ساخته شد"
else
  ok "چیزی برای کامیت نیست"
fi

log "پوش شاخهٔ $branch"
git push -u origin "$branch"

record "09-push ok ($branch)"
ok "انجام شد؛ وضعیت CI:  gh run list --limit 3"
