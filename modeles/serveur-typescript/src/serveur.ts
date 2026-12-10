/**
 * Serveur MCP « modele-typescript » : le même outil que le modèle Python,
 * écrit avec le SDK TypeScript v2 (@modelcontextprotocol/server).
 *
 * Ce fichier construit le serveur sans le démarrer : index.ts le branche sur
 * stdio, et les tests le branchent sur un transport en mémoire.
 */
import { lstat, readdir, readFile, realpath } from 'node:fs/promises';
import path from 'node:path';

import { McpServer } from '@modelcontextprotocol/server';
import * as z from 'zod';

export const NOM = 'modele-typescript';

const MARQUEURS = ['TODO', 'FIXME', 'HACK', 'XXX'] as const;
const DOSSIERS_IGNORES = new Set(['.git', 'node_modules', '.venv', 'venv', '__pycache__', 'dist',
  'build', 'target', '.idea', '.vscode', '.next', '.playwright-mcp']);
const TAILLE_MAX_FICHIER = 1_000_000;
const LONGUEUR_MAX_TEXTE = 160;

type Marqueur = { fichier: string; ligne: number; texte: string };

/** Erreur prévue : son message est renvoyé à Claude pour qu'il corrige sa demande. */
class ErreurOutil extends Error {}

function erreur(message: string) {
  return { content: [{ type: 'text' as const, text: message }], isError: true };
}

function dansLeProjet(racine: string, chemin: string): boolean {
  const relatif = path.relative(racine, chemin);
  return relatif === '' || (!relatif.startsWith('..') && !path.isAbsolute(relatif));
}

async function* fichiers(racine: string, dossier: string): AsyncGenerator<string> {
  const entrees = (await readdir(dossier, { withFileTypes: true }))
    .sort((a, b) => (a.name < b.name ? -1 : a.name > b.name ? 1 : 0));
  for (const entree of entrees) {
    const chemin = path.join(dossier, entree.name);
    if (entree.isSymbolicLink()) continue; // jamais de lien : il pourrait sortir du projet
    if (entree.isDirectory()) {
      if (!DOSSIERS_IGNORES.has(entree.name)) yield* fichiers(racine, chemin);
    } else if (entree.isFile()) {
      if ((await lstat(chemin)).size <= TAILLE_MAX_FICHIER) yield chemin;
    }
  }
}

async function chercher(racine: string, marqueur: string, dossier: string): Promise<Marqueur[]> {
  const trouves: Marqueur[] = [];
  for await (const fichier of fichiers(racine, dossier)) {
    const contenu = await readFile(fichier);
    if (contenu.includes(0)) continue; // fichier binaire
    contenu.toString('utf8').split(/\r?\n/).forEach((ligne, i) => {
      if (ligne.includes(marqueur)) {
        trouves.push({
          fichier: path.relative(racine, fichier).split(path.sep).join('/'),
          ligne: i + 1,
          texte: ligne.trim().slice(0, LONGUEUR_MAX_TEXTE),
        });
      }
    });
  }
  return trouves;
}

async function dossierCible(racine: string, dossier: string): Promise<string> {
  const cible = path.resolve(racine, dossier);
  if (!dansLeProjet(racine, cible)) {
    throw new ErreurOutil('Le dossier doit être à l\'intérieur du projet. '
      + 'Donne un chemin relatif sans « .. », par exemple src ou backend/src.');
  }
  try {
    const reel = await realpath(cible);
    if (dansLeProjet(racine, reel) && (await lstat(reel)).isDirectory()) return reel;
  } catch {
    // dossier absent : même message ci-dessous
  }
  throw new ErreurOutil(`Dossier introuvable dans le projet : ${dossier}. `
    + 'Donne un chemin relatif à la racine du projet, ou laisse vide pour tout le projet.');
}

export async function creerServeur(racineDemandee?: string): Promise<McpServer> {
  // Claude Code place CLAUDE_PROJECT_DIR dans l'environnement du serveur.
  const racine = await realpath(racineDemandee ?? process.env.CLAUDE_PROJECT_DIR ?? process.cwd());

  const serveur = new McpServer(
    { name: NOM, version: '1.0.0' },
    { instructions: 'Marqueurs TODO, FIXME, HACK et XXX du projet courant, en lecture seule. Ne modifie aucun fichier.' },
  );

  serveur.registerTool(
    'chercher_marqueurs',
    {
      description: 'Cherche les marqueurs TODO, FIXME, HACK ou XXX dans les fichiers du projet (lecture seule).\n\n'
        + 'Renvoie le fichier, le numéro de ligne et le texte de chaque marqueur. Ignore .git, node_modules, '
        + '.venv, dist, build, target et les fichiers de plus de 1 Mo. Si le résultat est tronqué, relance avec '
        + 'un dossier plus précis plutôt qu\'avec une limite plus grande.',
      inputSchema: z.object({
        marqueur: z.enum(MARQUEURS).default('TODO').describe('Le marqueur à chercher.'),
        dossier: z.string().regex(/^[A-Za-z0-9_./-]*$/).max(200).default('')
          .describe('Dossier relatif à la racine du projet, par exemple src. Vide pour tout le projet.'),
        limite: z.number().int().min(1).max(200).default(50).describe('Nombre maximal de lignes renvoyées.'),
      }),
      outputSchema: z.object({
        total: z.number(),
        affiches: z.number(),
        tronque: z.boolean(),
        marqueurs: z.array(z.object({ fichier: z.string(), ligne: z.number(), texte: z.string() })),
        conseil: z.string(),
      }),
      annotations: { readOnlyHint: true, destructiveHint: false, idempotentHint: true, openWorldHint: false },
    },
    async ({ marqueur, dossier, limite }) => {
      try {
        const trouves = await chercher(racine, marqueur, await dossierCible(racine, dossier));
        const affiches = trouves.slice(0, limite);
        const tronque = trouves.length > limite;
        const sortie = {
          total: trouves.length,
          affiches: affiches.length,
          tronque,
          marqueurs: affiches,
          conseil: tronque ? `${trouves.length - limite} résultats non affichés : précise le dossier.` : '',
        };
        // Journaux : TOUJOURS sur stderr (console.error), jamais console.log.
        console.error(`${marqueur} dans ${dossier || '.'} : ${trouves.length} trouvés`);
        return { content: [{ type: 'text', text: JSON.stringify(sortie) }], structuredContent: sortie };
      } catch (e) {
        if (e instanceof ErreurOutil) return erreur(e.message);
        console.error('erreur imprévue :', e); // le détail reste dans les journaux
        return erreur('Erreur imprévue du serveur. Les détails sont dans ses journaux.');
      }
    },
  );

  return serveur;
}
