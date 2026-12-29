"""Import the DOTIC Parquet snapshot into a local SQLite database for Maryam.

Run from the IranTaxScraper environment where pyarrow is installed:
python ../scripts/import_iran_tax_parquet.py --source data/dotic
"""
import argparse
import json
import sqlite3
from pathlib import Path

import pyarrow.parquet as pq

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT = PROJECT_ROOT / "data" / "iran_tax.sqlite3"


def import_dataset(source_dir: Path, output_path: Path) -> tuple[int, int]:
    laws_path = source_dir / "laws.parquet"
    articles_path = source_dir / "articles.parquet"
    if not laws_path.is_file() or not articles_path.is_file():
        raise FileNotFoundError(
            f"هر دو فایل laws.parquet و articles.parquet باید در {source_dir} باشند."
        )

    laws = pq.read_table(laws_path).to_pylist()
    articles = pq.read_table(articles_path).to_pylist()
    law_map = {row["id"]: row for row in laws}

    output_path.parent.mkdir(parents=True, exist_ok=True)
    if output_path.exists():
        output_path.unlink()

    with sqlite3.connect(output_path) as db:
        db.execute("PRAGMA journal_mode=DELETE")
        db.execute("""
            CREATE TABLE laws (
                id TEXT PRIMARY KEY,
                title TEXT,
                source_url TEXT,
                law_status TEXT,
                date TEXT,
                date_issued TEXT
            )
        """)
        db.execute("""
            CREATE TABLE articles (
                id TEXT PRIMARY KEY,
                law_id TEXT,
                article_number TEXT,
                title TEXT,
                text TEXT NOT NULL,
                source_url TEXT,
                record_type TEXT
            )
        """)
        db.execute("CREATE INDEX idx_articles_law_id ON articles(law_id)")
        db.execute("CREATE INDEX idx_articles_type ON articles(record_type)")

        db.executemany(
            "INSERT OR REPLACE INTO laws VALUES (?, ?, ?, ?, ?, ?)",
            [
                (
                    row.get("id"),
                    row.get("title"),
                    row.get("source_url"),
                    row.get("law_status"),
                    row.get("date"),
                    row.get("date_issued"),
                )
                for row in laws
            ],
        )
        db.executemany(
            "INSERT OR REPLACE INTO articles VALUES (?, ?, ?, ?, ?, ?, ?)",
            [
                (
                    row.get("id"),
                    row.get("law_id"),
                    row.get("article_number"),
                    row.get("title"),
                    row.get("text") or "",
                    row.get("source_url"),
                    row.get("record_type"),
                )
                for row in articles
                if row.get("text") and row.get("text").strip()
            ],
        )
        db.execute("CREATE INDEX idx_articles_number ON articles(article_number)")
        db.commit()
        article_count = db.execute("SELECT COUNT(*) FROM articles").fetchone()[0]
        law_count = db.execute("SELECT COUNT(*) FROM laws").fetchone()[0]

    return law_count, article_count


def main():
    parser = argparse.ArgumentParser(description="Import Iran laws Parquet files for Maryam.")
    parser.add_argument("--source", type=Path, default=Path("data/dotic"))
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    law_count, article_count = import_dataset(args.source, args.output)
    print(f"Imported laws: {law_count}")
    print(f"Imported non-empty articles/sections: {article_count}")
    print(f"SQLite database: {args.output.resolve()}")


if __name__ == "__main__":
    main()
