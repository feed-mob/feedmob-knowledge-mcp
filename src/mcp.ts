import { McpServer } from '@modelcontextprotocol/sdk/server/mcp.js';
import { z } from 'zod';
import { DocsDb } from './db.js';

export function createServer(): McpServer {
  const server = new McpServer({
    name: 'feedmob-knowledge-mcp',
    version: '0.1.0',
  });

  server.registerTool(
    'search_docs',
    {
      title: 'Search FeedMob docs',
      description: 'Search the FeedMob documentation SQLite FTS5 index.',
      inputSchema: {
        query: z.string().min(1).describe('Search query.'),
        limit: z.number().int().min(1).max(50).default(10).describe('Maximum number of results.'),
      },
    },
    async ({ query, limit }) => {
      const db = new DocsDb();
      try {
        const results = db.searchDocs(query, limit);
        return {
          content: [
            {
              type: 'text',
              text: JSON.stringify({ results }, null, 2),
            },
          ],
        };
      } finally {
        db.close();
      }
    },
  );

  server.registerTool(
    'get_page',
    {
      title: 'Get FeedMob doc page',
      description: 'Fetch a full Markdown page by path from the docs database.',
      inputSchema: {
        path: z.string().min(1).describe('Page path returned by search_docs.'),
      },
    },
    async ({ path }) => {
      const db = new DocsDb();
      try {
        const page = db.getPage(path);
        if (!page) {
          return {
            isError: true,
            content: [{ type: 'text', text: `Page not found: ${path}` }],
          };
        }
        return {
          content: [
            {
              type: 'text',
              text: JSON.stringify(page, null, 2),
            },
          ],
        };
      } finally {
        db.close();
      }
    },
  );

  return server;
}
