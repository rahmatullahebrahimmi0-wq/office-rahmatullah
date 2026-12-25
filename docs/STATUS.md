# وضعیت قابلیت‌ها — گزارش صادقانه

قاعدهٔ §22.6 و §22.7: هر قابلیت یکی از چهار برچسب را می‌گیرد و تا وقتی
شواهد کافی نیست، برچسب خوش‌بینانه نمی‌دهیم.

- **REAL** — کد در مخزن هست، تست یا اجرای واقعی دارد.
- **PARTIAL** — کد هست ولی همهٔ مسیرها در این محیط آزمایش نشده‌اند.
- **DISABLED** — عمداً خاموش است یا تولید نمی‌شود.
- **WAITING** — نیازمند منبع بیرونی (سخت‌افزار، کلید، سرویس) است.

آخرین به‌روزرسانی: کامیت جاری روی `main`.

## هستهٔ اپ

| قابلیت | وضعیت | شاهد |
| --- | --- | --- |
| چت مدیر و کارمندان | REAL | `tests/test_api.py`، اجرای زنده روی Groq |
| زنجیرهٔ Failover چهار کلید | REAL | `tests/test_llm_failover.py`، تست زنده: کلید خراب → کلید سالم |
| Fallback مدل‌ها داخل Groq | REAL | اجرای زنده: پاسخ خالی `llama-3.3-70b` → `gpt-oss-120b` |
| Venice/Gemini/OpenRouter | PARTIAL | کد و تست mock هست؛ کلید واقعی در این محیط نبود |
| خلاصهٔ گفتگوی طولانی | REAL | `tests/test_history.py`، تست زنده: یادآوری `PRJ-4471` بعد از حذف پنجرهٔ خام |
| Stream و صدای زنده | REAL | `tests/test_api.py`، `stream()` زنده |
| تصاویر (Cloudflare/Pollinations) | REAL | `tests/test_images.py` |
| ویدیو و صف worker | REAL | `tests/test_api.py::test_background_task_and_video_survive_phone_disconnection` |

## زنجیرهٔ Termux

| قابلیت | وضعیت | شاهد |
| --- | --- | --- |
| اسکریپت‌های مرحله‌ای ۰۰–۰۹ | REAL | `bash -n` روی همه، اجرا در لینوکس برای مراحل ۰۲/۰۷/۰۹ |
| اجرای واقعی روی Termux | PARTIAL | این محیط اندروید نیست؛ منطق تست شده، دستگاه تست نشده |
| `05-android-tweaks` (ADB) | PARTIAL | بدون گوشی مجاز ADB فقط راهنما چاپ می‌کند |
| `06-blender-mpfb` | PARTIAL | نصب Blender/افزونه منطق دارد؛ در این محیط Blender اجرا نشد |
| `07-gltf` optimize | REAL | نصب و اجرای `gltf-transform` روی فایل نمونه در همین محیط |
| KTX2 (`etc1s`) | WAITING | نیازمند `toktx` از KTX-Software |
| `08-assets-venice` تصویر | REAL | کلید Venice معتبر (۱۴۸ مدل متنی، ۵۵ مدل تصویری) و در برنامه فعال؛ ولی اعتبار حساب صفر است و پاسخ ۴۰۲ می‌آید |
| زنجیرهٔ مدل Venice در چت | REAL | مدل ناموجود → مدل جایگزین بعدی؛ ۴۲۹/۴۰۲ → تعویض فوری ارائه‌دهنده (`tests/test_llm_failover.py`) |
| اجرای تصویر دسته‌ای بدون گوشی | REAL | صف سمت سرور؛ فایل‌ها در `data/workspace/images/<job>/` |
| `scripts/gen_companions.sh` (SFW) | REAL | با `--provider pollinations` تصویر واقعی ساخته شد؛ `--provider venice` نیازمند اعتبار |
| ارائه‌دهندهٔ تصویر Venice در برنامه | REAL | `app/images.py`: venice → cloudflare → pollinations؛ تست `tests/test_images_venice.py` |
| اعتبار کیف پول Venice | WAITING | کلید معتبر است ولی `accessPermitted=false` و `balances=0`؛ هر تولید ۴۰۲ می‌شود |
| تصویر برهنه/جنسی | DISABLED | تولید نمی‌شود؛ `gen_companions.sh` صریحاً رد می‌کند |
| پوش خودکار شاخه | REAL | `09-push.sh` + CI سبز |

## §22 Cloud-first

| بند | وضعیت | توضیح |
| --- | --- | --- |
| 22.1 کلید فقط سمت سرور | REAL | `~/.office_env` با `chmod 600`؛ هیچ کلیدی در `static/` نیست |
| 22.2 بهینه‌سازی در Actions | REAL | `.github/workflows/assets.yml`: `--texture-compress webp --texture-size 1024` + بررسی خروجی |
| 22.3 سقف رزولوشن موبایل | REAL | `static/render-policy.js` + تست `tests/test_render_policy.py` |
| 22.3 نسبت پیکسل min(dpr, 2) | REAL | `clampPixelRatio` در `static/app.js` |
| 22.3 قفل ۳۰ فریم Galaxy S22 | REAL | تشخیص `SM-S901/906/908` در render-policy |
| 22.3 رندر 4K سمت سرور | WAITING | پیاده‌سازی نشده و ادعا نمی‌شود |
| 22.3 pixel-stream 4K | WAITING | نیازمند میزبان GPU |
| 22.4 سیاست بافت (۱۰۲۴ موبایل / ۲۰۴۸ دسکتاپ / ۵۱۲ LOD) | REAL | `LIMITS` در render-policy + `07-gltf.sh` + workflow |
| 22.5 صف تصویر دسته‌ای | REAL | `app/image_queue.py`، `/api/images/batch`، تست `tests/test_image_queue.py` |
| 22.5 ویدیو و FFmpeg در صف | REAL | `app/media_worker.py` + `app/video_studio.py` با چک‌پوینت مرحله‌ای |
| 22.1 ممنوعیت کلید در مرورگر | REAL | تست `tests/test_cloud_first.py` روی `static/**` |
| 22.6 heartbeat هر ۱۰ دقیقه | WAITING | workflow هست، `OFFICE_URL` تنظیم نشده |
| 22.6 برچسب uptime | PARTIAL | تا ۷ روز شاهد heartbeat، وضعیت PARTIAL می‌ماند |
| 22.7 گزارش per-feature | REAL | همین فایل |

## رده‌های رندر که واقعاً استفاده می‌شود

- WebGL سمت کلاینت با سقف framebuffer `min(dpr, 2)` و هدف ۳۰ فریم روی موبایل.
- تصاویر ثابت: فعلاً همان تصاویر تولیدشده (۷۶۸×۱۰۲۴)؛ رندر ۴K سمت سرور
  پیاده‌سازی نشده و ادعا نمی‌شود.
- Pixel-stream 4K: وجود ندارد.

## آنچه اکنون خودکار است (نیازی به اجرای دستی در Termux نیست)

- بهینه‌سازی glTF: `Actions → assets → Run workflow` با مسیر فایل؛ خروجی webp ۱۰۲۴ به‌صورت artifact.
- تولید تصاویر رسمی: `bash scripts/gen_companions.sh portrait lina` (یا `fullbody`، `wardrobe`، `--dry-run`، `--check`).
- تصویر دسته‌ای از راه API: `POST /api/images/batch` → صف کارگر با چک‌پوینت، قابل ادامه بعد از ری‌استارت.
- سیاست رندر موبایل: خودکار در مرورگر؛ Galaxy S22 روی ۳۰ فریم و بافت ۱۰۲۴ قفل می‌شود.

## چه چیزی برای REAL شدن لازم است

1. کلید Venice/Gemini/OpenRouter در `~/.office_env` → سه ردیف PARTIAL به REAL می‌رسند.
2. اجرای مراحل ۰۰–۰۶ روی گوشی واقعی + یک خط در `data/logs/stages.log` برای هر مرحله.
3. `OFFICE_URL` در Settings → Variables → Actions برای heartbeat.
4. ۷ روز اجرای پیوسته و بدون قطع heartbeat برای تغییر برچسب uptime.
