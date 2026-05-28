#!/usr/bin/env python3
"""Build a local FTS5 SQLite database from scraped Markdown files."""
from __future__ import annotations

import argparse
import hashlib
import os
import re
import sqlite3
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Page:
    path: str
    title: str
    content: str
    sha256: str


def is_real_markdown(path: Path) -> bool:
    parts = set(path.parts)
    if "__MACOSX" in parts:
        return False
    if path.name.startswith("._"):
        return False
    return path.suffix.lower() == ".md"


def title_from_markdown(path: Path, content: str) -> str:
    for line in content.splitlines():
        m = re.match(r"^#\s+(.+?)\s*$", line)
        if m:
            return m.group(1).strip()
    return path.stem.replace("-", " ").replace("_", " ").strip() or path.name


def collect_pages(scraped_dir: Path) -> list[Page]:
    pages: list[Page] = []
    for path in sorted(scraped_dir.rglob("*.md")):
        if not is_real_markdown(path):
            continue
        content = path.read_text(encoding="utf-8", errors="replace")
        rel = path.relative_to(scraped_dir).as_posix()
        # ZIPs from macOS may contain a nested scraped/ root. Keep paths stable but not absolute.
        if rel.startswith("scraped/"):
            rel = rel[len("scraped/") :]
        pages.append(
            Page(
                path=rel,
                title=title_from_markdown(path, content),
                content=content,
                sha256=hashlib.sha256(content.encode("utf-8")).hexdigest(),
            )
        )
    return pages


def build_db(scraped_dir: Path, output_db: Path) -> int:
    pages = collect_pages(scraped_dir)
    if not pages:
        raise SystemExit(f"No Markdown files found under {scraped_dir}")

    output_db.parent.mkdir(parents=True, exist_ok=True)
    if output_db.exists():
        output_db.unlink()

    con = sqlite3.connect(output_db)
    try:
        con.execute("PRAGMA journal_mode=WAL")
        con.execute("PRAGMA synchronous=NORMAL")
        con.executescript(
            """
            CREATE TABLE pages (
                id INTEGER PRIMARY KEY,
                path TEXT NOT NULL UNIQUE,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                sha256 TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE VIRTUAL TABLE pages_fts USING fts5(
                title,
                content,
                path UNINDEXED,
                content='pages',
                content_rowid='id',
                tokenize='unicode61 remove_diacritics 2'
            );

            CREATE TRIGGER pages_ai AFTER INSERT ON pages BEGIN
                INSERT INTO pages_fts(rowid, title, content, path)
                VALUES (new.id, new.title, new.content, new.path);
            END;
            """
        )
        con.executemany(
            "INSERT INTO pages(path, title, content, sha256) VALUES (?, ?, ?, ?)",
            [(p.path, p.title, p.content, p.sha256) for p in pages],
        )
        con.execute("PRAGMA optimize")
        con.commit()
    finally:
        con.close()

    # Ensure no WAL/SHM sidecars remain for deployment.
    for suffix in ("-wal", "-shm"):
        sidecar = Path(str(output_db) + suffix)
        if sidecar.exists():
            sidecar.unlink()
    return len(pages)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--scraped-dir", default="scraped")
    parser.add_argument("--output", default="data/db/docs.sqlite")
    args = parser.parse_args()

    count = build_db(Path(args.scraped_dir), Path(args.output))
    print(f"Built {args.output} with {count} pages")


if __name__ == "__main__":
    main()
