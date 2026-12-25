#!/usr/bin/env bash
# تولید تصاویر پرتره و تمام‌قد رسمی شرکتی.
#
# اجرا:
#   bash scripts/gen_companions.sh                       # همهٔ افراد، پرتره
#   bash scripts/gen_companions.sh portrait lina sara    # نوع + شناسه‌ها
#   bash scripts/gen_companions.sh fullbody lina
#   bash scripts/gen_companions.sh --dry-run portrait lina
#   bash scripts/gen_companions.sh --check               # بررسی کلید و اعتبار Venice
#   bash scripts/gen_companions.sh --provider pollinations portrait lina   # رایگان، بدون کلید
#
# خروجی خام داخل static/lounge/raw/ ذخیره می‌شود که در .gitignore ثبت است.
#
# دامنهٔ محتوا: فقط تصویر حرفه‌ای و پوشیده (پرترهٔ اداری/تمام‌قد اداری).
# درخواست برهنه، نیمه‌برهنه یا جنسی رد می‌شود؛ این محدودیت قابل دور زدن نیست.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT_DIR="${OUT_DIR:-$ROOT/static/lounge/raw}"
API_BASE="${VENICE_API_BASE:-https://api.venice.ai/api/v1}"
POLLINATIONS="${POLLINATIONS_IMAGE_ENDPOINT:-https://image.pollinations.ai/prompt}"
MODEL="${VENICE_IMAGE_MODEL:-flux-2-pro}"
PROVIDER="${PROVIDER:-venice}"
WIDTH="${WIDTH:-768}"
HEIGHT="${HEIGHT:-1024}"
RETRIES="${RETRIES:-2}"
TIMEOUT="${TIMEOUT:-180}"
POLL_INTERVAL="${POLLINATIONS_MIN_INTERVAL:-46}"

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

usage() { sed -n '2,16p' "$0" | sed 's/^# \{0,1\}//'; }

guard_prompt() {
  if printf '%s' "$1" | grep -Eiq "$BLOCKED_TERMS"; then
    die "پرامپت شامل واژهٔ غیرمجاز است؛ این اسکریپت فقط تصویر رسمی و پوشیده تولید می‌کند."
  fi
}

check_key() {
  if [[ "$PROVIDER" == "pollinations" ]]; then
    info "سرویس Pollinations انتخاب شده؛ کلید لازم نیست."
    return 0
  fi
  if [[ -z "${VENICE_API_KEY:-}" ]]; then
    if [[ $DRY_RUN -eq 1 ]]; then
      warn "VENICE_API_KEY تنظیم نشده؛ فقط پیش‌نمایش (dry-run) اجرا می‌شود."
      return 0
    fi
    die "VENICE_API_KEY تنظیم نشده؛ source ~/.office_env را اجرا کن یا --provider pollinations بزن."
  fi
  info "VENICE_API_KEY موجود است (طول ${#VENICE_API_KEY})"
  local code body
  body="$(mktemp)"
  code="$(curl -sS -o "$body" -m 40 -w '%{http_code}' \
    -H "Authorization: Bearer $VENICE_API_KEY" "$API_BASE/api_keys/rate_limits" || true)"
  info "بررسی اعتبار Venice → HTTP $code"
  if [[ "$code" != "200" ]]; then
    warn "پاسخ ۲۰۰ نبود؛ کلید یا دسترسی را بررسی کن."
    rm -f "$body"
    return 0
  fi
  python3 - "$body" <<'PYCODE'
import json, sys
data = json.load(open(sys.argv[1])).get("data") or {}
balances = data.get("balances") or {}
allowed = data.get("accessPermitted")
print(f"[info] tier={data.get('apiTier', {}).get('id')} accessPermitted={allowed} balances={balances}")
if allowed is False:
    print("[warn] کلید معتبر است ولی اعتبار حساب صفر است؛ درخواست تولید با ۴۰۲ رد می‌شود.")
    print("[warn] اعتبار شارژ کن یا با --provider pollinations تصویر رایگان بساز.")
PYCODE
  rm -f "$body"
  if [[ $CHECK_ONLY -eq 1 ]]; then
    info "بررسی تمام شد."
    exit 0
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
  "in her early thirties with warm brown eyes and dark hair tied back"
  "in her late twenties with green eyes and shoulder-length auburn hair"
  "in her forties with hazel eyes, thin-framed glasses and short black hair"
  "in her mid thirties with brown eyes, long braided dark hair and a navy blazer"
  "in her early forties with a modest dark headscarf and calm expression"
  "in her thirties with a modest charcoal headscarf, dark eyes and a grey suit jacket"
  "in her late thirties with grey eyes, wavy chestnut hair and a light blue blouse"
  "in her twenties with dark eyes and straight black hair parted to the side"
)

slugify() { printf '%s' "$1" | tr '[:upper:]' '[:lower:]' | tr -cs 'a-z0-9' '-' | sed 's/^-//;s/-$//'; }

venice_payload() {
  local prompt="$1"
  python3 - "$prompt" "$WIDTH" "$HEIGHT" "$MODEL" <<'PYCODE'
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
PYCODE
}

# پاسخ را ذخیره می‌کند و پسوند واقعی فایل را برمی‌گرداند.
save_image() {
  local body="$1" target="$2"
  python3 - "$body" "$target" <<'PYCODE'
import base64, json, os, sys
src, target = sys.argv[1:3]
raw = open(src, "rb").read()
try:
    data = json.loads(raw)
except (json.JSONDecodeError, UnicodeDecodeError):
    blob = raw
else:
    images = data.get("images") or []
    if not images:
        raise SystemExit("پاسخ سرویس تصویری نداشت")
    blob = base64.b64decode(images[0])

if blob.startswith(b"\x89PNG"):
    ext = ".png"
elif blob[:4] == b"RIFF" and blob[8:12] == b"WEBP":
    ext = ".webp"
elif blob[:3] == b"\xff\xd8\xff":
    ext = ".jpg"
else:
    ext = os.path.splitext(target)[1] or ".img"

final = os.path.splitext(target)[0] + ext
with open(final, "wb") as handle:
    handle.write(blob)
print(final)
PYCODE
}

fetch_venice() {
  local prompt="$1" target="$2" attempt=0 code body produced
  local payload
  payload="$(venice_payload "$prompt")"
  while (( attempt <= RETRIES )); do
    attempt=$((attempt + 1))
    body="$(mktemp)"
    code="$(curl -sS -m "$TIMEOUT" -o "$body" -w '%{http_code}' \
      -X POST "$API_BASE/image/generate" \
      -H "Authorization: Bearer $VENICE_API_KEY" \
      -H "Content-Type: application/json" \
      -d "$payload" || true)"
    case "$code" in
      200)
        produced="$(save_image "$body" "$target")"
        rm -f "$body"
        ok "ساخته شد: $(basename "$produced") ($(wc -c < "$produced") بایت)"
        printf '%s\n' "$produced"
        return 0
        ;;
      402)
        rm -f "$body"
        warn "Venice کد ۴۰۲ داد: کیف پول خالی است."
        warn "اعتبار Venice را شارژ کن یا با --provider pollinations تصویر رایگان بساز."
        return 3
        ;;
      401|403)
        rm -f "$body"
        warn "کلید Venice رد شد (HTTP $code)."
        return 4
        ;;
    esac
    warn "تلاش $attempt ناموفق (HTTP $code)"
    rm -f "$body"
    if [[ "$code" == "429" ]]; then sleep $((attempt * 5)); fi
  done
  return 1
}

fetch_pollinations() {
  local prompt="$1" target="$2" body produced code attempt=0
  local url
  url="$(python3 - "$POLLINATIONS" "$prompt" "$WIDTH" "$HEIGHT" "$target" <<'PYCODE'
import sys, urllib.parse, zlib
endpoint, prompt, width, height, target = sys.argv[1:6]
seed = zlib.crc32(target.encode()) % 1_000_000
print(
    f"{endpoint.rstrip('/')}/{urllib.parse.quote(prompt)}"
    f"?width={width}&height={height}&nologo=true&model=flux&safe=true&seed={seed}"
)
PYCODE
)"
  while (( attempt <= RETRIES )); do
    attempt=$((attempt + 1))
    body="$(mktemp)"
    code="$(curl -sS -m "$TIMEOUT" -o "$body" -w '%{http_code}' "$url" || true)"
    if [[ "$code" == "200" ]]; then
      produced="$(save_image "$body" "$target")"
      rm -f "$body"
      ok "ساخته شد (Pollinations): $(basename "$produced") ($(wc -c < "$produced") بایت)"
      printf '%s\n' "$produced"
      return 0
    fi
    if [[ "$code" == "402" ]]; then
      warn "سهمیهٔ رایگان Pollinations پر است؛ $POLL_INTERVAL ثانیه صبر می‌کنم."
      rm -f "$body"
      sleep "$POLL_INTERVAL"
      continue
    fi
    warn "Pollinations کد $code داد."
    rm -f "$body"
    sleep 5
  done
  return 1
}

request_image() {
  local prompt="$1" target="$2"
  if [[ $DRY_RUN -eq 1 ]]; then
    info "prompt: $prompt"
    return 0
  fi
  if [[ "$PROVIDER" == "pollinations" ]]; then
    fetch_pollinations "$prompt" "$target" | tail -n 1
  else
    fetch_venice "$prompt" "$target" | tail -n 1
  fi
}

log_manifest() {
  local produced="$1" kind="$2" person="$3" prompt="$4" provider="$5"
  python3 - "$OUT_DIR/manifest.jsonl" "$produced" "$kind" "$person" "$prompt" "$MODEL" "$provider" <<'PYCODE'
import json, sys, time
path, produced, kind, person, prompt, model, provider = sys.argv[1:8]
entry = {
    "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    "file": produced,
    "kind": kind,
    "person": person,
    "provider": provider,
    "model": model,
    "prompt": prompt,
}
with open(path, "a", encoding="utf-8") as handle:
    handle.write(json.dumps(entry, ensure_ascii=False) + "\n")
PYCODE
}

main() {
  local positional=()
  while (( $# )); do
    case "$1" in
      -h|--help) usage; exit 0 ;;
      --dry-run) DRY_RUN=1 ;;
      --check) CHECK_ONLY=1 ;;
      --provider) PROVIDER="${2:?نام سرویس لازم است}"; shift ;;
      --out) OUT_DIR="${2:?مسیر خروجی لازم است}"; shift ;;
      portrait|fullbody|wardrobe) KIND="$1" ;;
      *) positional+=("$1") ;;
    esac
    shift
  done

  case "$PROVIDER" in
    venice|pollinations) ;;
    *) die "سرویس نامعتبر: $PROVIDER (مجاز: venice, pollinations)" ;;
  esac

  if (( ${#positional[@]} )); then
    PEOPLE=("${positional[@]}")
  else
    PEOPLE=(lina sara nazanin marya hadisa zahra)
  fi

  mkdir -p "$OUT_DIR"
  check_key

  local index=0 person look prompt target produced status failures=0
  for person in "${PEOPLE[@]}"; do
    index=$((index + 1))
    look="${LOOKS[$(( (index - 1) % ${#LOOKS[@]} ))]}"
    prompt="$(prompt_for "$KIND" "$person $look")"
    guard_prompt "$prompt"
    target="$OUT_DIR/${KIND}-$(slugify "$person")"
    [[ -n "$(slugify "$person")" ]] || die "شناسهٔ نامعتبر: $person"

    info "[$index/${#PEOPLE[@]}] $KIND → $(basename "$target")"
    if [[ $DRY_RUN -eq 1 ]]; then
      info "prompt: $prompt"
      continue
    fi
    if [[ "$PROVIDER" == "pollinations" && $index -gt 1 ]]; then
      info "فاصلهٔ سهمیهٔ رایگان: $POLL_INTERVAL ثانیه صبر..."
      sleep "$POLL_INTERVAL"
    fi
    status=0
    produced="$(request_image "$prompt" "$target" | tail -n 1)" || status=$?
    if [[ $status -eq 0 && -n "$produced" ]]; then
      log_manifest "$produced" "$KIND" "$person" "$prompt" "$PROVIDER"
      continue
    fi
    if [[ $status -eq 3 || $status -eq 4 ]]; then
      die "تولید متوقف شد؛ اعتبار یا کلید سرویس را درست کن."
    fi
    warn "ساخت تصویر ناموفق بود: $person"
    failures=$((failures + 1))
  done

  if [[ $DRY_RUN -eq 0 ]]; then
    if (( failures > 0 )); then
      die "$failures تصویر ساخته نشد."
    fi
    ok "خروجی در $OUT_DIR (این پوشه در .gitignore است)"
  fi
}

main "$@"
