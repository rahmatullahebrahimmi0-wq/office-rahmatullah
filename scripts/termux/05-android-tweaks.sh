#!/usr/bin/env bash
# مرحلهٔ ۰۵ — تنظیمات اندروید که جلوی کشته شدن Termux را می‌گیرند.
# اجرا: bash scripts/termux/05-android-tweaks.sh
#
# پیش‌نیاز: ADB. یا «Developer options → Wireless debugging» را روشن کن و
# با `adb pair` وصل شو، یا کابل USB بزن. این مرحله بدون گوشیِ مجاز کار نمی‌کند
# و اگر ADB نبود، فقط راهنمای دستی چاپ می‌کند (اختیاری است).
set -euo pipefail
source "$(dirname "$0")/lib.sh"

instructions() {
  cat <<'EOF'
تنظیم دستی (اگر ADB نداری):
  1. Settings → Apps → Termux → Battery → Unrestricted
  2. Settings → Developer options → Wireless debugging → روشن
  3. در Termux:  pkg install android-tools && adb pair <IP:PORT>
     سپس:        adb connect <IP:PORT>
  4. بعد همین اسکریپت را دوباره اجرا کن.
EOF
}

if ! have adb; then
  warn "adb نصب نیست"
  if in_termux; then
    pkg_ensure android-tools || warn "نصب android-tools ناموفق بود"
  fi
fi

if ! have adb; then
  instructions
  record "05-android-tweaks skipped (no adb)"
  exit 0
fi

devices="$(adb devices | awk 'NR>1 && $2=="device" {print $1}')"
if [[ -z "$devices" ]]; then
  warn "هیچ دستگاه مجاز ADB پیدا نشد"
  instructions
  record "05-android-tweaks skipped (no device)"
  exit 0
fi

ok "دستگاه: $(echo "$devices" | tr '\n' ' ')"

log "خاموش کردن phantom process killer برای Termux"
adb shell settings put global settings_enable_monitor_phantom_procs false

log "معاف کردن Termux از بهینه‌سازی باتری"
adb shell cmd deviceidle whitelist "+com.termux" || warn "whitelist انجام نشد (روی بعضی ROMها محدود است)"

log "وضعیت فعلی"
adb shell settings get global settings_enable_monitor_phantom_procs

record "05-android-tweaks ok"
ok "انجام شد؛ برای بازگشت به حالت قبل مقدار را true کن."
