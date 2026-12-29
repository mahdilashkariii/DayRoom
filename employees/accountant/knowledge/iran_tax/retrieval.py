"""Local SQLite retrieval for Maryam's Iranian tax/legal knowledge."""
import re
import sqlite3
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DB_PATH = PROJECT_ROOT / "data" / "iran_tax.sqlite3"
TOKEN_RE = re.compile(r"[\u0600-\u06FF\w]{2,}", re.UNICODE)


def retrieve_law_context(question: str, db_path: Path | str | None = None, limit: int = 5) -> str:
    """Return a compact, source-attributed context block; never invent missing records."""
    path = Path(db_path) if db_path else DEFAULT_DB_PATH
    if not path.is_file():
        return (
            "پایگاه محلی قوانین ایران در دسترس نیست؛ هیچ ماده‌ای از دیتاست بازیابی نشده است. "
            "از ادعای جست‌وجو یا استناد به این دیتاست خودداری کن."
        )

    tokens = list(dict.fromkeys(TOKEN_RE.findall(question or "")))
    stopwords = {"برای", "درباره", "چیست", "چگونه", "میشه", "شود", "است", "این", "آن", "های", "یک"}
    tokens = [token for token in tokens if token not in stopwords]
    if not tokens:
        return "عبارت جست‌وجو برای بازیابی ماده قانونی کافی نیست."

    clauses = " OR ".join("a.text LIKE ?" for _ in tokens)
    score = " + ".join("CASE WHEN a.text LIKE ? THEN 1 ELSE 0 END" for _ in tokens)
    params = [f"%{token}%" for token in tokens]
    try:
        with sqlite3.connect(f"file:{path.resolve()}?mode=ro", uri=True) as db:
            rows = db.execute(
                f"""
                SELECT a.article_number, a.title, a.text, a.source_url,
                       a.record_type, l.title, l.source_url, l.law_status, l.date
                FROM articles a
                LEFT JOIN laws l ON l.id = a.law_id
                WHERE {clauses}
                ORDER BY ({score}) DESC, length(a.text) ASC
                LIMIT ?
                """,
                params + params + [max(1, min(int(limit), 8))],
            ).fetchall()
    except sqlite3.Error:
        return "خطا در خواندن پایگاه قوانین رخ داد؛ از استناد خودداری کن و موضوع را برای بررسی اعلام کن."

    if not rows:
        return "در پایگاه محلی، ماده‌ای با واژه‌های جست‌وجوشده پیدا نشد؛ نبود نتیجه به معنی نبود حکم قانونی نیست."

    blocks = []
    for index, row in enumerate(rows, 1):
        article_no, article_title, body, article_url, record_type, law_title, law_url, status, date = row
        blocks.append(
            f"[نتیجه {index}]\n"
            f"سند: {law_title or 'عنوان نامشخص'}\n"
            f"شناسه ماده/بخش: {article_no or article_title or 'نامشخص'} ({record_type or 'نوع نامشخص'})\n"
            f"وضعیت ثبت‌شده در دیتاست: {status or 'نامشخص'} | تاریخ: {date or 'نامشخص'}\n"
            f"متن استخراج‌شده: {body[:3500]}\n"
            f"منبع ماده: {article_url or 'ثبت نشده'}\n"
            f"منبع سند: {law_url or 'ثبت نشده'}"
        )
    return (
        "محتوای زیر از snapshot گردآوری‌شده DOTIC بازیابی شده و منبع ثانویه/آزمایشی است؛ "
        "وضعیت جاری و متن معتبر باید با مرجع رسمی و اصلاحیه‌ها تطبیق داده شود. "
        "در پاسخ، عنوان سند، شماره ماده و URL را فقط در صورت وجود بیاور و هرگز URL یا حکم را جعل نکن.\n\n"
        + "\n\n".join(blocks)
    )
