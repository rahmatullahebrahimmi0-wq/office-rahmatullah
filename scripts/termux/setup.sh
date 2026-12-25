#!/usr/bin/env bash
# اجرای مرحله‌به‌مرحلهٔ همهٔ مراحل Termux.
#   bash scripts/termux/setup.sh                 # فهرست مراحل + وضعیت
#   bash scripts/termux/setup.sh all             # اجرای پشت‌سرهم (با تأیید هر مرحله)
#   bash scripts/termux/setup.sh 00 02 03        # فقط مرحله‌های انتخاب‌شده
#   bash scripts/termux/setup.sh all --yes       # بدون پرسش (شبیه‌سازی CI)
#
# هر مرحله idempotent است: اجرای دوباره ضرری ندارد.
set -euo pipefail
source "$(dirname "$0")/lib.sh"

declare -A TITLES=(
  [00]="پایهٔ Termux (pkg, storage, wake-lock)"
  [01]="Ubuntu پرووت + پیش‌نیازها"
  [02]="محیط پایتون پروژه (.venv, pip)"
  [03]="اجرای سرور توسعه (foreground)"
  [04]="کلیدها در ~/.office_env"
  [05]="تنظیمات اندروید (ADB)"
  [06]="Blender + MPFB2 (داخل پرووت)"
  [07]="بهینه‌سازی glTF"
  [08]="تولید تصویر Venice"
  [09]="اتصال GitHub و پوش"
)
ORDER=(00 01 02 03 04 05 06 07 08 09)

show_table() {
  printf '%-4s %-45s %s\n' "مرحله" "کار" "وضعیت"
  printf '%-4s %-45s %s\n' "-----" "---------------------------------------------" "------"
  for stage in "${ORDER[@]}"; do
    local status="اجرا نشده"
    if [[ -f "$STAGE_LOG" ]] && grep -q "^[0-9T:-]*Z ${stage}-" "$STAGE_LOG"; then
      status="انجام شده"
    fi
    printf '%-4s %-45s %s\n' "$stage" "${TITLES[$stage]}" "$status"
  done
  echo
  echo "لاگ: $STAGE_LOG"
}

stage_script() {
  local stage="$1" found
  found="$(find "$OFFICE_HOME/scripts/termux" -maxdepth 1 -name "${stage}-*.sh" | sort | head -1)"
  [[ -n "$found" ]] || die "اسکریپت مرحلهٔ $stage پیدا نشد"
  printf '%s' "$found"
}

run_stage() {
  local stage="$1"
  log "مرحلهٔ $stage — ${TITLES[$stage]}"
  bash "$(stage_script "$stage")"
}

if [[ $# -eq 0 ]]; then
  show_table
  exit 0
fi

assume_yes=0
stages=()
for item in "$@"; do
  case "$item" in
    --yes | -y) assume_yes=1 ;;
    all) stages+=("${ORDER[@]}") ;;
    [0-9][0-9]) stages+=("$item") ;;
    *) die "آرگومان ناشناخته: $item" ;;
  esac
done

# مرحلهٔ ۰۳ تا وقتی سرور بالا می‌آید اجرا نمی‌شود؛ همیشه آخر باشد.
for stage in "${stages[@]}"; do
  if [[ "$assume_yes" = "0" ]]; then
    read -r -p "مرحلهٔ $stage (${TITLES[$stage]}) اجرا شود؟ [y/N] " answer
    [[ "${answer,,}" == "y" ]] || {
      warn "رد شد: $stage"
      continue
    }
  fi
  run_stage "$stage"
  record "${stage}-${TITLES[$stage]}"
done

ok "پایان"
