/**
 * Tests : un client MCP en mémoire appelle le vrai serveur.
 * Lancer : npm test
 */
import assert from 'node:assert/strict';
import { mkdir, mkdtemp, writeFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { before, test } from 'node:test';
import { fileURLToPath } from 'node:url';

import { Client } from '@modelcontextprotocol/client';
import { StdioClientTransport } from '@modelcontextprotocol/client/stdio';
import { InMemoryTransport } from '@modelcontextprotocol/server';

import { creerServeur } from './serveur.js';

let projet = '';

before(async () => {
  projet = await mkdtemp(path.join(tmpdir(), 'projet-'));
  await mkdir(path.join(projet, 'src'));
  await mkdir(path.join(projet, 'node_modules'));
  await writeFile(path.join(projet, 'src', 'a.ts'), 'const x = 1; // TODO renommer\n// FIXME bug\n');
  await writeFile(path.join(projet, 'src', 'b.ts'), Array.from({ length: 30 }, (_, i) => `// TODO ${i}`).join('\n'));
  await writeFile(path.join(projet, 'node_modules', 'lib.js'), '// TODO ignoré');
  await writeFile(path.join(projet, 'image.bin'), Buffer.from([0xff, 0x00, 0x54, 0x4f, 0x44, 0x4f]));
});

async function client(): Promise<Client> {
  const serveur = await creerServeur(projet);
  const [cote_client, cote_serveur] = InMemoryTransport.createLinkedPair();
  await serveur.connect(cote_serveur);
  const c = new Client({ name: 'tests', version: '1.0.0' });
  await c.connect(cote_client);
  return c;
}

async function appeler(args: Record<string, unknown>) {
  const c = await client();
  try {
    return await c.callTool({ name: 'chercher_marqueurs', arguments: args });
  } finally {
    await c.close();
  }
}

test('outil déclaré avec schémas et annotations', async () => {
  const c = await client();
  const { tools } = await c.listTools();
  await c.close();
  assert.equal(tools.length, 1);
  assert.equal(tools[0].name, 'chercher_marqueurs');
  assert.equal(tools[0].annotations?.readOnlyHint, true);
  assert.ok(tools[0].outputSchema, 'sans schéma de sortie, Claude reçoit du texte');
});

test('trouve les marqueurs et ignore node_modules et binaires', async () => {
  const r = await appeler({ marqueur: 'FIXME' });
  assert.ok(!r.isError);
  assert.deepEqual((r.structuredContent as any).marqueurs, [{ fichier: 'src/a.ts', ligne: 2, texte: '// FIXME bug' }]);
});

test('sortie bornée avec conseil', async () => {
  const r = await appeler({ limite: 5 });
  const s = r.structuredContent as any;
  assert.equal(s.total, 31);
  assert.equal(s.affiches, 5);
  assert.equal(s.tronque, true);
  assert.match(s.conseil, /précise le dossier/);
});

test('refuse de sortir du projet', async () => {
  const r = await appeler({ dossier: '../' });
  assert.equal(r.isError, true);
  assert.match((r.content as any)[0].text, /intérieur du projet/);
});

test('dossier inconnu : dit quoi corriger', async () => {
  const r = await appeler({ dossier: 'inexistant' });
  assert.equal(r.isError, true);
  assert.match((r.content as any)[0].text, /Dossier introuvable/);
});

test('entrée hors schéma refusée', async () => {
  assert.equal((await appeler({ marqueur: 'NOTE' })).isError, true);
  assert.equal((await appeler({ limite: 1000 })).isError, true);
});

test('démarre en stdio comme dans Claude Code', async () => {
  const index = path.join(path.dirname(fileURLToPath(import.meta.url)), 'index.js');
  const c = new Client({ name: 'tests', version: '1.0.0' });
  await c.connect(new StdioClientTransport({
    command: process.execPath,
    args: [index],
    env: { ...process.env, CLAUDE_PROJECT_DIR: projet } as Record<string, string>,
    stderr: 'ignore',
  }));
  const r = await c.callTool({ name: 'chercher_marqueurs', arguments: { marqueur: 'FIXME' } });
  await c.close();
  assert.ok(!r.isError);
  assert.equal((r.structuredContent as any).total, 1);
});
