# Bloc à copier dans le CLAUDE.md d'un projet qui utilise des serveurs MCP

> Copie la section ci-dessous dans le `CLAUDE.md` de ton projet et adapte les noms.
> Ces consignes guident Claude ; elles ne remplacent pas les permissions de `.claude/settings.json`, qui, elles, bloquent.

---

## Serveurs MCP du projet

- `mon-serveur` (`mcp-servers/mon-serveur/`) : <ce qu'il fait, en une ligne>. Lecture seule.
- `playwright` : navigateur, pour vérifier l'interface sur `http://localhost:3000`.

### Règles

- **Navigateur** : utiliser uniquement les outils `mcp__playwright__`. S'ils sont indisponibles ou refusés, s'arrêter et le signaler. Ne jamais écrire ni lancer de script Playwright, Puppeteer ou `curl` à la place.
- **Outil refusé** : si un outil MCP est refusé par une permission, ne pas chercher un autre outil ou une commande qui obtient le même résultat. S'arrêter et demander.
- **Secrets** : ne jamais demander, afficher ni écrire une clé d'API, un mot de passe ou un jeton. Les clés des serveurs MCP sont installées par l'utilisateur dans son terminal (`configurer-cle.sh`), jamais dans la conversation.
- **Ce que le résultat ne prouve pas** : quand un outil MCP annonce une limite dans sa description (sandbox, annotations seules, résultat tronqué), la répéter dans la réponse.
- **Modifier un serveur MCP** : lancer ses tests (`.venv/bin/python -m pytest` ou `npm test`) et l'essai stdio (`essai.py`) avant de dire que c'est fini. Rappeler à l'utilisateur de reconnecter le serveur avec `/mcp`.
