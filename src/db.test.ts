import * as assert from 'node:assert/strict';
import { test } from 'node:test';
import { DocsDb, toFtsQuery } from './db.js';

test('toFtsQuery quotes terms and joins them with AND', () => {
  assert.equal(toFtsQuery('campaign report'), '"campaign" AND "report"');
});

test('DocsDb searches and fetches pages', () => {
  const db = new DocsDb('data/db/docs.sqlite');
  try {
    const results = db.searchDocs('campaign', 3);
    assert.ok(results.length > 0);
    assert.ok(results[0].path.length > 0);
    const page = db.getPage(results[0].path);
    assert.ok(page);
    assert.equal(page.path, results[0].path);
    assert.ok(page.content.length > 0);
  } finally {
    db.close();
  }
});
