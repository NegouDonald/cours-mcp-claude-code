# 2. Brancher un serveur

> **Objectif :** ajouter un serveur à Claude Code dans la bonne portée, écrire un `.mcp.json` partageable, et savoir vérifier qu'il fonctionne.

## 2.1 Les trois portées

| Portée | Fichier | Pour qui | Quand l'utiliser |
|---|---|---|---|
| `local` (**par défaut**) | `~/.claude.json`, dans l'entrée de ce projet | Toi seul, ce projet seul | Essayer un serveur ; un serveur qui contient un chemin ou un réglage propre à ta machine |
| `project` | `.mcp.json` à la racine du projet, **versionné** | Toute personne qui clone le projet | Les serveurs dont l'équipe a besoin : Playwright, `routes-spring`… |
| `user` | `~/.claude.json`, au niveau global | Toi seul, tous tes projets | Tes outils personnels : la documentation de Claude Code, un serveur de notes |

**Si le même nom existe dans plusieurs portées**, l'ordre de priorité est : `local`, puis `project`, puis `user`, puis les serveurs fournis par des plugins, puis les connecteurs de claude.ai. L'entrée qui gagne est prise **entière** : les champs ne sont pas fusionnés. Un serveur `playwright` en `local` remplace complètement celui de `.mcp.json`, options comprises.

## 2.2 La commande `claude mcp add`

### Un serveur local (stdio)

```bash
claude mcp add [options] <nom> -- <commande> [arguments...]
```

Tout ce qui suit `--` est la commande du serveur, passée telle quelle.

```bash
# Ton serveur Python, en portée local (chemins absolus)
cd ~/projets/mon-app
claude mcp add routes-spring -- "$PWD/mcp-servers/routes-spring/.venv/bin/python" "$PWD/mcp-servers/routes-spring/server.py"

# Playwright, version épinglée, pour toute l'équipe
claude mcp add --scope project playwright -- npx -y @playwright/mcp@0.0.86 --isolated

# Avec une variable d'environnement
claude mcp add --env SPRING_SOURCES=backend/src/main/java/com/exemple --scope local routes-spring -- …
```

`--env` accepte **plusieurs** paires `CLE=valeur` à la suite : si le nom du serveur vient juste après, il est pris pour une paire de plus. Mets une autre option (`--scope`) entre `--env` et le nom. Et **jamais de secret** dans `--env` : il serait écrit en clair dans `~/.claude.json` (voir chapitre 6).

### Un serveur distant (HTTP)

```bash
# La documentation de Claude Code, serveur public, pour tous tes projets
claude mcp add --scope user --transport http claude-code-docs https://code.claude.com/docs/mcp

# Avec un jeton
claude mcp add --transport http mon-service https://mcp.exemple.com/mcp --header "Authorization: Bearer $MON_JETON"
```

Le transport `sse` est obsolète : utilise `http`.

### À partir d'un JSON

```bash
claude mcp add-json routes-spring '{"command": "/chemin/.venv/bin/python", "args": ["/chemin/server.py"]}'
```

### Gérer

| Commande | Effet |
|---|---|
| `claude mcp list` | Tous les serveurs et leur état (`connected`, `failed`, en attente d'approbation…) |
| `claude mcp get <nom>` | La configuration d'un serveur |
| `claude mcp remove <nom>` | Le retirer (ajoute `--scope` s'il existe dans plusieurs portées) |
| `claude mcp reset-project-choices` | Oublier tes réponses aux demandes d'approbation des serveurs de `.mcp.json` |
| `/mcp` (dans une session) | État des serveurs, liste des outils, reconnexion, authentification |

Après une modification du code d'un serveur stdio, il faut le **relancer** : `/mcp` puis reconnecter, ou redémarrer la session.

## 2.3 Le fichier `.mcp.json`

C'est le format commun à toutes les portées ; seul l'emplacement change. Exemple complet : [`modeles/config/mcp.json`](../modeles/config/mcp.json).

```json
{
  "mcpServers": {
    "routes-spring": {
      "command": "${CLAUDE_PROJECT_DIR:-.}/mcp-servers/routes-spring/.venv/bin/python",
      "args": ["${CLAUDE_PROJECT_DIR:-.}/mcp-servers/routes-spring/server.py"],
      "env": { "SPRING_SOURCES": "backend/src/main/java/com/exemple" }
    },
    "playwright": {
      "command": "npx",
      "args": ["-y", "@playwright/mcp@0.0.86", "--isolated"]
    },
    "claude-code-docs": {
      "type": "http",
      "url": "https://code.claude.com/docs/mcp"
    }
  }
}
```

| Champ | Pour | Rôle |
|---|---|---|
| `command`, `args` | stdio | Le programme lancé et ses arguments |
| `env` | stdio | Variables d'environnement ajoutées pour le serveur |
| `type` | tous | `stdio` (défaut), `http`, `sse` |
| `url`, `headers` | http | L'adresse et les en-têtes (jeton) |
| `timeout` | tous | Délai en millisecondes pour ce serveur |

**Piège :** une entrée qui a un `url` mais **pas de `type`** est lue comme un serveur stdio, donc en erreur. Écris toujours `"type": "http"`.

### Les variables

Claude Code remplace `${VARIABLE}` et `${VARIABLE:-valeur par défaut}` dans `command`, `args`, `env`, `url` et `headers`, avec les variables de **ton** environnement au moment du lancement.

- Une variable absente **sans** valeur par défaut reste écrite telle quelle (`${MA_CLE}`), et `claude mcp list` le signale.
- C'est ainsi qu'un fichier partagé contient le **nom** d'un secret, jamais sa valeur : `"Authorization": "Bearer ${SERVICE_TOKEN}"`.

### `CLAUDE_PROJECT_DIR` : la racine du projet

Claude Code place `CLAUDE_PROJECT_DIR` (la racine du projet) dans l'environnement **du serveur**. Deux usages :

1. **Dans le code du serveur**, pour trouver le projet sans dépendre du dossier courant :
   ```python
   RACINE = Path(os.environ.get("CLAUDE_PROJECT_DIR") or Path.cwd()).resolve()
   ```
2. **Dans `.mcp.json`**, pour écrire des chemins qui marchent chez tout le monde. Mais la variable n'existe pas encore dans l'environnement de Claude Code au moment de lire le fichier : il faut donc **une valeur par défaut**, `${CLAUDE_PROJECT_DIR:-.}`. Elle vaut alors `.`, le dossier d'où tu lances `claude` : lance-le depuis la racine du projet.

`outils/verifier-mcp.py` signale un `${CLAUDE_PROJECT_DIR}` sans valeur par défaut.

### L'approbation des serveurs du projet

Un serveur de `.mcp.json` lance un programme sur ta machine : Claude Code te demande ton accord la première fois. Tant que tu n'as pas répondu, `claude mcp list` l'affiche « en attente d'approbation ». `claude mcp reset-project-choices` efface tes réponses.

Le réglage `enableAllProjectMcpServers` approuve tout d'avance, y compris les serveurs qu'un futur commit ajoutera. Évite-le sur un dépôt partagé.

## 2.4 Délais et taille des résultats

| Réglage | Effet |
|---|---|
| `MCP_TIMEOUT` (variable, en ms) | Délai de démarrage des serveurs : `MCP_TIMEOUT=10000 claude` |
| `MCP_TOOL_TIMEOUT` (variable, en ms) | Délai d'exécution d'un outil |
| `"timeout"` dans une entrée | Délai propre à un serveur |
| Au-delà de **10 000 tokens** | Claude Code affiche un avertissement |
| **25 000 tokens** par défaut | Taille maximale d'un résultat (`MAX_MCP_OUTPUT_TOKENS` pour la changer) |
| Au-delà de **50 000 caractères** | Le résultat est rangé dans un fichier, et Claude reçoit le chemin |
| `_meta["anthropic/maxResultSizeChars"]` sur un outil | Relève ce seuil pour cet outil, jusqu'à 500 000 |

La vraie solution à un résultat trop gros n'est pas de relever les seuils : c'est un outil qui **borne** sa sortie et dit comment affiner (chapitre 7).

## 2.5 Utiliser ressources et prompts

```
Résume @modele-python:marqueurs://resume et propose un ordre de traitement.
/mcp__modele-python__trier_marqueurs FIXME
```

Tape `@` pour voir les ressources disponibles, `/` pour les prompts.

## 2.6 Vérifier

1. `python3 outils/verifier-mcp.py .` : la configuration est valide.
2. `claude mcp list` : le serveur est `connected`.
3. `/mcp` dans une session : les outils attendus sont là.
4. Une demande en langage naturel qui devrait utiliser l'outil : Claude le trouve-t-il seul ?

Si quelque chose bloque : [chapitre 10](10-depannage.md).

## À retenir

- **`local`** pour essayer, **`project`** pour l'équipe, **`user`** pour toi partout. L'entrée gagnante est prise entière.
- Toujours `"type": "http"` à côté d'un `url`.
- Dans `.mcp.json` : chemins en **`${CLAUDE_PROJECT_DIR:-.}/…`**, secrets en **`${VARIABLE}`**, paquets **épinglés**.
- Après une modification du serveur : reconnecte-le avec `/mcp`.

**Suite :** [3. Les permissions](03-permissions.md)
