/**
 * Point d'entrée : démarre le serveur sur stdio, comme Claude Code le lance.
 * En stdio, la sortie standard porte le protocole : n'utilise jamais console.log,
 * seulement console.error. Un process.stdout.write sans retour à la ligne colle
 * son texte au message suivant, qui est alors perdu.
 */
import { StdioServerTransport } from '@modelcontextprotocol/server/stdio';

import { creerServeur } from './serveur.js';

const serveur = await creerServeur();
await serveur.connect(new StdioServerTransport());
console.error('serveur prêt sur stdio');
