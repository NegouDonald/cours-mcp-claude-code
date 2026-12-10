/**
 * Essai manuel : lance dist/index.js en stdio, comme Claude Code.
 *
 *   npm run essai                                         # liste les outils
 *   npm run essai -- chercher_marqueurs '{"marqueur": "FIXME"}'
 */
import path from 'node:path';
import { fileURLToPath } from 'node:url';

import { Client } from '@modelcontextprotocol/client';
import { StdioClientTransport } from '@modelcontextprotocol/client/stdio';

const [outil, json] = process.argv.slice(2);
const index = path.join(path.dirname(fileURLToPath(import.meta.url)), 'index.js');

const client = new Client({ name: 'essai', version: '1.0.0' });
await client.connect(new StdioClientTransport({
  command: process.execPath,
  args: [index],
  env: { ...process.env, CLAUDE_PROJECT_DIR: process.env.CLAUDE_PROJECT_DIR ?? process.cwd() } as Record<string, string>,
}));

if (!outil) {
  for (const t of (await client.listTools()).tools) {
    const lecture = t.annotations?.readOnlyHint ? 'lecture seule' : 'peut modifier';
    console.log(`${t.name}  [${lecture}]  ${(t.description ?? '').split('\n')[0]}`);
  }
} else {
  const r = await client.callTool({ name: outil, arguments: json ? JSON.parse(json) : {} });
  console.log(r.isError ? 'ERREUR' : 'OK');
  console.log(r.structuredContent ? JSON.stringify(r.structuredContent, null, 2) : JSON.stringify(r.content, null, 2));
  process.exitCode = r.isError ? 1 : 0;
}
await client.close();
