#!/usr/bin/env bash
# مرحلهٔ ۰۸ — تولید پورتريه و فول‌بادی با Venice (سرویس تصویر).
# اجرا: bash scripts/termux/08-assets-venice.sh lina sara nazanin
#       bash scripts/termux/08-assets-venice.sh <id> [portrait|fullbody|wardrobe]
#
# فقط تصویر غیربرهنه و با پوشش کامل تولید می‌شود: پورتريه، فول‌بادی با لباس
# رسمی، و پیش‌نمایش لباس برای استودیوی ویدیو. این اسکریپت هر درخواست برهنه یا
# جنسی را رد می‌کند. کلید فقط در محیط سرور خوانده می‌شود و در مرورگر نیست (§22.1).
set -euo pipefail
source "$(dirname "$0")/lib.sh"

cd "$OFFICE_HOME"
load_office_env

: "${VENICE_API_KEY:?کلید Venice تنظیم نشده است؛ bash scripts/termux/04-secrets.sh}"

RAW_DIR="${RAW_DIR:-static/lounge/raw}"
OUT_DIR="${OUT_DIR:-static/lounge}"
MODEL="${VENICE_IMAGE_MODEL:-flux-dev}"
mkdir -p "$RAW_DIR" "$OUT_DIR"

if [[ $# -lt 1 ]]; then
  die "حداقل یک شناسه لازم است: bash scripts/termux/08-assets-venice.sh lina sara"
fi

case "${1,,}" in
  nude | naked | topless | nsfw | sexual | erotic | "برهنه")
    die "تصویر برهنه یا جنسی تولید نمی‌شود. این اسکریپت فقط پورتريه/فول‌بادی با پوشش کامل می‌سازد."
    ;;
esac

style_for() {
  case "$1" in
    portrait)
      printf '%s' "photorealistic studio portrait of an adult woman, modest business attire, neutral background, soft key light, 50mm lens, sharp focus"
      ;;
    fullbody)
      printf '%s' "full body photorealistic photograph of an adult woman in formal modest clothing, standing, neutral studio background, natural light, 85mm lens"
      ;;
    wardrobe)
      # §22.3: پیش‌نمایش لباس با رندر سمت سرور. فقط پوشش کامل.
      printf '%s' "fashion preview of a modest outfit on a mannequin, plain background, even lighting, no person"
      ;;
    *) die "نوع نامعتبر: $1 (portrait|fullbody|wardrobe)" ;;
  esac
}

generate() {
  local person="$1" kind="$2"
  local prompt base
  prompt="$(style_for "$kind")"
  [[ -n "$prompt" ]] || return 1
  base="$RAW_DIR/${person}-${kind}"

  log "تولید $kind برای $person"
  curl -sS -f -X POST "https://api.venice.ai/api/v1/image/generate" \
    -H "Authorization: Bearer $VENICE_API_KEY" \
    -H "Content-Type: application/json" \
    -d "$(python3 - "$MODEL" "$prompt" <<'PY'
import json, sys

model, prompt = sys.argv[1], sys.argv[2]
print(json.dumps({
    "model": model,
    "prompt": prompt,
    "negative_prompt": "nudity, nude, nsfw, explicit, child, teen, underwear",
    "width": 768,
    "height": 1024,
    "format": "webp",
    "steps": 30,
    "hide_watermark": False,
}))
PY
)" -o "${base}.json" || {
    warn "درخواست $person/$kind ناموفق بود: $(head -c 200 "${base}.json" 2>/dev/null)"
    return 1
  }

  python3 - "$base" <<'PY'
import base64, json, pathlib, sys

base = pathlib.Path(sys.argv[1])
payload = json.loads(base.with_suffix(".json").read_text())
images = payload.get("images") or []
if not images and isinstance(payload.get("data"), list):
    images = [item.get("b64_json", "") for item in payload["data"]]
if not images:
    sys.exit("پاسخ سرور تصویری نداشت")
for index, encoded in enumerate(images):
    suffix = "" if index == 0 else f"-{index}"
    target = base.with_name(base.name + suffix + ".webp")
    target.write_bytes(base64.b64decode(encoded))
    print("saved", target)
PY
}

person="$1"
shift || true
kinds=("$@")
if [[ ${#kinds[@]} -eq 0 ]]; then
  kinds=(portrait fullbody)
fi

for kind in "${kinds[@]}"; do
  generate "$person" "$kind" || warn "رد شد: $person/$kind"
done

record "08-assets ok ($person: ${kinds[*]})"
ok "خروجی در $RAW_DIR (خام) و $OUT_DIR (تصاویر) است"
warn "پوشهٔ raw در .gitignore است؛ فقط نسخهٔ بهینه‌شده را commit کن."
