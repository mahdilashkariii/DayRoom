"""Arman — گفت‌وگوی ترمینالی با حافظهٔ موقت یک جلسه."""

import os
import webbrowser
from pathlib import Path

from dotenv import load_dotenv
from openai import APIError, OpenAI

from employees.management.personality import SYSTEM_PROMPT, opening_message

PROJECT_ROOT = Path(__file__).resolve().parents[1]
FRONTEND_DIR = PROJECT_ROOT / "frontend"


def open_office():
    """Only open the bundled demo; never include chat messages or secrets in its URL."""
    page = FRONTEND_DIR / "Dayroom.html"
    if not page.is_file():
        return "فایل frontend/Dayroom.html در مخزن پیدا نشد."
    try:
        if webbrowser.open(page.as_uri() + "#sara", new=2):
            return "درخواست باز شدن دفتر ارسال شد. برای دیدن نمونهٔ سارا روی «مقایسه دو ایده» بزنید."
    except (webbrowser.Error, OSError):
        pass
    return "فایل frontend/Dayroom.html رو مستقیم باز کنید و سارا رو از فهرست تیم انتخاب کنید."


def main():
    load_dotenv(Path(__file__).resolve().with_name(".env"))
    key = os.getenv("GAPGPT_API_KEY", "").strip()
    url = os.getenv("GAPGPT_BASE_URL", "").strip()
    model = os.getenv("GAPGPT_MODEL", "").strip()
    if not (key and url and model) or key == "YOUR_API_KEY":
        print("تنظیمات کلید، آدرس یا مدل در فایل backend/.env ناقصه.")
        return

    client = OpenAI(api_key=key, base_url=url, max_retries=0, timeout=45.0)
    greeting = opening_message()
    history = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "assistant", "content": greeting},
    ]
    print('آرمان ۱.۲ | «دفتر» برای نمایش دمو · «خروج» برای پایان')
    print(f"\nآرمان: {greeting}")

    while True:
        text = input("\nشما: ").strip()
        if text.lower() in {"خروج", "exit", "quit"}:
            break
        if not text:
            continue
        user_message = {"role": "user", "content": text}
        if text == "دفتر":
            status = open_office()
            history.extend([user_message, {"role": "assistant", "content": status}])
            print(f"\nآرمان: {status}")
            continue
        try:
            response = client.chat.completions.create(
                model=model, messages=history + [user_message]
            )
        except APIError as error:
            status = getattr(error, "status_code", None)
            print(f"خطای اتصال: {type(error).__name__} | {status or 'بدون کد'}")
            print("این پیام به تاریخچه اضافه نشد. برای تلاش دوباره پیام رو تکرار کنید.")
            continue
        answer = (response.choices[0].message.content or "").strip() if response.choices else ""
        if not answer:
            print("پاسخ متنی دریافت نشد. این پیام به تاریخچه اضافه نشد.")
            continue
        history.extend([user_message, {"role": "assistant", "content": answer}])
        print(f"\nآرمان: {answer}")


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print()
