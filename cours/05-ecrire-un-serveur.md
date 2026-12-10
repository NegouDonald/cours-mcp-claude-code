# 5. Écrire un serveur

> **Objectif :** écrire un serveur MCP local en Python (et savoir lire son équivalent TypeScript), en connaissant chaque pièce et chaque piège.

Le code complet et testé est dans [`modeles/serveur-python/server.py`](../modeles/serveur-python/server.py). Ce chapitre l'explique pièce par pièce.

## 5.1 Démarrer en une commande

```bash
outils/nouveau-serveur.sh mon-serveur ~/projets/mon-app
```

Le script copie le modèle dans `mcp-servers/mon-serveur/`, crée l'environnement Python, installe le SDK, lance les tests et t'affiche la commande pour brancher le serveur. À la main :

```bash
python3 -m venv .venv
.venv/bin/pip install "mcp>=2.3,<3"
```

Le SDK Python `mcp` version 2 demande **Python 3.10 ou plus**.

## 5.2 Le plus petit serveur utile

```python
import logging, sys
from typing import Annotated
from pydantic import Field
from typing_extensions import TypedDict
from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations

logging.basicConfig(stream=sys.stderr, level=logging.INFO)

mcp = MCPServer("mon-serveur", instructions="Ce que fait le serveur, en une phrase. Lecture seule.")

class Resultat(TypedDict):
    nom: str
    longueur: int

@mcp.tool(annotations=ToolAnnotations(read_only_hint=True, idempotent_hint=True))
def mesurer(nom: Annotated[str, Field(description="Un nom en minuscules.", pattern=r"^[a-z]+$")]) -> Resultat:
    """Mesure la longueur d'un nom (lecture seule)."""
    if nom == "interdit":
        raise ToolError("Ce nom est réservé. Choisis-en un autre.")
    return Resultat(nom=nom, longueur=len(nom))

if __name__ == "__main__":
    mcp.run()   # stdio
```

## 5.3 Les pièces, une par une

### Le serveur

```python
mcp = MCPServer("mon-serveur", instructions="…")
```

- Le **nom** apparaît dans `/mcp` ; garde-le identique au nom utilisé dans `claude mcp add`.
- Les **instructions** sont lues par Claude au début de chaque session : une ou deux phrases, ce que fait le serveur et ce qu'il ne fait pas. Elles sont coupées à 4 096 caractères.

### L'outil

```python
@mcp.tool(annotations=ToolAnnotations(...), meta={...})
def nom_de_l_outil(...) -> TypeDeSortie:
    """Description : la première phrase compte le plus."""
```

- Le **nom de la fonction** devient le nom de l'outil (`mcp__mon-serveur__nom_de_l_outil`). Renommer la fonction renomme l'outil, et casse les règles de permission qui le citent.
- La **docstring** devient la description (chapitre 7 pour bien l'écrire). Tu peux aussi la passer avec `description=`.
- Une fonction `async def` est possible, et nécessaire pour les appels réseau (`httpx.AsyncClient`).

### Les entrées

```python
def chercher(
    marqueur: Annotated[Literal["TODO", "FIXME"], Field(description="Le marqueur à chercher.")] = "TODO",
    dossier: Annotated[str, Field(description="…", pattern=r"^[A-Za-z0-9_./-]*$", max_length=200)] = "",
    limite: Annotated[int, Field(description="…", ge=1, le=200)] = 50,
)
```

Chaque annotation devient une partie du **schéma JSON** que Claude reçoit, et que le SDK **vérifie avant d'appeler ta fonction** : une valeur hors schéma est refusée avec le détail de l'erreur, ta fonction n'est jamais appelée.

| Outil Python | Effet dans le schéma |
|---|---|
| `Literal["a", "b"]` | Liste fermée (`enum`) |
| `Field(pattern=r"…")` | Motif obligatoire |
| `Field(ge=1, le=200)`, `max_length=` | Bornes |
| Valeur par défaut | Paramètre facultatif |
| `Field(description="…")` | Ce que Claude lit pour remplir le paramètre |

### La sortie

```python
from typing_extensions import TypedDict   # ← pas « from typing »

class Resultat(TypedDict):
    total: int
    lignes: list[Ligne]
```

Avec un type de retour `TypedDict` (ou un modèle pydantic), le SDK publie un **schéma de sortie** et renvoie des **données structurées** (`structuredContent`) en plus du texte.

> **Piège vu en vrai :** avec `typing.TypedDict`, Python 3.10 et 3.11 ne produisent **pas** de schéma de sortie, et Claude reçoit du texte au lieu de données. Utilise **`typing_extensions.TypedDict`**, qui marche partout. Le test `test_outil_declare_avec_schemas_et_annotations` du modèle vérifie que le schéma existe.

### Les erreurs

| Situation | Ce que tu écris | Ce que Claude reçoit |
|---|---|---|
| Erreur **prévue** (dossier introuvable, clé refusée) | `raise ToolError("Dossier introuvable : X. Donne un chemin relatif…")` | Ton message, en erreur (`isError`). Il peut corriger sa demande |
| Entrée hors schéma | Rien : le SDK refuse | Le détail de la validation |
| Erreur **imprévue** (bug, exception) | Rien | Seulement « Error executing tool … ». Le détail (trace) va dans les journaux du serveur |

Le dernier cas est une **protection** : une exception peut contenir des chemins, des requêtes, des données. Elles restent sur ta machine. Pour Claude, n'écris dans `ToolError` que ce qui l'aide à corriger, jamais une donnée sensible.

### Les annotations

```python
ToolAnnotations(read_only_hint=True, destructive_hint=False, idempotent_hint=True, open_world_hint=False)
```

| Annotation | Vrai quand l'outil… |
|---|---|
| `read_only_hint` | ne modifie rien |
| `destructive_hint` | peut détruire ou écraser (n'a de sens que s'il écrit) |
| `idempotent_hint` | donne le même effet si on le rappelle avec les mêmes arguments |
| `open_world_hint` | sort de ta machine (réseau, service extérieur) |

Sois exact : Claude Code s'en sert (relance après coupure, appels en parallèle), et toi aussi pour classer l'outil.

### Les métadonnées propres à Claude Code

```python
@mcp.tool(meta={"anthropic/maxResultSizeChars": 100_000})            # seuil avant rangement dans un fichier
@mcp.tool(meta={"anthropic/requiresUserInteraction": True})          # accord humain à chaque appel
```

## 5.4 La sortie standard : la règle d'or du stdio

En stdio, **chaque ligne de la sortie standard est un message du protocole.** Les journaux vont sur la sortie d'erreur :

```python
logging.basicConfig(stream=sys.stderr, level=logging.INFO)
logging.getLogger("httpx").setLevel(logging.WARNING)   # httpx journalise les adresses complètes
```

Ce qui se passe vraiment si tu écris sur la sortie standard (testé avec les SDK 2.x) :

| Ce que fait le serveur | Effet |
|---|---|
| Python : `print()` **dans un outil** | Aucun dégât : le SDK Python 2.x détourne la sortie standard vers la sortie d'erreur pendant le service |
| Python : `print()` **au chargement du module**, avant `mcp.run()` | La ligne part sur le fil. Le client la rejette (« Failed to parse JSONRPC message ») et continue |
| TypeScript : `console.log()` | Pareil : ligne parasite rejetée, l'appel aboutit |
| TypeScript : `process.stdout.write("…")` **sans retour à la ligne** | Le texte se colle au message suivant, qui devient illisible : **la réponse est perdue**, l'appel reste bloqué jusqu'au délai maximal |

Ne compte pas sur la protection du SDK Python : elle ne couvre pas tout, et les autres SDK ne l'ont pas. **Jamais rien sur la sortie standard.**

## 5.5 Trouver le projet

```python
RACINE = Path(os.environ.get("CLAUDE_PROJECT_DIR") or Path.cwd()).resolve()
```

Claude Code fournit `CLAUDE_PROJECT_DIR` au serveur. Ne déduis jamais la racine de l'emplacement du fichier (`Path(__file__).parents[2]`) : le serveur ne marcherait plus s'il est déplacé ou installé ailleurs.

Et **confine** tout chemin reçu de Claude :

```python
cible = (RACINE / dossier).resolve()
if not cible.is_relative_to(RACINE):
    raise ToolError("Le dossier doit être à l'intérieur du projet. …")
```

`resolve()` suit les `..` et les liens symboliques avant la comparaison : `src/../../etc` et un lien vers `/etc` sont refusés.

## 5.6 Ressources et prompts (facultatif)

```python
@mcp.resource("marqueurs://resume", name="resume-marqueurs",
              description="Nombre de marqueurs du projet.", mime_type="text/markdown")
def resume() -> str:
    return "# Marqueurs\n- TODO : 12"

@mcp.resource("notes://{sujet}")          # modèle d'adresse : {sujet} devient un paramètre
def note(sujet: str) -> str: ...

@mcp.prompt()
def trier_marqueurs(marqueur: str = "TODO") -> str:
    """Trie les marqueurs du projet par urgence."""
    return f"Utilise l'outil chercher_marqueurs avec {marqueur}, puis classe…"
```

Dans Claude Code : `@mon-serveur:marqueurs://resume` et `/mcp__mon-serveur__trier_marqueurs FIXME`.

## 5.7 Le contexte d'appel

Un outil peut recevoir un paramètre `ctx: Context` (`from mcp.server.mcpserver import Context`), qui n'apparaît pas dans le schéma. Il donne accès à `ctx.report_progress(...)` pour une tâche longue et à `ctx.read_resource(...)`.

Les méthodes de journalisation vers le client (`ctx.info`, `ctx.warning`…) existent encore, mais la capacité de journalisation du protocole est **obsolète depuis la version 2026-07-28 de la spécification** (le SDK émet un avertissement). Journalise avec `logging` sur la sortie d'erreur.

## 5.8 Le même serveur en TypeScript

Le modèle [`modeles/serveur-typescript/`](../modeles/serveur-typescript/) implémente le même outil avec le SDK TypeScript **v2** (`@modelcontextprotocol/server`, ESM, `zod` 4) :

```typescript
import { McpServer } from '@modelcontextprotocol/server';
import { StdioServerTransport } from '@modelcontextprotocol/server/stdio';
import * as z from 'zod';

const serveur = new McpServer({ name: 'mon-serveur', version: '1.0.0' }, { instructions: '…' });

serveur.registerTool('mesurer', {
  description: 'Mesure la longueur d\'un nom (lecture seule).',
  inputSchema: z.object({ nom: z.string().regex(/^[a-z]+$/).describe('Un nom en minuscules.') }),
  outputSchema: z.object({ nom: z.string(), longueur: z.number() }),
  annotations: { readOnlyHint: true },
}, async ({ nom }) => {
  if (nom === 'interdit') return { content: [{ type: 'text', text: 'Ce nom est réservé.' }], isError: true };
  const sortie = { nom, longueur: nom.length };
  return { content: [{ type: 'text', text: JSON.stringify(sortie) }], structuredContent: sortie };
});

await serveur.connect(new StdioServerTransport());
```

Attention aux exemples trouvés en ligne : beaucoup utilisent l'ancienne ligne `@modelcontextprotocol/sdk` (1.x), avec `server.tool(...)`. La v2 utilise `registerTool` et `z.object(...)`.

## 5.9 Et un serveur HTTP ?

Les SDK savent aussi servir en HTTP (*Streamable HTTP*) : en Python, `mcp.streamable_http_app()` ou `mcp.run_streamable_http_async()`. Un serveur HTTP est un **service web** : il faut alors gérer l'authentification, le TLS, l'origine des requêtes, et l'exposition réseau. Pour tes outils de développement, **reste en stdio**, et ne passe en HTTP que pour un service partagé, en suivant la documentation du SDK.

## À retenir

- `MCPServer(nom, instructions=…)`, `@mcp.tool`, `mcp.run()`.
- Entrées : `Annotated` + `Field` (motif, bornes, liste fermée). Sortie : **`typing_extensions.TypedDict`**.
- Erreur prévue : **`ToolError` avec une consigne**. Erreur imprévue : le détail reste dans les journaux.
- **Jamais rien sur la sortie standard.** Journaux sur `stderr`.
- Racine du projet : **`CLAUDE_PROJECT_DIR`**. Tout chemin reçu : `resolve()` puis `is_relative_to(RACINE)`.

**Suite :** [6. Secrets et API](06-secrets-et-api.md)
