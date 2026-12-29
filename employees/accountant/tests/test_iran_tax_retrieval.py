import sqlite3
import tempfile
import unittest
from pathlib import Path

from employees.accountant.knowledge.iran_tax.retrieval import retrieve_law_context


class IranTaxRetrievalTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp.name) / "iran_tax.sqlite3"
        with sqlite3.connect(self.db_path) as db:
            db.executescript("""
                CREATE TABLE laws (
                    id TEXT PRIMARY KEY, title TEXT, source_url TEXT,
                    law_status TEXT, date TEXT, date_issued TEXT
                );
                CREATE TABLE articles (
                    id TEXT PRIMARY KEY, law_id TEXT, article_number TEXT,
                    title TEXT, text TEXT, source_url TEXT, record_type TEXT
                );
            """)
            db.execute(
                "INSERT INTO laws VALUES (?, ?, ?, ?, ?, ?)",
                ("law-1", "قانون آزمایشی مالیات", "https://example.test/law", "unknown", None, None),
            )
            db.execute(
                "INSERT INTO articles VALUES (?, ?, ?, ?, ?, ?, ?)",
                ("a-1", "law-1", "ماده ۱۰", "ماده ۱۰", "مودی مکلف به پرداخت مالیات است.", "https://example.test/article", "article"),
            )

    def tearDown(self):
        self.temp.cleanup()

    def test_retrieval_returns_article_and_source(self):
        result = retrieve_law_context("تکلیف مودی برای پرداخت مالیات چیست", self.db_path)
        self.assertIn("قانون آزمایشی مالیات", result)
        self.assertIn("ماده ۱۰", result)
        self.assertIn("https://example.test/article", result)
        self.assertIn("منبع ثانویه/آزمایشی", result)

    def test_missing_database_is_reported_without_claiming_retrieval(self):
        result = retrieve_law_context("مالیات", self.db_path.parent / "missing.sqlite3")
        self.assertIn("در دسترس نیست", result)
        self.assertIn("هیچ ماده‌ای", result)

    def test_no_match_does_not_claim_law_absence(self):
        result = retrieve_law_context("قرارداد اجاره", self.db_path)
        self.assertIn("نبود نتیجه به معنی نبود حکم قانونی نیست", result)


if __name__ == "__main__":
    unittest.main()
