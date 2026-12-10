# Aide-mémoire MCP pour Claude Code

## Brancher

```bash
claude mcp add <nom> -- <commande> [args]                     # stdio, portée local (défaut)
claude mcp add --scope project <nom> -- npx -y paquet@1.2.3     # partagé, dans .mcp.json
claude mcp add --scope user --transport http <nom> <url>        # distant, tous tes projets
claude mcp add --transport http <nom> <url> --header "Authorization: Bearer $JETON"
claude mcp add-json <nom> '<json>'
claude mcp list | get <nom> | remove <nom>
claude mcp reset-project-choices                               # oublier les approbations
```

Dans une session : `/mcp` (état, outils, reconnexion, authentification).

| Portée | Fichier | Pour |
|---|---|---|
| `local` (défaut) | `~/.claude.json`, entrée du projet | toi, ce projet |
| `project` | `.mcp.json` (versionné) | l'équipe |
| `user` | `~/.claude.json`, global | toi, partout |

Priorité : local > project > user > plugins > connecteurs claude.ai. L'entrée gagnante est prise **entière**.

## `.mcp.json`

```json
{
  "mcpServers": {
    "mon-serveur": {
      "command": "${CLAUDE_PROJECT_DIR:-.}/mcp-servers/mon-serveur/.venv/bin/python",
      "args": ["${CLAUDE_PROJECT_DIR:-.}/mcp-servers/mon-serveur/server.py"],
      "env": { "MA_CLE": "${MA_CLE}" },
      "timeout": 20000
    },
    "distant": { "type": "http", "url": "https://…/mcp", "headers": { "Authorization": "Bearer ${JETON}" } }
  }
}
```

- `${VAR}` et `${VAR:-défaut}` dans `command`, `args`, `env`, `url`, `headers`. Variable absente sans défaut : laissée telle quelle.
- `CLAUDE_PROJECT_DIR` : fourni **au serveur** ; dans `.mcp.json`, toujours `${CLAUDE_PROJECT_DIR:-.}`.
- `url` sans `"type": "http"` = lu comme stdio = erreur.
- Paquets `npx` **épinglés**. `sse` obsolète.

## Permissions

```json
{ "permissions": { "allow": ["mcp__srv__lire"], "ask": ["mcp__srv__modifier"], "deny": ["mcp__srv__executer"] } }
```

- Ordre : **deny → ask → allow**, la première qui correspond décide.
- `mcp__srv` = `mcp__srv__*` = tout le serveur. Joker en `allow` seulement après `mcp__srv__`.
- **Pas de parenthèses** pour MCP (règle ignorée). Point / espace du nom de serveur → `_`.
- `allow` du fichier partagé : actif après confiance du dossier. `deny`/`ask` : tout de suite.
- **Une règle protège un outil, pas une capacité.**

## Limites

| | |
|---|---|
| `MCP_TIMEOUT`, `MCP_TOOL_TIMEOUT` | délais de démarrage, d'appel (ms) |
| 10 000 tokens | avertissement |
| 25 000 tokens | maximum par défaut (`MAX_MCP_OUTPUT_TOKENS`) |
| 50 000 caractères | résultat rangé dans un fichier |
| 4 096 / 16 384 caractères | coupure des instructions et descriptions (chargées d'emblée / par recherche) |

## SDK Python (`mcp` 2.x, Python ≥ 3.10)

```python
from typing import Annotated, Literal
from pydantic import Field
from typing_extensions import TypedDict          # pas typing !
from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations

mcp = MCPServer("nom", instructions="…")

@mcp.tool(annotations=ToolAnnotations(read_only_hint=True, idempotent_hint=True),
          meta={"anthropic/maxResultSizeChars": 100_000})   # ou {"anthropic/requiresUserInteraction": True}
def outil(x: Annotated[str, Field(description="…", pattern=r"^…$")]) -> MonTypedDict:
    """Description : mots de recherche d'abord, limite, lecture seule."""
    raise ToolError("Ce qui ne va pas. Quoi faire.")

@mcp.resource("schema://chemin")      # → @nom:schema://chemin
@mcp.prompt()                         # → /mcp__nom__prompt
mcp.run()                             # stdio
```

Journaux : `logging` sur **stderr**. Jamais rien sur stdout.

## SDK TypeScript (`@modelcontextprotocol/server` 2.x, Node ≥ 20)

```typescript
const s = new McpServer({ name: 'nom', version: '1.0.0' }, { instructions: '…' });
s.registerTool('outil', { description, inputSchema: z.object({…}), outputSchema: z.object({…}), annotations }, async (args) =>
  ({ content: [{ type: 'text', text: JSON.stringify(o) }], structuredContent: o }));   // erreur : { content, isError: true }
await s.connect(new StdioServerTransport());
```

## Tester

```python
async with Client(server.mcp) as c:                     # en mémoire
async with Client(StdioServerParameters(command=…, args=[…], env=…)) as c:   # vrai processus
r = await c.call_tool("outil", {...}); r.is_error, r.structured_content, r.content[0].text
```

```bash
npx @modelcontextprotocol/inspector .venv/bin/python server.py
python3 outils/verifier-mcp.py <projet>
```

**Un test doit pouvoir échouer. Le diff, pas le résumé.**

## Les 7 règles d'un bon outil

1. Une intention. 2. Lecture ≠ écriture. 3. Entrées étroites. 4. Sortie filtrée et bornée (`total`, `tronque`, `conseil`). 5. Description : mots de recherche, limite, « lecture seule ». 6. Erreurs = consignes. 7. Ce que Claude refait toujours va dans l'outil.

## La grille

Interdit → aucun outil. Secret → MCP (ou skill + script). État → MCP. CLI connu → CLI + permissions. Sinon → MCP ou skill + script. Méthode → skill. Fait → `CLAUDE.md`.

## Les outils de ce dépôt

```bash
outils/nouveau-serveur.sh <nom> <projet> [--modele python|api|typescript] [--brancher local|project]
outils/preparer-serveurs.sh <projet> [--tests]
python3 outils/verifier-mcp.py <projet>
```
