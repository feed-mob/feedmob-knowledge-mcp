import { existsSync } from 'node:fs';
import { resolve } from 'node:path';
import { DatabaseSync } from 'node:sqlite';

export type SearchResult = {
  path: string;
  title: string;
  snippet: string;
  score: number;
};

export type Page = {
  path: string;
  title: string;
  content: string;
  sha256: string;
};

function quoteFtsTerm(term: string): string | null {
  const cleaned = term.trim().replace(/"/g, '""');
  return cleaned.length > 0 ? `"${cleaned}"` : null;
}

export function toFtsQuery(query: string): string {
  const terms = query
    .split(/\s+/)
    .map(quoteFtsTerm)
    .filter((term): term is string => term !== null);
  if (terms.length === 0) {
    throw new Error('query must contain at least one non-space term');
  }
  return terms.join(' AND ');
}

export class DocsDb {
  private db: DatabaseSync;

  constructor(dbPath = process.env.DOCS_DB_PATH ?? 'data/db/docs.sqlite') {
    const resolved = resolve(dbPath);
    if (!existsSync(resolved)) {
      throw new Error(`docs database not found at ${resolved}`);
    }
    this.db = new DatabaseSync(resolved, { readOnly: true });
  }

  searchDocs(query: string, limit = 10): SearchResult[] {
    const safeLimit = Math.max(1, Math.min(Math.trunc(limit || 10), 50));
    const ftsQuery = toFtsQuery(query);
    const stmt = this.db.prepare(`
      SELECT
        pages.path AS path,
        pages.title AS title,
        snippet(pages_fts, 1, '[', ']', '…', 32) AS snippet,
        bm25(pages_fts) AS score
      FROM pages_fts
      JOIN pages ON pages_fts.rowid = pages.id
      WHERE pages_fts MATCH ?
      ORDER BY score
      LIMIT ?
    `);
    return stmt.all(ftsQuery, safeLimit) as SearchResult[];
  }

  getPage(path: string): Page | null {
    const normalized = path.replace(/^scraped\//, '').replace(/^\/+/, '');
    const stmt = this.db.prepare('SELECT path, title, content, sha256 FROM pages WHERE path = ?');
    return (stmt.get(normalized) as Page | undefined) ?? null;
  }

  close(): void {
    this.db.close();
  }
}
