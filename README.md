# DayRoom

DayRoom یک نمونهٔ اولیه از فضای کاری مبتنی بر کارمندان هوش مصنوعی است. آرمان در این نسخه نقش مدیر اجرایی و نقطهٔ شروع گفت‌وگو را دارد. رابط دفتر مجازی و نمونه‌های کارمندان بخشی از تجربهٔ نمایشی محصول‌اند.

> **وضعیت فعلی:** این مخزن یک prototype محلی است؛ هنوز محصول عملیاتی چندمستاجری (multi-workspace) نیست. جداسازی دادهٔ Workspaceها، احراز هویت، حافظهٔ پایدار، واگذاری واقعی کار بین کارمندان، اجرای خودکار وظایف، پرداخت و استقرار production پیاده‌سازی نشده‌اند.

## ساختار مخزن

- `backend/`: نمونهٔ چت محلی مبتنی بر Python.
- `frontend/`: صفحات HTML مستقل رابط گفتگو و دفتر مجازی.
- `employees/`: هویت، رفتار، پیکربندی، مجوزها و آزمون‌های کارمندان.
- `shared/`: قراردادها و استانداردهای مشترک.
- `platform/`: مستندات و اجزای مفهومی پلتفرم.
- `tests/`: آزمون‌های سطح backend و مستندات آزمون.
- `customers/`: محل رزروشده برای دادهٔ مشتری؛ اطلاعات واقعی مشتری نباید وارد Git شود.

## راه‌اندازی محلی

از ریشهٔ مخزن اجرا کنید:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r backend/requirements.txt
```

وابستگی‌های runtime در `backend/requirements.txt` پین شده‌اند؛ مهم‌ترین آن‌ها `openai` و `python-dotenv` هستند. آزمون‌های backend از کتابخانه‌های استاندارد Python یعنی `unittest` و `unittest.mock` استفاده می‌کنند و وابستگی آزمایشی جداگانه‌ای اضافه نمی‌کنند.

فایل `backend/.env` را به‌صورت محلی بسازید:

```dotenv
GAPGPT_API_KEY=your_api_key
GAPGPT_BASE_URL=https://your-api-base-url
GAPGPT_MODEL=your-model-name
```

مقادیر بالا جای‌نگهدارند؛ provider یا مدل خاصی را پیش‌فرض نگیرید. فایل واقعی `.env` و کلیدها را commit یا ارسال نکنید.

### اجرای رابط وب

```bash
python -m backend.web
```

سرور روی `http://127.0.0.1:8765` اجرا می‌شود:
- `/`: رابط گفتگو از `frontend/home.html`
- `/office`: دفتر مجازی از `frontend/Dayroom.html`
- `/hello`: پیام خوشامدگویی

### اجرای نسخهٔ ترمینال

```bash
python -m backend.main
```

با نوشتن «دفتر» در ترمینال، فایل نمایشی دفتر مجازی باز می‌شود.

## آزمون‌ها

تمام فرمان‌ها را از ریشهٔ مخزن اجرا کنید:

### آزمون‌های backend (بدون تماس خارجی)

```bash
python -m unittest discover -s tests/backend -p "test_*.py"
```

این مجموعه از یک HTTP server محلی روی loopback استفاده می‌کند و فراخوانی provider را با `unittest.mock` جایگزین می‌کند. آزمون‌ها به API key واقعی نیاز ندارند و نباید هیچ درخواست خارجی یا هزینهٔ مدل ایجاد کنند. پوشش شامل routeها، Host/Origin/Content-Type، اعتبارسنجی JSON و تاریخچه، محدودیت اندازه، ترتیب نقش‌ها، truncation، پاسخ و خطاهای شبیه‌سازی‌شدهٔ provider و تنظیمات startup است.

### آزمون‌های کارمند حسابدار

```bash
python -m unittest discover -s employees/accountant/tests -p "test_*.py"
```

### اعتبارسنجی بستهٔ کارمند مدیریت

```bash
python employees/management/tests/check_package.py
```

### بررسی syntax و whitespace

```bash
python -m compileall -q backend tests/backend
git diff --check
```

وجود آزمون یا دستور در مستندات به معنی اجرای موفق آن نیست؛ نتیجه فقط پس از اجرای واقعی و ثبت خروجی قابل تأیید است.

## وضعیت آزمون و محدودیت‌های اعتبارسنجی

- آزمون‌های backend بالا به‌صورت mock-based طراحی شده‌اند؛ این آزمون‌ها integration واقعی با provider را اثبات نمی‌کنند.
- اجرای startup واقعی `python -m backend.web` و `python -m backend.main` نیازمند محیط محلی، وابستگی‌ها و تنظیمات معتبر است. در آزمون خودکار نباید مرورگر خارجی باز شود.
- تست‌های HTTP محلی، compilation و startup باید در محیط توسعه اجرا شوند؛ تا ثبت خروجی اجرای واقعی، وضعیت آن‌ها «تأییدنشده» است.

## محدودیت‌ها و امنیت

- سرور فقط برای اجرای محلی طراحی شده و به `127.0.0.1` bind می‌شود. بدون طراحی امنیتی جداگانه آن را عمومی نکنید.
- کلید API فقط در `backend/.env` سمت سرور بماند؛ آن را در frontend، URL، log یا Git قرار ندهید.
- درخواست به مدل ممکن است هزینه داشته باشد؛ هزینه را از provider خود بررسی کنید. آزمون‌های mock نباید provider واقعی را فراخوانی کنند.
- فایل‌های JSON و permissions به‌تنهایی به معنی enforce شدن مجوزها در runtime نیستند.
- delegation واقعی، اجرای ابزار خارجی، حافظهٔ پایدار، احراز هویت، جداسازی Workspaceها، billing و عملیات مالی در backend فعلی وجود ندارد.
- پیش از استفادهٔ عملیاتی، کنترل دسترسی، مدیریت اسرار، ثبت رویداد، محدودسازی مصرف و آزمون امنیتی لازم است.

برای تفکیک تصمیم‌های محصول از وضعیت پیاده‌سازی، `DECISIONS.md` و `01-Technical.md` را بخوانید.
