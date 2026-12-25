#!/usr/bin/env bash
# مرحلهٔ ۰۱ — ساخت Ubuntu داخل proot و نصب پیش‌نیازهای سیستمی.
# اجرا: bash scripts/termux/01-proot-ubuntu.sh
# لایهٔ Ubuntu برای Blender و کارهای سنگین است؛ خودِ اپ روی Termux هم اجرا می‌شود.
set -euo pipefail
source "$(dirname "$0")/lib.sh"

require proot-distro

if proot-distro list --installed 2>/dev/null | grep -qw ubuntu; then
  ok "Ubuntu از قبل نصب است"
else
  log "نصب Ubuntu داخل proot (چند دقیقه طول می‌کشد)"
  proot-distro install ubuntu
fi

log "نصب پیش‌نیازها داخل Ubuntu"
proot-distro login ubuntu --shared-tmp -- bash -lc '
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y --no-install-recommends \
  python3 python3-venv python3-pip git ffmpeg build-essential curl ca-certificates
python3 -m venv /opt/office-venv
/opt/office-venv/bin/pip install --upgrade pip >/dev/null
python3 --version
'

ok "Ubuntu آماده است"
record "01-proot-ubuntu ok"
cat <<'EOF'

مرحلهٔ بعد، یکی از این دو مسیر:

  الف) اجرای اپ روی خود Termux (سبک‌تر، توصیه‌شده برای گوشی):
       bash scripts/termux/02-app-setup.sh
       bash scripts/termux/03-run-dev.sh

  ب) اجرای اپ داخل Ubuntu پرووت:
       proot-distro login ubuntu -- bash -lc 'cd /data/data/com.termux/files/home/office-rahmatullah && bash scripts/termux/02-app-setup.sh && bash scripts/termux/03-run-dev.sh'

EOF
