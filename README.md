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
- `/maryam`: گفت‌وگوی اختصاصی مریم با بازیابی آزمایشی قوانین مالیاتی ایران از پایگاه SQLite محلی.
- `POST /maryam/chat`: API گفت‌وگوی مریم؛ شواهد بازیابی‌شده به پیام سیستمی او افزوده می‌شوند.

برای فعال‌کردن پایگاه محلی قوانین، از پوشه `IranTaxScraper` و محیط مجازی دارای `pyarrow` اجرا کنید:

```bash
python ../scripts/import_iran_tax_parquet.py --source data/dotic
```

این فرمان `data/iran_tax.sqlite3` را در ریشه DayRoom می‌سازد. پایگاه محلی در Git نادیده گرفته می‌شود و باید برای هر محیط توسعه از فایل‌های Parquet منبع ساخته شود.

### اجرای نسخهٔ ترمینال

```bash
python -m backend.main
```

با نوشتن «دفتر» در ترمینال، فایل نمایشی دفتر مجازی باز می‌شود.

## CI خودکار (DayRoom CI)

Workflow اختصاصی پروژه در `.github/workflows/dayroom-ci.yml` با نام **DayRoom CI** تعریف شده است.

### زمان اجرا
- Push روی `main`، شاخه‌های `fix/**` و `feature/**`
- Pull request با مقصد `main`
- اجرای دستی از تب **Actions** در GitHub و انتخاب **DayRoom CI** از بخش **Run workflow**

اگر Push و Pull Request هم‌زمان برای یک شاخه اجرا شوند، گروه‌بندی concurrency تلاش می‌کند اجرای قدیمی‌تر همان شاخه را لغو کند.

### کنترل‌های اجباری CI
همهٔ مراحل زیر الزامی‌اند و شکست هر مرحله باعث ناموفق شدن workflow می‌شود:
1. نصب وابستگی‌های پین‌شده از `backend/requirements.txt`
2. بررسی سازگاری وابستگی‌ها با `python -m pip check`
3. بررسی import کتابخانه‌های runtime و ماژول‌های پروژه
4. کامپایل Python در `backend/`، `employees/` و `tests/`
5. اعتبارسنجی بستهٔ کارمند مدیریت
6. اجرای تست‌های حسابدار
7. اجرای تست‌های regression مربوط به backend

CI از Ubuntu و Python 3.12 استفاده می‌کند. وابستگی‌های pip از فایل واقعی `backend/requirements.txt` نصب و cache می‌شوند. Conda، Docker، کلید API، secret تولیدی و دادهٔ واقعی مشتری لازم نیست.

### بررسی خطاهای GitHub Actions
در مخزن GitHub وارد تب **Actions** شوید، اجرای **DayRoom CI** را انتخاب کنید و job مربوط را باز کنید. مرحلهٔ قرمز، log همان مرحله و traceback احتمالی را نشان می‌دهد. پس از اصلاح، با Push جدید یا **Re-run jobs** نتیجه را دوباره بررسی کنید.

### اجرای دستی همان کنترل‌ها

از ریشهٔ مخزن و در محیط مجازی فعال:

```bash
python -m pip install --upgrade pip
python -m pip install -r backend/requirements.txt
python -m pip check
python -c "import openai; import dotenv; import backend.main; import backend.web; import employees.management.personality"
python -m compileall -q backend employees tests
python employees/management/tests/check_package.py
python -m unittest discover -s employees/accountant/tests -p "test_*.py" -v
python -m unittest discover -s tests/backend -p "test_*.py" -v
```

تست‌های backend با provider شبیه‌سازی‌شده اجرا می‌شوند؛ هیچ درخواست AI واقعی انجام نمی‌شود. این CI نصب و import وابستگی‌های واقعی را بررسی می‌کند، اما integration با provider واقعی، startup عملیاتی همراه با credentials، استقرار و رفتار production را تأیید نمی‌کند.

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
