#!/usr/bin/env bash
# مرحلهٔ ۰۷ — بهینه‌سازی مدل‌های glTF/GLB با gltf-transform.
# اجرا:
#   bash scripts/termux/07-gltf.sh install
#   bash scripts/termux/07-gltf.sh optimize raw.glb out.glb 1024   # ردهٔ موبایل
#   bash scripts/termux/07-gltf.sh optimize raw.glb out.glb 2048   # ردهٔ دسکتاپ
#   bash scripts/termux/07-gltf.sh ktx out.glb out-ktx.glb         # KTX2 (نیازمند toktx)
#
# §22.4: 2048 برای hero دسکتاپ، 1024 برای موبایل، 512 برای LOD2. هرگز بافت 4K
# روی مسیر موبایل بارگذاری نمی‌شود.
set -euo pipefail
source "$(dirname "$0")/lib.sh"

cd "$OFFICE_HOME"
export PATH="$HOME/.local/bin:$PATH"

install_cli() {
  require npm
  if have gltf-transform; then
    ok "gltf-transform از قبل نصب است"
    return 0
  fi
  log "نصب @gltf-transform/cli"
  if npm install -g @gltf-transform/cli; then
    ok "نصب سراسری انجام شد"
  else
    # روی لینوکس بدون root یا داخل proot، prefix سراسری قابل نوشتن نیست.
    warn "نصب سراسری اجازه نداشت؛ نصب در $HOME/.local/bin"
    npm install -g --prefix "$HOME/.local" @gltf-transform/cli
    hash -r
  fi
  have gltf-transform || die "gltf-transform در PATH پیدا نشد؛ PATH را بررسی کن."
}

optimize() {
  local input="${1:?ورودی لازم است}" output="${2:?خروجی لازم است}" size="${3:-1024}"
  [[ -f "$input" ]] || die "فایل ورودی پیدا نشد: $input"
  case "$size" in
    512 | 1024 | 2048) ;;
    *) die "اندازهٔ بافت باید 512 یا 1024 یا 2048 باشد" ;;
  esac
  mkdir -p "$(dirname "$output")"
  log "بهینه‌سازی $input → $output (بافت ${size}px، webp)"
  gltf-transform optimize "$input" "$output" \
    --texture-compress webp \
    --texture-size "$size" \
    --simplify-ratio 0.6 \
    --simplify-error 0.01
  ok "حجم خروجی: $(du -h "$output" | cut -f1)"
}

make_ktx() {
  local input="${1:?ورودی لازم است}" output="${2:?خروجی لازم است}"
  [[ -f "$input" ]] || die "فایل ورودی پیدا نشد: $input"
  if ! have toktx; then
    warn "toktx نیست؛ KTX-Software را نصب کن (در اوبونتو: apt install ktx-tools)"
    warn "داخل Termux معمولاً موجود نیست؛ این مرحله را در proot یا در GitHub Actions اجرا کن."
    return 1
  fi
  gltf-transform etc1s "$input" "$output"
  ok "KTX2 ساخته شد: $output"
}

case "${1:-}" in
  install) install_cli ;;
  optimize) shift; optimize "$@" ;;
  ktx) shift; make_ktx "$@" ;;
  *)
    cat <<'EOF'
استفاده:
  bash scripts/termux/07-gltf.sh install
  bash scripts/termux/07-gltf.sh optimize <input.glb> <output.glb> [512|1024|2048]
  bash scripts/termux/07-gltf.sh ktx <input.glb> <output-ktx.glb>
EOF
    exit 1
    ;;
esac
record "07-gltf ${1:-}"
