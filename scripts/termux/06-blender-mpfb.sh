#!/usr/bin/env bash
# مرحلهٔ ۰۶ — نصب Blender و افزونهٔ MPFB2 داخل Ubuntu پرووت.
# اجرا (از داخل Ubuntu پرووت):
#   proot-distro login ubuntu -- bash -lc 'cd ~/office-rahmatullah && bash scripts/termux/06-blender-mpfb.sh'
#
# MPFB2 = MakeHuman Plugin For Blender 2. مدل‌سازی بدن با اسکلت استاندارد.
set -euo pipefail
source "$(dirname "$0")/lib.sh"

in_proot_ubuntu || die "این مرحله را داخل Ubuntu پرووت اجرا کن (مرحلهٔ ۰۱)."

export DEBIAN_FRONTEND=noninteractive

if have blender; then
  ok "Blender از قبل نصب است: $(blender --version | head -1)"
else
  log "نصب Blender"
  apt-get update
  apt-get install -y --no-install-recommends blender
fi

MPFB_ZIP="${MPFB_ZIP:-/root/mpfb2.zip}"

if [[ ! -s "$MPFB_ZIP" ]]; then
  log "پیدا کردن آخرین نسخهٔ MPFB2 از GitHub"
  url="$(python3 - <<'PY'
import json, urllib.request

request = urllib.request.Request(
    "https://api.github.com/repos/makehumancommunity/mpfb2/releases/latest",
    headers={"User-Agent": "office-rahmatullah-setup"},
)
with urllib.request.urlopen(request, timeout=60) as response:
    data = json.load(response)
assets = [item["browser_download_url"] for item in data.get("assets", []) if item["name"].endswith(".zip")]
if not assets:
    raise SystemExit("no zip asset found")
print(assets[0])
PY
)" || die "دریافت فهرست نسخه‌ها ناموفق بود؛ آدرس zip را با MPFB_ZIP=... بده."
  log "دریافت $url"
  curl -fL --retry 3 -o "$MPFB_ZIP" "$url"
fi

log "نصب افزونه در Blender"
blender -b --python-expr "
import bpy
bpy.ops.preferences.addon_install(filepath='$MPFB_ZIP')
for module in ('io_mpfb2', 'mpfb'):
    try:
        bpy.ops.preferences.addon_enable(module=module)
    except Exception as exc:
        print('skip', module, exc)
bpy.ops.wm.save_userpref()
print('MPFB2 installed')
"

log "بررسی نصب"
blender -b --python-expr "
import addon_utils
names = [module.__name__ for module in addon_utils.modules() if 'mpfb' in module.__name__.lower()]
print('mpfb addons:', names)
" | grep -i mpfb || warn "افزونه در فهرست دیده نشد؛ خروجی بالا را بررسی کن."

record "06-blender-mpfb ok"
ok "Blender + MPFB2 آماده است"
