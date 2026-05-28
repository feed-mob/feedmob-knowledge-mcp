# feedmob-knowledge-mcp

Streamable HTTP MCP server for FeedMob documentation backed by a local SQLite FTS5 database.

## Build database

```bash
python3 scripts/build_db.py --scraped-dir scraped --output data/db/docs.sqlite
```

`./scraped/` is intentionally gitignored. Commit only `data/db/docs.sqlite`.

## Run locally

```bash
npm ci
npm run build
HOST=0.0.0.0 PORT=3000 AUTH_MODE=none node --experimental-sqlite dist/http.js
curl http://127.0.0.1:3000/health
```

MCP endpoint: `POST /mcp`

Tools:
- `search_docs`
- `get_page`

## Docker

```bash
docker build -t feedmob-knowledge-mcp .
docker run --rm -p 3000:3000 -e AUTH_MODE=none -e HOST=0.0.0.0 -e PORT=3000 feedmob-knowledge-mcp
```

The runtime image installs `curl` because Coolify health checks need it and `node:24-slim` does not include it by default.
