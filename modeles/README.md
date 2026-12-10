# Modèles : les points de départ à copier

| Modèle | Pour | Tests |
|---|---|---|
| [`serveur-python/`](serveur-python/) | Un serveur local qui lit le projet (fichiers, code, base locale…) | 8 tests pytest, dont un vrai lancement stdio |
| [`serveur-python-api/`](serveur-python-api/) | Un serveur qui appelle une API web avec une **clé secrète** | 17 tests contre une fausse API |
| [`serveur-typescript/`](serveur-typescript/) | Le même que `serveur-python`, en TypeScript (SDK v2) | 7 tests `node:test` |
| [`config/`](config/) | Les fichiers de configuration autour des serveurs | — |

Le plus simple est de ne pas copier à la main, mais de lancer depuis la racine du cours :

```bash
outils/nouveau-serveur.sh <nom> <dossier-du-projet> [--modele python|api|typescript]
```

## `config/`

| Fichier | Rôle | Où il va dans ton projet |
|---|---|---|
| [`mcp.json`](config/mcp.json) | Exemples d'entrées : serveur Python local, serveur avec clé, Playwright épinglé, serveur HTTP public, serveur HTTP avec jeton | `.mcp.json` (garde seulement ce qui te sert) |
| [`settings.json`](config/settings.json) | Exemples de règles `allow` / `ask` / `deny` pour des outils MCP | `.claude/settings.json` |
| [`fiche-outil.md`](config/fiche-outil.md) | La fiche à remplir avant d'écrire un outil | `mcp-servers/<nom>/FICHE.md` |
| [`CLAUDE-mcp.md`](config/CLAUDE-mcp.md) | Les consignes MCP à copier dans `CLAUDE.md` | `CLAUDE.md` |

Vérifie toujours le résultat avec :

```bash
python3 outils/verifier-mcp.py <dossier-du-projet>
```

## Ce qui est commun à tous les modèles

- **stdio** : le serveur est un processus local lancé par Claude Code. Rien sur la sortie standard.
- **Lecture seule par défaut** : un outil qui écrit se conçoit à part (chapitre 7).
- **Entrées étroites, sortie bornée, erreurs qui disent quoi corriger.**
- **Une fiche, puis des tests, puis le code.** Et au moins une fois : casser une règle exprès pour voir un test échouer.
