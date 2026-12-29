"""Local HTTP chat prototype for DayRoom."""

import json
import os
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from dotenv import load_dotenv
from openai import APIError, APITimeoutError, OpenAI

from employees.management.personality import SYSTEM_PROMPT, opening_message
from employees.accountant.knowledge.iran_tax.retrieval import retrieve_law_context

PROJECT_ROOT = Path(__file__).resolve().parents[1]
FRONTEND_DIR = PROJECT_ROOT / "frontend"
BACKEND_DIR = Path(__file__).resolve().parent
MAX_REQUEST_BYTES = 120000
MAX_HISTORY_MESSAGES = 21

prompt = "\n".join(
    line for line in SYSTEM_PROMPT.splitlines()
    if "ترمینال" not in line and "اینجا بنویسید" not in line
)
prompt += (
    "\nدر صفحهٔ اول سایت گفتگو می‌کنید. برای نمایش نمونه بگویید بالای صفحه روی "
    "«دفتر تیم» و سپس کنار سارا روی «مقایسه دو ایده» بزنید. "
    "پیام‌ها و وظایف دفتر و چت همگام نیستند."
)

MARYAM_PROMPT_PATH = PROJECT_ROOT / "employees" / "accountant" / "identity" / "system_prompt.md"
MARYAM_SYSTEM_PROMPT = MARYAM_PROMPT_PATH.read_text(encoding="utf-8")
MARYAM_OPENING_MESSAGE = "سلام، من مریم هستم؛ حسابدار و متخصص مالی DayRoom. چه موضوع مالی یا مالیاتی را بررسی کنیم؟"

host = None
client = None
model = None


def load_settings(environ=None):
    """Load server-side settings without exposing their values in errors."""
    load_dotenv(BACKEND_DIR / ".env")
    source = os.environ if environ is None else environ
    values = [
        source.get("GAPGPT_" + name, "").strip()
        for name in ("API_KEY", "BASE_URL", "MODEL")
    ]
    if not all(values) or values[0] == "YOUR_API_KEY":
        raise SystemExit("تنظیمات backend/.env کامل نیست")
    return tuple(values)


def create_client(settings, client_factory=OpenAI):
    """Create the configured provider client; callers can inject a mock factory."""
    key, url, _model = settings
    return client_factory(api_key=key, base_url=url, timeout=45, max_retries=0)


class Page(BaseHTTPRequestHandler):
    def send(self, data, code=200, mime="application/json"):
        if not isinstance(data, bytes):
            data = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def send_error_message(self, message, code):
        return self.send(message, code)

    def do_GET(self):
        if self.headers.get("Host") != host:
            return self.send_error_message("درخواست از میزبان مجاز ارسال نشده است.", 403)
        if self.path == "/hello":
            return self.send(opening_message())
        file_name = {"/": "home.html", "/office": "Dayroom.html", "/maryam": "maryam.html"}.get(self.path)
        if file_name is None:
            return self.send_error_message("صفحهٔ موردنظر پیدا نشد.", 404)
        page = FRONTEND_DIR / file_name
        if not page.is_file():
            return self.send_error_message("فایل صفحهٔ موردنظر در دسترس نیست.", 404)
        return self.send(page.read_bytes(), mime="text/html")

    def do_POST(self):
        if self.headers.get("Host") != host:
            return self.send_error_message("درخواست از میزبان مجاز ارسال نشده است.", 403)
        if self.path not in {"/chat", "/maryam/chat"}:
            return self.send_error_message("مسیر درخواست پیدا نشد.", 404)
        if self.headers.get("Origin") != "http://" + host:
            return self.send_error_message("مبدأ درخواست مجاز نیست.", 403)
        if self.headers.get("Content-Type") != "application/json":
            return self.send_error_message("نوع محتوای درخواست باید application/json باشد.", 415)

        raw_length = self.headers.get("Content-Length")
        try:
            size = int(raw_length) if raw_length is not None else 0
        except (TypeError, ValueError):
            return self.send_error_message("طول بدنهٔ درخواست معتبر نیست.", 400)
        if size > MAX_REQUEST_BYTES:
            return self.send_error_message("حجم درخواست بیش از حد مجاز است.", 413)
        if size <= 0:
            return self.send_error_message("بدنهٔ درخواست خالی یا نامعتبر است.", 400)

        try:
            raw_body = self.rfile.read(size)
            texts = json.loads(raw_body)
        except (json.JSONDecodeError, UnicodeDecodeError, ValueError):
            return self.send_error_message("ساختار JSON درخواست معتبر نیست.", 400)

        if (
            not isinstance(texts, list)
            or not texts
            or len(texts) % 2 != 1
            or not all(isinstance(item, str) and item.strip() for item in texts)
        ):
            return self.send_error_message(
                "تاریخچهٔ گفتگو باید شامل پیام‌های متنیِ غیرخالی و به‌ترتیب کاربر و دستیار باشد؛ گفتگو باید با پیام کاربر پایان یابد.",
                400,
            )

        if self.path == "/maryam/chat":
            tax_context = retrieve_law_context(texts[-1])
            maryam_prompt = (
                MARYAM_SYSTEM_PROMPT
                + "\n\n## شواهد بازیابی‌شده از پایگاه قوانین ایران\n"
                + tax_context
            )
            messages = [
                {"role": "system", "content": maryam_prompt},
                {"role": "assistant", "content": MARYAM_OPENING_MESSAGE},
            ]
        else:
            messages = [
                {"role": "system", "content": prompt},
                {"role": "assistant", "content": opening_message()},
            ]
        messages.extend(
            {"role": "assistant" if index % 2 else "user", "content": item}
            for index, item in enumerate(texts[-MAX_HISTORY_MESSAGES:])
        )

        try:
            result = client.chat.completions.create(model=model, messages=messages)
        except (APITimeoutError, TimeoutError):
            return self.send_error_message(
                "پاسخ‌گویی سرویس هوش مصنوعی بیش از زمان مجاز طول کشید. دوباره تلاش کنید.",
                504,
            )
        except APIError:
            return self.send_error_message(
                "ارتباط با سرویس هوش مصنوعی ناموفق بود. تنظیمات اتصال را بررسی کنید.",
                502,
            )
        except Exception:
            return self.send_error_message(
                "در دریافت پاسخ از سرویس هوش مصنوعی خطایی رخ داد.",
                502,
            )

        try:
            choices = result.choices
            answer = choices[0].message.content if choices else None
            answer = answer.strip() if isinstance(answer, str) else ""
        except (AttributeError, IndexError, TypeError):
            answer = ""
        if not answer:
            return self.send_error_message(
                "سرویس هوش مصنوعی پاسخ متنیِ قابل‌استفاده‌ای برنگرداند.",
                502,
            )
        return self.send(answer)


def serve():
    settings = load_settings()
    provider_client = create_client(settings)
    global client, model, host
    client = provider_client
    model = settings[2]
    with ThreadingHTTPServer(("127.0.0.1", 8765), Page) as server:
        host = "127.0.0.1:8765"
        print("http://" + host, flush=True)
        webbrowser.open("http://" + host)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    serve()
