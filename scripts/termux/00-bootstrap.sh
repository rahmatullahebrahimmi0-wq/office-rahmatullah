#!/usr/bin/env bash
# مرحلهٔ ۰۰ — آماده‌سازی پایهٔ Termux: بسته‌ها، دسترسی حافظه، wake-lock.
# اجرا: bash scripts/termux/00-bootstrap.sh
set -euo pipefail
source "$(dirname "$0")/lib.sh"

in_termux || die "این مرحله فقط داخل Termux اجرا می‌شود (نه در proot و نه روی لینوکس)."

log "به‌روزرسانی فهرست بسته‌های Termux"
pkg update -y
pkg upgrade -y

# gh و curl در فهرست خودت هم بود؛ nodejs-lts به‌جای «.nodejs-lts» (تایپو) نصب می‌شود.
for package in git python ffmpeg sqlite nodejs-lts openssh jq termux-api proot-distro gh curl; do
  pkg_ensure "$package"
done

if [[ ! -d "$HOME/storage" ]]; then
  warn "دسترسی حافظهٔ گوشی تنظیم نشده است. الان یک پنجرهٔ اندروید باز می‌شود؛ «Allow» را بزن."
  termux-setup-storage || warn "termux-setup-storage انجام نشد؛ بعداً دستی اجرا کن."
else
  ok "دسترسی حافظه از قبل تنظیم شده است"
fi

if termux-wake-lock 2>/dev/null; then
  ok "wake-lock فعال شد (از kill شدن سرویس در پس‌زمینه جلوگیری می‌کند)"
else
  warn "wake-lock فعال نشد؛ از تنظیمات اندروید باتری Termux را بدون محدودیت کن."
fi

record "00-bootstrap ok (termux)"
log "مرحلهٔ بعد: bash scripts/termux/01-proot-ubuntu.sh"
