import sqlite3
import subprocess
from pathlib import Path


def test_build_db_creates_fts_database(tmp_path):
    scraped = tmp_path / "scraped"
    scraped.mkdir()
    (scraped / "hello.md").write_text("# Hello\n\nAlpha beta gamma", encoding="utf-8")
    (scraped / "._junk.md").write_text("# Junk\n\nshould not import", encoding="utf-8")
    out = tmp_path / "data" / "db" / "docs.sqlite"

    subprocess.run(
        ["python3", "scripts/build_db.py", "--scraped-dir", str(scraped), "--output", str(out)],
        cwd=Path(__file__).resolve().parents[1],
        check=True,
    )

    con = sqlite3.connect(out)
    try:
        count = con.execute("select count(*) from pages").fetchone()[0]
        assert count == 1
        rows = con.execute(
            "select pages.path from pages_fts join pages on pages_fts.rowid = pages.id where pages_fts match ?",
            ("alpha",),
        ).fetchall()
        assert rows == [("hello.md",)]
    finally:
        con.close()
