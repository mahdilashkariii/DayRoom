"""Local SQLite retrieval for Maryam's Iranian tax/legal knowledge."""

import re
import sqlite3
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[4]
DEFAULT_DB_PATH = PROJECT_ROOT / "data" / "iran_tax.sqlite3"

TOKEN_RE = re.compile(r"[\u0600-\u06FF\w]{2,}", re.UNICODE)

DIGIT_MAP = str.maketrans(
    "۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩",
    "01234567890123456789",
)

TAX_LAW_ID = "ir-news-4257"

STOPWORDS = {
    "برای", "درباره", "چیست", "چگونه", "میشه", "شود",
    "است", "این", "آن", "های", "یک", "قانون", "ماده",
    "مستقیم", "مالیات", "مالیاتی",
}


def normalize_digits(value: str) -> str:
    return value.translate(DIGIT_MAP)


def extract_article_number(question: str) -> str | None:
    normalized = normalize_digits(question or "")

    match = re.search(
        r"ماده\s*[‌\s(]*([0-9]{1,5})",
        normalized,
    )

    return match.group(1) if match else None


def normalize_article_number(value: str | None) -> str:
    if not value:
        return ""

    value = normalize_digits(value)
    match = re.search(r"([0-9]{1,5})", value)

    return match.group(1).lstrip("0") if match else ""


def is_direct_tax_law_question(question: str) -> bool:
    normalized = normalize_digits(question or "")
    return (
        "مالیاتهای مستقیم" in normalized.replace("‌", "")
        or "مالیات های مستقیم" in normalized.replace("‌", "")
        or "مالياتهاي مستقيم" in normalized
        or "قانون مالیات مستقیم" in normalized
    )


def format_rows(rows: list, source_note: str) -> str:
    blocks = []

    for index, row in enumerate(rows, 1):
        (
            article_no, article_title, body, article_url,
            record_type, law_title, law_url, status, date
        ) = row

        blocks.append(
            f"[نتیجه {index}]\n"
            f"سند: {law_title or 'عنوان نامشخص'}\n"
            f"شناسه ماده/بخش: {article_no or article_title or 'نامشخص'} "
            f"({record_type or 'نوع نامشخص'})\n"
            f"وضعیت ثبت‌شده در دیتاست: {status or 'نامشخص'} | "
            f"تاریخ: {date or 'نامشخص'}\n"
            f"متن استخراج‌شده: {(body or '')[:3500]}\n"
            f"منبع ماده: {article_url or 'ثبت نشده'}\n"
            f"منبع سند: {law_url or 'ثبت نشده'}"
        )

    return (
        source_note
        + "\n\n"
        + "\n\n".join(blocks)
        + "\n\nتوجه: این اطلاعات از snapshot گردآوری‌شده DOTIC است. "
        "تاریخ اصلاحیه و اعتبار جاری ماده باید جداگانه بررسی شود. "
        "هیچ منبع یا حکم قانونی را جعل نکن."
    )


def retrieve_law_context(
    question: str,
    db_path: Path | str | None = None,
    limit: int = 5,
) -> str:
    """Return source-attributed legal context without mixing unrelated laws."""

    path = Path(db_path) if db_path else DEFAULT_DB_PATH

    if not path.is_file():
        return (
            "پایگاه محلی قوانین ایران در دسترس نیست؛ "
            "هیچ ماده‌ای بازیابی نشده است."
        )

    question = question or ""
    article_number = extract_article_number(question)
    tax_question = is_direct_tax_law_question(question)

    tokens = list(dict.fromkeys(TOKEN_RE.findall(question)))
    tokens = [t for t in tokens if t not in STOPWORDS]

    try:
        with sqlite3.connect(
            f"file:{path.resolve()}?mode=ro", uri=True
        ) as db:

            if tax_question:
                law = db.execute(
                    "SELECT id, title FROM laws WHERE id = ?",
                    (TAX_LAW_ID,),
                ).fetchone()

                if not law:
                    return (
                        "رکورد قانون مالیات‌های مستقیم در پایگاه پیدا نشد."
                    )

                law_id = law[0]

                if article_number:
                    candidates = db.execute(
                        """
                        SELECT a.article_number, a.title, a.text,
                               a.source_url, a.record_type,
                               l.title, l.source_url,
                               l.law_status, l.date
                        FROM articles a
                        LEFT JOIN laws l ON l.id = a.law_id
                        WHERE a.law_id = ?
                        """,
                        (law_id,),
                    ).fetchall()

                    matches = [
                        row for row in candidates
                        if normalize_article_number(row[0])
                        == article_number.lstrip("0")
                    ]

                    if matches:
                        return format_rows(
                            matches[:1],
                            "ماده دقیقاً از قانون مالیات‌های مستقیم "
                            "بازیابی شد؛ تطبیق بر اساس شماره ماده و شناسه قانون."
                        )

                    return (
                        f"ماده {article_number} در رکورد قانون مالیات‌های "
                        "مستقیم پیدا نشد. از مواد قوانین دیگر به‌عنوان "
                        "جایگزین استفاده نکن."
                    )

                if not tokens:
                    return "عبارت جست‌وجو برای بازیابی کافی نیست."

                clauses = " OR ".join(
                    "a.text LIKE ?" for _ in tokens
                )
                score = " + ".join(
                    "CASE WHEN a.text LIKE ? THEN 1 ELSE 0 END"
                    for _ in tokens
                )
                params = [f"%{token}%" for token in tokens]

                rows = db.execute(
                    f"""
                    SELECT a.article_number, a.title, a.text,
                           a.source_url, a.record_type,
                           l.title, l.source_url,
                           l.law_status, l.date
                    FROM articles a
                    LEFT JOIN laws l ON l.id = a.law_id
                    WHERE a.law_id = ? AND ({clauses})
                    ORDER BY ({score}) DESC, length(a.text) ASC
                    LIMIT ?
                    """,
                    [law_id] + params + params
                    + [max(1, min(int(limit), 8))],
                ).fetchall()

                if not rows:
                    return (
                        "در قانون مالیات‌های مستقیم نتیجه‌ای برای "
                        "عبارت جست‌وجوشده پیدا نشد."
                    )

                return format_rows(
                    rows,
                    "نتایج فقط از قانون مالیات‌های مستقیم بازیابی شده‌اند."
                )

            if article_number:
                return (
                    f"شماره ماده {article_number} مشخص است، اما نام قانون "
                    "مشخص نشده است. برای جلوگیری از استناد به قانون اشتباه، "
                    "نام قانون را مشخص کن."
                )

            if not tokens:
                return "عبارت جست‌وجو برای بازیابی ماده قانونی کافی نیست."

            clauses = " OR ".join(
                "a.text LIKE ?" for _ in tokens
            )
            score = " + ".join(
                "CASE WHEN a.text LIKE ? THEN 1 ELSE 0 END"
                for _ in tokens
            )
            params = [f"%{token}%" for token in tokens]

            rows = db.execute(
                f"""
                SELECT a.article_number, a.title, a.text,
                       a.source_url, a.record_type,
                       l.title, l.source_url,
                       l.law_status, l.date
                FROM articles a
                LEFT JOIN laws l ON l.id = a.law_id
                WHERE {clauses}
                ORDER BY ({score}) DESC, length(a.text) ASC
                LIMIT ?
                """,
                params + params + [max(1, min(int(limit), 8))],
            ).fetchall()

    except sqlite3.Error:
        return (
            "خطا در خواندن پایگاه قوانین رخ داد؛ "
            "از استناد خودداری کن و موضوع را برای بررسی اعلام کن."
        )

    if not rows:
        return (
            "در پایگاه محلی ماده‌ای با واژه‌های جست‌وجوشده پیدا نشد؛ "
            "نبود نتیجه به معنی نبود حکم قانونی نیست."
        )

    return format_rows(
        rows,
        "نتایج از پایگاه محلی قوانین ایران بازیابی شده‌اند."
    )
