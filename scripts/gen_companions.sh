#!/usr/bin/env bash
# تولید تصاویر پرتره و تمام‌قد رسمی شرکتی با Venice AI.
#
# اجرا:
#   bash scripts/gen_companions.sh                     # همهٔ افراد پیش‌فرض، پرتره
#   bash scripts/gen_companions.sh portrait lina sara  # نوع + شناسه‌ها
#   bash scripts/gen_companions.sh fullbody lina
#   bash scripts/gen_companions.sh --dry-run portrait lina
#   bash scripts/gen_companions.sh --check
#
# خروجی خام داخل static/lounge/raw/ ذخیره می‌شود که در .gitignore ثبت است.
#
# دامنهٔ محتوا: فقط تصویر حرفه‌ای و پوشیده (پرترهٔ اداری/تمام‌قد اداری).
# درخواست برهنه، نیمه‌برهنه یا جنسی رد می‌شود؛ این محدودیت قابل دور زدن نیست.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT_DIR="${OUT_DIR:-$ROOT/static/lounge/raw}"
LOG_FILE="$OUT_DIR/manifest.jsonl"
API_BASE="${VENICE_API_BASE:-https://api.venice.ai/api/v1}"
MODEL="${VENICE_IMAGE_MODEL:-flux-dev}"
WIDTH="${WIDTH:-768}"
HEIGHT="${HEIGHT:-1024}"
RETRIES="${RETRIES:-2}"
TIMEOUT="${TIMEOUT:-180}"

DRY_RUN=0
CHECK_ONLY=0
KIND="portrait"
PEOPLE=()

# هر واژه‌ای که به محتوای جنسی اشاره کند، کل اجرا را متوقف می‌کند.
BLOCKED_TERMS="nude|naked|topless|lingerie|underwear|undressed|nsfw|explicit|erotic|sensual|seductive|boudoir|porn|fetish|cleavage|buttock|genital|nipple|برهنه|لخت|نیمه‌برهنه|جنسی|شهوانی|زیرپوش"

die() { printf '[fail] %s\n' "$*" >&2; exit 1; }
info() { printf '[info] %s\n' "$*"; }
ok() { printf '[ ok ] %s\n' "$*"; }
warn() { printf '[warn] %s\n' "$*" >&2; }

usage() {
  sed -n '2,16p' "$0" | sed 's/^# \{0,1\}//'
}

guard_prompt() {
  local prompt="$1"
  if printf '%s' "$prompt" | grep -Eiq "$BLOCKED_TERMS"; then
    die "پرامپت شامل واژهٔ غیرمجاز است؛ این اسکریپت فقط تصویر رسمی و پوشیده تولید می‌کند."
  fi
}

check_key() {
  if [[ -z "${VENICE_API_KEY:-}" ]]; then
    if [[ $DRY_RUN -eq 1 ]]; then
      warn "VENICE_API_KEY تنظیم نشده؛ فقط پیش‌نمایش (dry-run) اجرا می‌شود."
      return 0
    fi
    die "VENICE_API_KEY تنظیم نشده؛ source ~/.office_env را اجرا کن."
  fi
  info "VENICE_API_KEY موجود است (طول ${#VENICE_API_KEY})"
  if [[ $CHECK_ONLY -eq 1 ]]; then
    local code
    code="$(curl -sS -o /dev/null -m 30 -w '%{http_code}' \
      -H "Authorization: Bearer $VENICE_API_KEY" "$API_BASE/models" || true)"
    info "GET $API_BASE/models → $code"
    [[ "$code" == "200" ]] || warn "پاسخ ۲۰۰ نبود؛ کلید یا دسترسی را بررسی کن."
  fi
}

prompt_for() {
  local kind="$1" person="$2"
  case "$kind" in
    portrait)
      printf '%s' "Professional corporate studio portrait of an adult woman, ${person}, modest formal business attire (blazer, closed collar), calm confident expression, neutral light-grey studio background, soft three-point lighting, sharp focus on face, photorealistic, 85mm lens, no text, no logo"
      ;;
    fullbody)
      printf '%s' "Full-body corporate photograph of an adult woman, ${person}, modest formal business suit with trousers, standing straight, hands relaxed at sides, plain light-grey studio backdrop, even soft lighting, photorealistic, full figure visible from head to shoes, no text, no logo"
      ;;
    wardrobe)
      printf '%s' "Flat-lay product photograph of formal office clothing (blazer, shirt, trousers) on a mannequin torso in a studio, neutral background, catalogue style, even lighting, no person, no text, no logo"
      ;;
    *)
      die "نوع نامعتبر: $kind (مجاز: portrait, fullbody, wardrobe)"
      ;;
  esac
}

LOOKS=(
  "with warm brown eyes and dark hair tied back"
  "with green eyes and shoulder-length auburn hair"
  "with hazel eyes and short black hair"
  "with brown eyes and long braided dark hair"
  "with grey eyes and wavy chestnut hair"
  "with dark eyes and straight black hair parted to the side"
)

slugify() {
  printf '%s' "$1" | tr '[:upper:]' '[:lower:]' | tr -cs 'a-z0-9' '-' | sed 's/^-//;s/-$//'
}

request_image() {
  local prompt="$1" target="$2"
  local payload
  payload="$(python3 - "$prompt" "$WIDTH" "$HEIGHT" "$MODEL" <<'PY'
import json, sys
prompt, width, height, model = sys.argv[1:5]
print(json.dumps({
    "model": model,
    "prompt": prompt,
    "width": int(width),
    "height": int(height),
    "format": "webp",
    "safe_mode": True,
    "hide_watermark": False,
}, ensure_ascii=False))
PY
)"
  if [[ $DRY_RUN -eq 1 ]]; then
    info "DRY-RUN payload: $payload"
    return 0
  fi

  local attempt=0 code body
  while (( attempt <= RETRIES )); do
    attempt=$((attempt + 1))
    body="$(mktemp)"
    code="$(curl -sS -f -m "$TIMEOUT" -o "$body" -w '%{http_code}' \
      -X POST "$API_BASE/image/generate" \
      -H "Authorization: Bearer $VENICE_API_KEY" \
      -H "Content-Type: application/json" \
      -d "$payload" || true)"
    if [[ "$code" == "200" ]]; then
      python3 - "$body" "$target" <<'PY'
import base64, json, sys
src, target = sys.argv[1:3]
raw = open(src, "rb").read()
try:
    data = json.loads(raw)
except json.JSONDecodeError:
    open(target, "wb").write(raw)
else:
    images = data.get("images") or []
    if not images:
        raise SystemExit("پاسخ Venice تصویری نداشت")
    blob = images[0]
    open(target, "wb").write(base64.b64decode(blob))
PY
      rm -f "$body"
      return 0
    fi
    warn "تلاش $attempt ناموفق (HTTP $code)"
    if [[ "$code" == "401" || "$code" == "403" ]]; then
      rm -f "$body"
      die "کلید Venice رد شد (HTTP $code)."
    fi
    if [[ "$code" == "429" ]]; then
      sleep $(( attempt * 5 ))
    fi
    rm -f "$body"
  done
  return 1
}

main() {
  local positional=()
  while (( $# )); do
    case "$1" in
      -h|--help) usage; exit 0 ;;
      --dry-run) DRY_RUN=1 ;;
      --check) CHECK_ONLY=1 ;;
      --out) OUT_DIR="${2:?مسیر خروجی لازم است}"; shift ;;
      portrait|fullbody|wardrobe) KIND="$1" ;;
      *) positional+=("$1") ;;
    esac
    shift
  done

  if (( ${#positional[@]} )); then
    PEOPLE=("${positional[@]}")
  else
    PEOPLE=(lina sara nazanin marya hadisa zahra)
  fi

  mkdir -p "$OUT_DIR"
  check_key

  local index=0 total=${#PEOPLE[@]}
  for person in "${PEOPLE[@]}"; do
    index=$((index + 1))
    local look index_look slug prompt target
    look="${LOOKS[$(( (index - 1) % ${#LOOKS[@]} ))]}"
    index_look="$person $look"
    slug="$(slugify "$person")"
    [[ -n "$slug" ]] || die "شناسهٔ نامعتبر: $person"
    prompt="$(prompt_for "$KIND" "$index_look")"
    guard_prompt "$prompt"
    target="$OUT_DIR/${KIND}-${slug}.webp"

    info "[$index/$total] $KIND → $(basename "$target")"
    if [[ $DRY_RUN -eq 1 ]]; then
      info "prompt: $prompt"
      continue
    fi
    if request_image "$prompt" "$target"; then
      ok "ساخته شد: $(basename "$target") ($(wc -c < "$target") بایت)"
      python3 - "$LOG_FILE" "$target" "$KIND" "$person" "$prompt" "$MODEL" <<'PY'
import json, sys, time
path, target, kind, person, prompt, model = sys.argv[1:7]
entry = {
    "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    "file": target,
    "kind": kind,
    "person": person,
    "model": model,
    "prompt": prompt,
}
with open(path, "a", encoding="utf-8") as handle:
    handle.write(json.dumps(entry, ensure_ascii=False) + "\n")
PY
    else
      warn "ساخت تصویر ناموفق بود: $person"
    fi
  done

  if [[ $DRY_RUN -eq 0 ]]; then
    ok "خروجی در $OUT_DIR (این پوشه در .gitignore است)"
  fi
}

main "$@"
