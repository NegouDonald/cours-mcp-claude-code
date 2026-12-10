# Modèle : serveur MCP local en TypeScript

Le même outil que le modèle Python (`chercher_marqueurs`), écrit avec le **SDK TypeScript v2** : `@modelcontextprotocol/server` 2.5 (ESM, `zod` 4), Node 20 ou plus.

```
modele-typescript/
├── src/serveur.ts       ← construit le serveur (outil, schémas, annotations)
├── src/index.ts         ← le démarre sur stdio
├── src/serveur.test.ts  ← tests : client en mémoire + vrai lancement en stdio
├── src/essai.ts         ← essai manuel en stdio
├── package.json, package-lock.json, tsconfig.json
```

> Le paquet `@modelcontextprotocol/sdk` (version 1.x) est l'ancienne ligne. Les exemples que tu trouveras en ligne avec `server.tool(...)` ou `import ... from "@modelcontextprotocol/sdk/server/mcp.js"` sont écrits pour elle. Ce modèle utilise la v2 : `registerTool` et `inputSchema: z.object({...})`.

## Installer, tester, essayer

```bash
npm ci                  # installe les versions exactes du package-lock.json
npm test                # compile puis lance les 7 tests
npm run essai           # liste les outils
npm run essai -- chercher_marqueurs '{"marqueur": "FIXME"}'
npx @modelcontextprotocol/inspector node dist/index.js
```

## Brancher dans Claude Code

```bash
npm run build
claude mcp add mon-serveur -- node "$PWD/mcp-servers/mon-serveur/dist/index.js"
```

En portée `project`, dans `.mcp.json` :

```json
{
  "mcpServers": {
    "mon-serveur": {
      "command": "node",
      "args": ["${CLAUDE_PROJECT_DIR:-.}/mcp-servers/mon-serveur/dist/index.js"]
    }
  }
}
```

`dist/` n'est pas versionné : chacun lance `npm ci && npm run build` (ou `outils/preparer-serveurs.sh` du cours).

## Les différences avec Python à connaître

| Sujet | Python (`mcp` 2.x) | TypeScript (`@modelcontextprotocol/server` 2.x) |
|---|---|---|
| Déclarer un outil | `@mcp.tool()` sur une fonction ; la docstring devient la description | `server.registerTool('nom', { description, inputSchema, outputSchema, annotations }, async (args) => …)` |
| Schéma d'entrée | annotations de type + `Field(...)` | `z.object({...})` |
| Sortie structurée | type de retour `TypedDict` | `outputSchema` + `structuredContent` dans la réponse |
| Erreur pour Claude | `raise ToolError("…")` | `return { content: [...], isError: true }` |
| Sortie standard | détournée vers stderr pendant le service | **aucune protection** : un `console.log` fait une ligne parasite, un `process.stdout.write` sans retour à la ligne fait perdre la réponse suivante |
