# اجرای پروژه از روی گوشی با Termux — مرحله به مرحله

این راهنما همان دستورهایی است که خواسته بودی، این‌بار به‌صورت اسکریپت‌های
تکرارپذیر داخل `scripts/termux/`. هیچ قابلیتی حذف نشده؛ فقط تایپوها و
ناامنی‌ها اصلاح شده‌اند (فهرست پایین).

قاعدهٔ کلی: گوشی فقط کلاینت است. کلیدها در `~/.office_env` می‌مانند،
بهینه‌سازی دارایی‌ها در GitHub Actions انجام می‌شود، و کارهای طولانی
(ویدیو، دستهٔ تصاویر، ffmpeg) در صف worker می‌روند نه در هندلر درخواست.

## فهرست مراحل

| مرحله | اسکریپت | کار |
| --- | --- | --- |
| ۰۰ | `00-bootstrap.sh` | `pkg update/upgrade`، نصب بسته‌ها، `termux-setup-storage`، `termux-wake-lock` |
| ۰۱ | `01-proot-ubuntu.sh` | `proot-distro install ubuntu` + `apt install python3 python3-venv git ffmpeg build-essential` |
| ۰۲ | `02-app-setup.sh` | ساخت `.venv`، نصب `requirements.txt` (یا `--dev`)، بررسی import |
| ۰۳ | `03-run-dev.sh` | `uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload` |
| ۰۴ | `04-secrets.sh` | ساخت `~/.office_env` با `chmod 600`، بدون چاپ مقدار |
| ۰۵ | `05-android-tweaks.sh` | `adb shell settings put global settings_enable_monitor_phantom_procs false` + whitelist باتری |
| ۰۶ | `06-blender-mpfb.sh` | نصب Blender و افزونهٔ MPFB2 (داخل پرووت) |
| ۰۷ | `07-gltf.sh` | `npm i -g @gltf-transform/cli` و `optimize`/`etc1s` |
| ۰۸ | `08-assets-venice.sh` | تولید پورتريه/فول‌بادی با Venice |
| ۰۹ | `09-push.sh` | `gh auth login`، `git config`، کامیت و پوش |

نمای کلی وضعیت: `bash scripts/termux/setup.sh`
اجرای چند مرحله: `bash scripts/termux/setup.sh 00 02 04 03`

## مرحلهٔ ۰۰ — پایهٔ Termux

```bash
pkg update && pkg upgrade -y
pkg install git python ffmpeg sqlite nodejs-lts openssh jq termux-api proot-distro gh curl
termux-setup-storage
termux-wake-lock
```

اسکریپت همین کار را می‌کند و بسته‌های نصب‌شده را دوباره نصب نمی‌کند:

```bash
bash scripts/termux/00-bootstrap.sh
```

`termux-setup-storage` یک پنجرهٔ اندروید باز می‌کند؛ باید «Allow» را بزنی.
بدون این اجازه، آپلود فایل از حافظهٔ گوشی کار نمی‌کند.

## مرحلهٔ ۰۱ — Ubuntu داخل proot

```bash
proot-distro install ubuntu
proot-distro login ubuntu
apt update && apt install -y python3 python3-venv git ffmpeg build-essential
```

نسخهٔ خودکار:

```bash
bash scripts/termux/01-proot-ubuntu.sh
```

دلیل وجود این لایه: Blender روی Termux بومی نصب نمی‌شود؛ داخل Ubuntu پرووت
نصب می‌شود. خود اپ نیازی به پرووت ندارد و روی Termux هم اجرا می‌شود
(`python` و `ffmpeg` در Termux موجودند).

## مرحلهٔ ۰۲ — محیط پایتون

```bash
cd ~/office-rahmatullah
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

یا:

```bash
bash scripts/termux/02-app-setup.sh          # فقط اجرا
bash scripts/termux/02-app-setup.sh --dev    # + pytest و اجرای تست‌ها
```

بررسی سلامت:

```bash
.venv/bin/python -c "import app.main; print('ok')"
```

## مرحلهٔ ۰۳ — اجرای سرور

```bash
source ~/.office_env
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

یا `bash scripts/termux/03-run-dev.sh`. برای دسترسی از لپ‌تاپ در همان وای‌فای:

```bash
OFFICE_HOST=0.0.0.0 bash scripts/termux/03-run-dev.sh
```

سپس در مرورگر گوشی: `http://127.0.0.1:8000`

## مرحلهٔ ۰۴ — کلیدها

```bash
cat > ~/.office_env <<'EOF'
export GROQ_API_KEY=...
export VENICE_API_KEY=...
export GEMINI_API_KEY=...
export OPENROUTER_API_KEY=...
EOF
chmod 600 ~/.office_env
source ~/.office_env
echo ${#VENICE_API_KEY}     # فقط طول را چاپ می‌کند، نه مقدار
```

نسخهٔ امن‌تر (مقدار در تاریخچهٔ شل ذخیره نمی‌شود):

```bash
bash scripts/termux/04-secrets.sh
bash scripts/termux/04-secrets.sh --check
```

`DATABASE_URL` لازم نیست؛ این پروژه SQLite خودش را در `data/office.db`
می‌سازد. اگر مسیر دیگری می‌خواهی: `OFFICE_DATA_DIR=/path bash ...`.

## مرحلهٔ ۰۵ — تنظیمات اندروید

```bash
pkg install android-tools
adb pair <IP:PORT>
adb connect <IP:PORT>
adb shell settings put global settings_enable_monitor_phantom_procs false
adb shell cmd deviceidle whitelist +com.termux
```

یا `bash scripts/termux/05-android-tweaks.sh`. اگر ADB نداری، اسکریپت فقط
راهنمای دستی چاپ می‌کند. برای بازگشت: مقدار را `true` کن.

## مرحلهٔ ۰۶ — Blender و MPFB2

```bash
proot-distro login ubuntu
apt install -y blender
blender -b --python-expr "import bpy; bpy.ops.preferences.addon_install(filepath='/root/mpfb2.zip')"
```

اسکریپت، آخرین zip افزونه را از GitHub می‌گیرد، نصب و فعال می‌کند و
`save_userpref` می‌زند:

```bash
proot-distro login ubuntu -- bash -lc \
  'cd ~/office-rahmatullah && bash scripts/termux/06-blender-mpfb.sh'
```

اگر آدرس zip را خودت داری: `MPFB_ZIP=/root/mpfb2.zip bash ...`

## مرحلهٔ ۰۷ — بهینه‌سازی مدل

```bash
npm i -g @gltf-transform/cli
gltf-transform optimize raw.glb out.glb \
  --texture-compress webp --texture-size 1024 \
  --simplify-ratio 0.6 --simplify-error 0.01
gltf-transform etc1s out.glb out-ktx.glb
```

اسکریپت ردهٔ بافت را بررسی می‌کند (§22.4: 512/1024/2048) و اگر `toktx`
نبود، مرحلهٔ KTX2 را رد می‌کند:

```bash
bash scripts/termux/07-gltf.sh install
bash scripts/termux/07-gltf.sh optimize raw.glb out.glb 1024
bash scripts/termux/07-gltf.sh ktx out.glb out-ktx.glb
```

روی گوشی مدل‌های سنگین را بهینه نکن؛ از workflow `assets` استفاده کن
(`Actions → assets → Run workflow` با مسیر فایل). آن‌جا بستهٔ KTX2 هم
قابل نصب است.

## مرحلهٔ ۰۸ — تصاویر

```bash
curl -s https://api.venice.ai/api/v1/image/generate \
  -H "Authorization: Bearer $VENICE_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"model":"flux-dev","prompt":"photorealistic studio portrait of an adult woman, modest business attire, neutral background","width":768,"height":1024,"format":"webp"}' \
  -o static/lounge/raw/portrait.json
```

اسکریپت همین کار را برای چند شناسه و چند نوع انجام می‌دهد و base64 را به
`.webp` تبدیل می‌کند:

```bash
bash scripts/termux/08-assets-venice.sh lina sara nazanin
bash scripts/termux/08-assets-venice.sh lina fullbody wardrobe
```

نوع `nude` وجود ندارد و اسکریپت آن را صریحاً رد می‌کند: تولید تصویر برهنه
یا جنسی انجام نمی‌شود. انواع مجاز: `portrait`، `fullbody`، `wardrobe`
(پیش‌نمایش لباس روی مانکن، بدون شخص).

مسیر کوتاه‌تر با اسکریپت اختصاصی (پرتره و تمام‌قد رسمی شرکتی):

```bash
bash scripts/gen_companions.sh --check            # فقط بررسی کلید
bash scripts/gen_companions.sh --dry-run portrait lina
bash scripts/gen_companions.sh portrait lina sara
bash scripts/gen_companions.sh fullbody lina
bash scripts/gen_companions.sh --provider pollinations portrait lina   # رایگان، بدون کلید
```

اگر کیف پول Venice خالی باشد پاسخ `402` می‌آید و اسکریپت با پیام روشن متوقف می‌شود؛
در آن حالت `--provider pollinations` تصویر رایگان می‌سازد (سهمیهٔ رایگان:
یک تصویر هر ۴۵ ثانیه برای هر شبکه، پس اسکریپت خودش فاصله را رعایت می‌کند).

خروجی در `static/lounge/raw/` می‌رود (در `.gitignore`) و یک فایل
`manifest.jsonl` کنارش ساخته می‌شود. درخواست‌های حاوی واژه‌های غیرمجاز
پیش از ارسال رد می‌شوند.

## مرحلهٔ ۰۹ — پوش

```bash
pkg install gh
gh auth login
git config --global user.name "rahmatullah"
git config --global user.email "you@example.com"
git push origin main
```

`git config` را فقط اگر عمداً می‌خواهی عوض کن؛ ایمیل باید یک ایمیل واقعی
GitHub باشد، نه متن نمونه. اسکریپت، نام/ایمیل را فقط داخل مخزن تنظیم
می‌کند و برای پوش روی main تأیید صریح می‌گیرد:

```bash
bash scripts/termux/09-push.sh --login
bash scripts/termux/09-push.sh -m "fix: ..."            # شاخهٔ فعلی
bash scripts/termux/09-push.sh -m "fix: ..." --main     # صریحاً main
```

## کارهایی که دیگر دستی لازم نیست

بخش ۲۲ (Cloud-First) داخل خود پروژه پیاده شده است:

| کار | جای انجام | چطور |
| --- | --- | --- |
| بهینه‌سازی glTF (webp، ۱۰۲۴) | GitHub Actions | `Actions → assets → Run workflow` با مسیر فایل |
| تصویر دسته‌ای | صف کارگر سرور | `POST /api/images/batch` سپس `GET /api/images/jobs/{id}` |
| ویدیو و FFmpeg | صف کارگر سرور | `POST /api/videos` (202) و چک‌پوینت مرحله‌ای |
| سیاست رندر موبایل | خود مرورگر | `static/render-policy.js`؛ S22 = ۳۰ فریم، بافت ۱۰۲۴، `min(dpr,2)` |
| نگه‌داشتن سرویس بیدار | Actions | `heartbeat.yml` هر ۱۰ دقیقه (نیازمند `OFFICE_URL`) |

یعنی روی گوشی فقط `00-bootstrap`، `02-app-setup`، `04-secrets` و
`03-run-dev` لازم است؛ بقیه مراحل برای حالت آفلاین/پروت یا تولید دارایی است.

## تفاوت‌ها با دستورهای خام

| دستور خام | تغییر | دلیل |
| --- | --- | --- |
| `pkg install ... .nodejs-lts ...` | `nodejs-lts` | نقطهٔ ابتدای نام بسته، تایپو است و نصب را می‌شکند |
| `cat > ~/.office_env <<EOF ... xxxxx` | ورودی مخفی + `chmod 600` | مقدار نمونه با `source` واقعاً به‌عنوان کلید استفاده می‌شد |
| `export GROQ_API_KEY=xxxxx` | فقط اگر خالی باشد پرسیده می‌شود | جلوگیری از بازنویسی اشتباهی کلید سالم |
| `gltf-transform optimize ... --simplify false` | آرگومان در آرایه | در bash، `--simplify false` بدون نقل‌قول درست منتقل می‌شود |
| `blender ... addon_install` بدون enable | `addon_enable` + `save_userpref` | نصب بدون فعال‌سازی، افزونه را در دسترس نمی‌گذارد |
| `push` مستقیم به main | تأیید صریح `--main` | جلوگیری از پوش ناخواسته |
| `gen_companions.sh nude` | حذف | تولید تصویر برهنه انجام نمی‌شود |

## عیب‌یابی

- **`ModuleNotFoundError: dotenv`** → `bash scripts/termux/02-app-setup.sh`
- **سرور بالا نمی‌آید** → `cat data/logs/stages.log`؛ اگر پورت اشغال است `PORT=8010 bash scripts/termux/03-run-dev.sh`
- **گوشی سرویس را می‌کشد** → مرحلهٔ ۰۵ و `termux-wake-lock`
- **`sqlite3.OperationalError: database is locked`** → فقط یک نمونه از سرور را اجرا کن
- **۴۲۹ از Groq** → زنجیره خودکار به Venice/Gemini/OpenRouter/Pollinations می‌رود؛ کلید دوم را در `GROQ_API_KEY=key1,key2` بگذار
