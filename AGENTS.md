# AGENTS.md

راهنمای عامل‌های هوش مصنوعی برای کار روی این مخزن.

## اجرا و تست

```bash
python -m pip install --user -r requirements-dev.txt   # requirements + pytest/pytest-asyncio
python -m pytest -q                                    # کل تست‌ها (~174 تست، چند ثانیه)
python -m pytest tests/test_llm.py -q                   # فقط یک فایل
python -m uvicorn app.main:app --port 12000             # اجرای محلی
```

- تنظیم `OFFICE_DATA_DIR` مسیر پایگاه‌داده و فایل‌های خروجی را جابه‌جا می‌کند (`data/` پیش‌فرض و در `.gitignore`).
- تست‌ها با `httpx.MockTransport` کار می‌کنند؛ هیچ درخواست شبکه‌ای واقعی لازم نیست.
- Python هدف: ۳.۱۲ در CI، ۳.۱۳ در سندباکس.

## معماری کوتاه

- `app/main.py` — FastAPI `create_app(...)`؛ همهٔ وابستگی‌ها تزریق‌شدنی‌اند (`settings`, `llm`, `store`, `composio`, `bamyan`).
- `app/llm.py` — `LLMClient` با زنجیرهٔ خودکار Groq → Venice → Gemini → OpenRouter → Pollinations. کلیدها با ویرگول جدا می‌شوند؛ ۴۲۹/سهمیه کلید را در `_cooldowns` (قفل‌دار) می‌خواباند و بلافاصله کلید بعدی اجرا می‌شود.
- `app/employees.py` — مدیر و کارمندان؛ همهٔ پرامپت‌ها از `PERSIAN_STYLE_GUIDE` و `CONVERSATION_MEMORY_GUIDE` ساخته می‌شوند، پس لحن را یک‌جا تغییر بده.
- `app/history.py` — `build_chat_messages()` خلاصهٔ چرخشی گفتگو را می‌سازد/بازاستفاده می‌کند و جدیدترین پیام‌ها را می‌فرستد. خلاصه در جدول `conversation_summaries` ذخیره می‌شود.
- `app/store.py` — SQLite. یک connection بین تردهای API و worker مشترک است، بنابراین همهٔ فراخوانی‌ها از `_LockedConnection` عبور می‌کنند؛ هرگز مستقیم به `sqlite3` وصل نشو.
- `app/orchestrator.py` / `worker.py` / `media_worker.py` — اجرای وظیفه‌ها و کارهای ویدیویی در ترد پس‌زمینه.
- `static/app.js` — رابط تک‌صفحه‌ای، بدون build؛ بعد از تغییر، `node --check static/app.js`.

## قواعد

- پاسخ‌ها و متن رابط کاربری فارسی است؛ کد و شناسه‌ها انگلیسی.
- تست‌های موجود باید سبز بمانند؛ برای هر تغییر رفتاری تست اضافه کن.
- کارهای شبکه‌ای و LLM در تست‌ها با fake جایگزین می‌شوند (`tests/fakes.py`).

## Termux و دارایی‌ها

- اسکریپت‌های گوشی در `scripts/termux/`: `setup.sh` فهرست وضعیت می‌دهد و
  `NN-*.sh` مراحل به‌ترتیب ۰۰ تا ۰۹ هستند. راهنمای فارسی: `docs/TERMUX.md`.
- وضعیت واقعی قابلیت‌ها (REAL/PARTIAL/DISABLED/WAITING) در `docs/STATUS.md`
  نگه داشته می‌شود؛ بعد از هر تغییر مهم همان‌جا را به‌روز کن، نه ادعای خوش‌بینانه.
- بهینه‌سازی مدل سه‌بعدی روی گوشی انجام نمی‌شود: workflow `assets` در GitHub
  Actions با `gltf-transform` (بافت webp در 512/1024/2048).
- کلیدها فقط در `~/.office_env` (chmod 600) یا Secrets مخزن؛ هیچ کلیدی در
  `static/` و هیچ فراخوانی provider از مرورگر.

## قواعد Cloud-First در کد

- سیاست رندر موبایل در `static/render-policy.js` است (خالص، بدون DOM) و از
  طریق `tests/test_render_policy.py` با Node اجرا و تست می‌شود. هر تغییر در
  سقف بافت/فریم را همان‌جا بده، نه در `app.js`.
- کارهای سنگین فقط در صف: `CloudWorker` (کارها)، `MediaWorker` (ویدیو/انتشار)،
  `ImageQueue` (دستهٔ تصاویر). هندلر HTTP نباید تولید تصویر/ویدیو انجام دهد.
- `tests/test_cloud_first.py` جلوی برگشت کلیدها یا فراخوانی مستقیم provider از
  مرورگر را می‌گیرد؛ اگر لازم شد آدرس تازه‌ای اضافه کنی، همان تست را به‌روز کن.
