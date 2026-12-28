# وضعیت فنی DayRoom

## هدف این سند

این سند وضعیت کد موجود در مخزن را از نمونه‌ها و آزمایش‌های تاریخی جدا می‌کند. کد و آزمون‌های فعلی رفتار پیاده‌سازی‌شده را نشان می‌دهند؛ اسناد تصمیم محصول مرجع تصمیم‌های مصوب باقی می‌مانند.

## نمای کلی مخزن فعلی

- `backend/main.py`: گفت‌وگوی ترمینالی آرمان با تاریخچهٔ موقت در حافظهٔ همان فرایند.
- `backend/web.py`: سرور HTTP محلی برای رابط گفتگو و دفتر مجازی و endpoint چت.
- `employees/management/personality.py`: prompt و منطق متنی شخصیت آرمان.
- `frontend/home.html`: رابط وب گفتگو.
- `frontend/Dayroom.html`: رابط نمایشی دفتر مجازی.
- `employees/`: هویت، رفتار، تنظیمات، مجوزها و آزمون‌های کارمندان.

ماژول‌های Python از ریشهٔ مخزن اجرا می‌شوند و import شخصیت آرمان از `employees.management.personality` انجام می‌شود. فایل‌های HTML در `frontend/` هستند و backend فقط دو صفحهٔ مشخص را از طریق allowlist ارائه می‌کند.

## راه‌اندازی و اجرا

از ریشهٔ مخزن:

```bash
python -m backend.web
python -m backend.main
```

هر دو مسیر تنظیمات را از `backend/.env` می‌خوانند:
- `GAPGPT_API_KEY`
- `GAPGPT_BASE_URL`
- `GAPGPT_MODEL`

این نام‌ها قرارداد پیکربندی فعلی‌اند؛ provider یا مدل خاصی انتخاب قطعی محصول فرض نمی‌شود.

## رفتار فعلی backend وب

- میزبان محلی `127.0.0.1:8765` است.
- GET فقط مسیرهای `/`, `/office` و `/hello` را می‌پذیرد؛ مسیرهای دیگر پاسخ 404 می‌گیرند.
- POST فقط endpoint `/chat` را می‌پذیرد. Host و Origin مجاز بررسی می‌شوند و Content-Type باید دقیقاً `application/json` باشد.
- سقف بدنهٔ درخواست ۱۲۰٬۰۰۰ بایت است؛ درخواست بزرگ‌تر پاسخ 413 می‌گیرد.
- payload چت آرایه‌ای از رشته‌های غیرخالی است که با پیام کاربر شروع می‌شود و به‌صورت user/assistant متناوب ادامه پیدا می‌کند؛ بنابراین تعداد پیام‌ها باید **فرد** باشد. backend حداکثر ۲۱ پیام آخر را با ترتیب نقش صحیح به provider می‌فرستد.
- تاریخچهٔ وب از frontend ارسال می‌شود؛ حافظهٔ پایدار یا ذخیره‌سازی چندجلسه‌ای در backend وجود ندارد.
- خطاهای ورودی از خطاهای provider جدا هستند: JSON یا ساختار نامعتبر 400، حجم بیش‌ازحد 413، Content-Type نامعتبر 415، Host/Origin ردشده 403 و مسیر ناشناخته 404 است.
- خطای provider یا پاسخ غیرقابل‌استفاده 502 و timeout provider، در صورت تشخیص، 504 است. پیام‌های خطا فارسی و عمومی‌اند و جزئیات provider، بدنهٔ پاسخ، prompt، کلیدها یا stack trace به کاربر داده نمی‌شود.
- خطاهای اعتبارسنجی پیش از فراخوانی provider برگردانده می‌شوند؛ بنابراین درخواست نامعتبر نباید تماس AI ایجاد کند.

این کنترل‌ها برای نمونهٔ محلی‌اند و جایگزین احراز هویت، مجوزدهی چندمستاجری یا hardening مناسب production نیستند.

## مرز میان تصمیم محصول و قابلیت اجرا

تصمیم‌های `DECISIONS.md` و تعریف محصول در `DayRoom-Product.md` باید حفظ شوند. وجود تعریف یا تنظیمات برای یک قابلیت به معنی اجرای آن در backend فعلی نیست.

در نسخهٔ موجود:
- backend فقط گفت‌وگوی آرمان را پیاده‌سازی می‌کند.
- پیکربندی JSON و permissions کارمندان در مسیر چت بارگذاری و به‌صورت runtime enforce نمی‌شوند.
- واگذاری واقعی وظیفه، همکاری اجرایی agentها، اجرای ابزار، عملیات بیرونی، کار پس‌زمینه و حافظهٔ پایدار پیاده‌سازی نشده‌اند.
- جداسازی داده، فایل، حافظه و پروژه برای Workspaceهای متعدد در backend وجود ندارد.
- احراز هویت، billing و گردش تأیید تراکنش وجود ندارد.

این موارد باید به‌عنوان کارهای مستقل طراحی و آزموده شوند؛ از روی نام فایل، prompt یا مقادیر پیکربندی قابلیت runtime فرض نکنید.

## کارمندان و پیکربندی

ساختار رفتاری و تخصصی هر کارمند را مطابق معماری خودش حفظ کنید. استاندارد مشترک فقط در محل‌های صریحاً مشترک تعریف می‌شود؛ یکسان‌سازی اجباری ساختار تخصصی کارمندان مجاز نیست.

پروفایل آرمان در `employees/management/profile.json` و `employees/management/identity/profile.json` در نسخهٔ بررسی‌شده محتوای یکسان دارد. ارجاع پیکربندی فعلی به مسیر داخل `identity/` است؛ تا بررسی سازگاری مسیرهای قدیمی، نسخهٔ بیرونی حذف نشود.

برخی فایل‌های JSON پوشهٔ کارمندان placeholder خالی‌اند. بدون schema و دادهٔ تأییدشده آن‌ها را با مقادیر حدسی پر نکنید.

## آزمون‌ها

از ریشهٔ مخزن اجرا کنید:

```bash
python -m unittest discover -s tests/backend -p "test_*.py"
python -m unittest discover -s employees/accountant/tests -p "test_*.py"
python employees/management/tests/check_package.py
python -m compileall -q backend tests/backend
git diff --check
```

آزمون‌های `tests/backend/` با `unittest` و `unittest.mock` نوشته شده‌اند. آن‌ها HTTP server را فقط روی loopback اجرا می‌کنند و provider را mock می‌کنند؛ به API key واقعی نیاز ندارند و نباید تماس خارجی یا هزینهٔ AI ایجاد کنند. این مجموعه routeها، کنترل‌های درخواست، ساختار و ترتیب پیام‌ها، truncation تاریخچه، پاسخ‌های mock و خطاهای provider و تنظیمات پیکربندی را پوشش می‌دهد.

وابستگی‌های runtime از `backend/requirements.txt` نصب می‌شوند؛ به‌ویژه `openai` و `python-dotenv`. تست‌های backend از کتابخانهٔ استاندارد Python استفاده می‌کنند و dependency تست جداگانه ندارند.

وجود فایل آزمون یا ثبت فرمان در مستندات، اجرای موفق را ثابت نمی‌کند. اجرای واقعی startup با `python -m backend.web` و `python -m backend.main`، تست end-to-end با provider و رفتار عملیاتی همچنان باید در محیط محلی مناسب تأیید شوند.

## CI خودکار

Workflow اختصاصی `.github/workflows/dayroom-ci.yml` با نام **DayRoom CI** کنترل‌های پایهٔ کیفیت را روی Ubuntu و Python 3.12 اجرا می‌کند. نسخهٔ 3.12 برای استفاده از نسخهٔ پشتیبانی‌شدهٔ Python 3 و سازگاری با وابستگی‌های پین‌شدهٔ فعلی انتخاب شده است؛ سازگاری واقعی بسته‌ها با نصب و اجرای موفق در Actions سنجیده می‌شود.

### Triggerها
- Push به `main`، `fix/**` و `feature/**`
- Pull request به مقصد `main`
- اجرای دستی با `workflow_dispatch`

برای اجراهای هم‌زمان یک شاخه، concurrency قدیمی‌تر را لغو می‌کند. مجوز workflow فقط `contents: read` است و هیچ مرحلهٔ deploy، merge خودکار یا تغییر production ندارد.

### ترتیب کنترل‌های الزامی
1. Checkout و setup Python 3.12 با pip cache متصل به `backend/requirements.txt`.
2. نصب دقیق وابستگی‌های موجود در `backend/requirements.txt`؛ بدون تغییر نسخه‌ها.
3. `python -m pip check`.
4. import واقعی `openai`, `dotenv`, `backend.main`, `backend.web` و `employees.management.personality`.
5. `python -m compileall -q backend employees tests`.
6. اجرای `employees/management/tests/check_package.py`.
7. اجرای unittestهای حسابدار.
8. اجرای unittestهای backend با provider mock.

تمام مراحل الزامی‌اند؛ شکست هر مرحله workflow را ناموفق می‌کند. آزمون‌های mock نباید API خارجی یا هزینهٔ مدل ایجاد کنند. نصب وابستگی واقعی فقط سازگاری نصب و import را می‌سنجد و به معنی تأیید integration واقعی provider نیست.

### بررسی شکست‌ها و اجرای دستی

در GitHub به تب **Actions** بروید، اجرای **DayRoom CI** را باز کنید و در job مربوط، مرحلهٔ ناموفق و log آن را بررسی کنید. پس از اصلاح، Push جدید یا Re-run را اجرا کنید. اجرای دستی workflow نیز از همین تب و گزینهٔ **Run workflow** در دسترس است.

فرمان‌های کامل نصب و تست محلی در `README.md` آمده‌اند. فرمان‌های اصلی تست عبارت‌اند از:

```bash
python -m pip install -r backend/requirements.txt
python -m pip check
python -m compileall -q backend employees tests
python employees/management/tests/check_package.py
python -m unittest discover -s employees/accountant/tests -p "test_*.py" -v
python -m unittest discover -s tests/backend -p "test_*.py" -v
```

CI، تست‌های واحد و regression را با mock اجرا می‌کند؛ رفتار production، اتصال واقعی به provider، credentials واقعی، اجرای startup عملیاتی و استقرار خارج از دامنهٔ این workflow هستند.

## امنیت و داده

- کلیدها فقط در `backend/.env` سمت سرور بمانند.
- سرور فعلی را مستقیماً روی شبکهٔ عمومی در دسترس قرار ندهید.
- `customers/` محل دادهٔ حساس بالقوه است؛ اطلاعات واقعی مشتریان خارج از Git نگهداری شوند.
- محدودیت‌های Host/Origin، اندازهٔ درخواست و allowlist مسیرها را حذف یا تضعیف نکنید.
- پیش از استفادهٔ عملیاتی، احراز هویت، مجوزدهی، جداسازی tenant، مدیریت اسرار، rate limit، ثبت امن رخداد و آزمون امنیتی لازم است.

## یادداشت تاریخی: نمونهٔ مستقل Arman-Team

این بخش سابقهٔ نمونهٔ مستقل قبلی را حفظ می‌کند و **شرح runtime فعلی DayRoom نیست**.

نمونهٔ قدیمی `Arman-Team.html` یک دموی HTML مستقل فارسی/RTL با CSS، SVG، فونت Vazirmatn، تصاویر WebP، Three.js و منطق تعبیه‌شده بود. فایل‌های `layout.html`, `app.js`, `people.js`, `models.js` و `stills.js` به فرایند ساخت آن نمونه تعلق داشتند؛ ذکر نامشان به معنی وجودشان در مخزن فعلی نیست. فرایند ساخت تاریخی از Node و ابزار bundle استفاده می‌کرد.

در آن نمونه، انتخاب همکار بر اساس تطبیق متن و ترتیب آرایه انجام می‌شد؛ کارت‌ها و پروفایل‌ها محتوای نمایشی داشتند و تاریخچه فقط در DOM بود. شخصیت سه‌بعدی با WebGL و در نبود آن با تصویر جایگزین نمایش داده می‌شد. این توصیف برای بازیابی زمینهٔ طراحی است، نه تضمین رفتار فایل‌های فعلی.

یک آزمایش گفت‌وگوی قدیمی نیز از `web.py`, `main.py` و `personality.py` استفاده می‌کرد. مسیرها و ساختار آن آزمایش در نسخهٔ فعلی اصلاح و در بخش‌های بالا توصیف شده‌اند.

## اولویت‌های فنی بعدی

1. اجرای آزمون‌های موجود و افزودن regression test برای import، routeهای وب و اعتبارسنجی آرایهٔ پیام.
2. ثبت دقیق قرارداد API بین frontend و backend و پوشش خطاهای HTTP.
3. طراحی احراز هویت و جداسازی دادهٔ Workspaceها پیش از استفادهٔ چندکاربره.
4. طراحی قرارداد delegation، ابزارها و کنترل مجوز runtime به‌صورت مرحله‌ای و با تأیید تصمیم محصول.
5. تکمیل مستندات خالی فقط بر پایهٔ تصمیم‌ها و قراردادهای تأییدشده.
