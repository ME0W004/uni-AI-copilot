# راهنمای استقرار محلی و دیپلوی در لیارا (`university-rag`)

این راهنما مراحل دقیق راه‌اندازی نسخهٔ عملیاتی سامانه روی سیستم محلی (برای ارائه و تست) و استقرار در سرویس **لیارا (Liara)** را شرح می‌دهد.

---

## ۱. پیش‌نیازهای محلی

- Python 3.12+ و `uv`
- Node.js 20+ (برای بیلد فرانت‌اند)
- فایل `.env` در ریشهٔ پروژه (کپی از `.env.example` و تنظیم `LLM_API_KEY` مربوط به OpenRouter)

---

## ۲. ساخت یکپارچهٔ ایندکس پایگاه دانش (۴۳ سند رسمی)

برای استخراج متون، اجرای OCR کش‌شده روی اسناد اسکن‌شده، ساخت ایندکس BM25، بردارهای Qdrant روی دیسک و کاتالوگ SQLite:

```powershell
# ۱. بررسی سلامت مانیفست و هش‌های SHA-256
uv run python scripts/audit_dataset.py

# ۲. ساخت کامل ایندکس در local_storage/ (با OCR محلی کش‌شده)
uv run python scripts/build_index.py --ocr
```

> **نکته:** در اولین اجرا، وزن‌های مدل Embedding (`minishlab/potion-multilingual-128M`) و Reranker (`BAAI/bge-reranker-v2-m3-int8`) در مسیر `local_storage/models/` ذخیره می‌شوند و خروجی OCR نیز در `local_storage/ocr_cache/` کش می‌شود؛ بنابراین اجراهای بعدی بسیار سریع خواهند بود.

### افزودن سند جدید به پایگاه دانش در آینده
برای افزودن یک PDF/DOCX/HTML جدید بدون نیاز به ویرایش دستی کد:

```powershell
uv run python scripts/ingest_document.py `
  --file "path/to/new_circular.pdf" `
  --document-id "DOC-EDU-006" `
  --source-id "SRC-EDU-006" `
  --title "عنوان رسمی آیین‌نامه جدید" `
  --category "education" `
  --source-url "https://amozeshi.azaruniv.ac.ir/..." `
  --ocr
```

---

## ۳. اجرای نسخهٔ عملیاتی روی سرور محلی (برای ارائه)

```powershell
# ۱. بیلد نسخه نهایی رابط کاربری React
npm --prefix frontend run build

# ۲. اجرای لانچر رسمی و باز شدن خودکار در مرورگر
uv run python scripts/start_local.py
```

مسیرهای کلیدی پس از اجرا:
- رابط کاربری چت: `http://127.0.0.1:8000/`
- بررسی سلامت (Liveness): `http://127.0.0.1:8000/health`
- بررسی آمادگی ایندکس و سرویس‌ها (Readiness): `http://127.0.0.1:8000/ready`

---

## ۴. ارزیابی کیفیت بازیابی و پاسخ‌گویی

```powershell
# ارزیابی Retrieval + Reranker + کالیبراسیون آستانهٔ امتناع
uv run python scripts/evaluate_e2e.py --retrieval-only

# تست نمونهٔ زنده End-to-End با OpenRouter (در صورت تنظیم LLM_API_KEY)
uv run python scripts/evaluate_e2e.py --live-sample
```

---

## ۵. استقرار در لیارا (Liara Docker Platform)

پیکربندی لیارا در فایل [liara.json](file:///d:/uni-AI-copilot/liara.json) و [Dockerfile](file:///d:/uni-AI-copilot/Dockerfile) آماده شده است.

### گام ۱: ایجاد برنامه و دیسک پایدار در لیارا
1. در پنل لیارا (یا با `liara-cli`) یک برنامه با پلتفرم **Docker** بسازید.
2. یک **دیسک (Disk)** با نام دقیق `data` (حداقل ۲ گیگابایت برای ذخیرهٔ Qdrant، BM25، SQLite و مدل‌های FastEmbed) بسازید؛ فایل `liara.json` آن را به مسیر `/app/data` متصل می‌کند.

### گام ۲: انتقال ایندکس ساخته‌شده به دیسک لیارا
پس از ساخت ایندکس روی سیستم خودتان (بخش ۲)، پوشه‌های `local_storage/index`، `local_storage/qdrant`، `local_storage/app.db` (و اختیاری `local_storage/models`) را در دیسک `data` آپلود کنید تا سرور لیارا در همان ثانیهٔ اول آمادهٔ پاسخ‌گویی باشد (بدون نیاز به وجود فایل‌های خام یا اجرای OCR روی سرور ابری).

```bash
# نمونه انتقال با Liara CLI (یا از طریق دسترسی FTP/فایل‌منیجر دیسک در پنل لیارا):
liara disk:upload --app <app-name> --disk data --path local_storage/index /index
liara disk:upload --app <app-name> --disk data --path local_storage/qdrant /qdrant
liara disk:upload --app <app-name> --disk data --path local_storage/app.db /app.db
```

### گام ۳: تنظیم متغیرهای محیطی (Environment Variables) در لیارا
مطابق [`.env.production.example`](file:///d:/uni-AI-copilot/.env.production.example) متغیرهای زیر را در تنظیمات برنامه در لیارا ثبت کنید:
- `ENVIRONMENT=production`
- `DEBUG=false`
- `DATA_STORAGE_DIR=/app/data`
- `ALLOWED_ORIGINS=https://<your-app>.liara.run`
- `LLM_PROVIDER=openrouter`
- `LLM_ENABLED=true`
- `LLM_API_KEY=<کلید OpenRouter شما>`
- `LLM_MODELS=particle-ai/particle-1:free,google/gemma-4-31b-it:free,google/gemma-4-26b-a4b-it:free,baidu/ernie-5.5-flash-preview:free`
- `LLM_MAX_PRICE=0.0`
- `RETRIEVAL_MODE=hybrid` (اگر پلن رم ۱ گیگ انتخاب کردید، `RETRIEVAL_MODE=bm25` بگذارید تا مصرف رم در حداقل بماند)
- `RERANKING_ENABLED=true`
- `MIN_RELEVANCE_SCORE=0.08`

### گام ۴: دیپلوی و بررسی سلامت

```bash
liara deploy
```

پس از اتمام دیپلوی، مسیرهای زیر را بررسی کنید:
- `https://<your-app>.liara.run/health` → وضعیت `healthy`
- `https://<your-app>.liara.run/ready` → وضعیت `ready` و تعداد قطعات فعال
- `https://<your-app>.liara.run/` → صفحهٔ چت فارسی

---

## ۶. مهاجرت به API پولی در آینده (بدون تغییر کد)

هنگامی که در آینده اکانت یا شارژ پولی OpenRouter تهیه کردید، کافی است فقط دو متغیر محیطی زیر را در `.env` یا پنل لیارا تغییر دهید:
1. مقدار `LLM_MAX_PRICE` را خالی بگذارید (یا حذف کنید) تا گارد سقف قیمت صفر برداشته شود.
2. مقدار `LLM_MODELS` را به مدل‌های تجاری دلخواه (مثلاً `google/gemini-2.5-flash,openai/gpt-4o-mini`) تغییر دهید و سرور را ری‌استارت کنید.
