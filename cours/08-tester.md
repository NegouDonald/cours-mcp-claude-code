# 8. Tester un serveur

> **Objectif :** savoir prouver qu'un serveur fait ce que dit sa fiche, et qu'il refuse ce qu'il doit refuser, avant de le brancher et après chaque modification.

## 8.1 Les cinq niveaux de test

| Niveau | Outil | Ce qu'il prouve | Quand |
|---|---|---|---|
| 1. **Tests automatiques** | `pytest` (ou `npm test`) + client MCP en mémoire | Chaque ligne de la fiche : résultats, bornes, erreurs, serrures | À chaque modification |
| 2. **Lancement réel** | Test stdio dans la suite + `essai.py` | La commande de lancement, `CLAUDE_PROJECT_DIR`, l'échange complet par stdio | À chaque modification |
| 3. **Inspecteur** | `npx @modelcontextprotocol/inspector …` | Ce que voit un client : schémas, descriptions, réponses, à la main | Pour explorer, déboguer |
| 4. **Dans Claude Code** | `claude mcp list`, `/mcp`, une vraie demande | Branchement, permissions, et surtout : **Claude trouve-t-il l'outil seul ?** | Avant de dire « c'est fini » |
| 5. **Test qui casse** | Toi | Que les tests **peuvent échouer** | Une fois par règle importante |

## 8.2 Niveau 1 : le client en mémoire

Le SDK Python fournit un client qui se branche directement sur l'objet serveur, sans processus ni réseau :

```python
import asyncio
from mcp import Client
import server

def appeler(outil, arguments=None):
    async def _appel():
        async with Client(server.mcp) as client:
            return await client.call_tool(outil, arguments or {})
    return asyncio.run(_appel())

def test_refuse_de_sortir_du_projet():
    r = appeler("chercher_marqueurs", {"dossier": "../"})
    assert r.is_error
    assert "intérieur du projet" in r.content[0].text
```

| Sur le résultat | Contient |
|---|---|
| `r.is_error` | `True` pour une `ToolError`, une entrée hors schéma ou une erreur imprévue |
| `r.structured_content` | Les données structurées (si l'outil a un schéma de sortie) |
| `r.content[0].text` | Le texte (message d'erreur, ou JSON) |

Et sur la déclaration (`(await client.list_tools()).tools`) : `name`, `description`, `input_schema`, `output_schema`, `annotations`. Teste-les aussi : un schéma de sortie absent ou une annotation fausse sont des bugs.

**Un faux projet par test.** Avec la fixture `tmp_path` de pytest, construis les fichiers dont le test a besoin, et pointe le serveur dessus (`monkeypatch.setattr(server, "RACINE", tmp_path)`). Les tests ne dépendent alors ni de ta machine ni de l'état du dépôt.

**Une fausse API** pour les serveurs qui appellent le réseau : `httpx.MockTransport` (chapitre 6).

**Un test par bug trouvé.** Les tests de `routes-spring` contiennent les trois bugs réels du module 4 : chemin en tableau avec `{id}`, `Map.class` pris pour une classe, numéro de ligne du bloc Swagger au lieu du mapping.

## 8.3 Niveau 2 : le vrai processus

Le test en mémoire ne voit ni la commande de lancement, ni les variables d'environnement, ni le transport stdio. Le modèle a donc un test qui lance le **vrai** processus, comme Claude Code :

```python
parametres = StdioServerParameters(
    command=sys.executable, args=[str(DOSSIER / "server.py")],
    env={**os.environ, "CLAUDE_PROJECT_DIR": str(projet)},
)
async with Client(parametres) as client:
    r = await client.call_tool("chercher_marqueurs", {"marqueur": "FIXME"})
```

Et pour essayer à la main, sur ton vrai projet :

```bash
cd ~/projets/mon-app
mcp-servers/mon-serveur/.venv/bin/python mcp-servers/mon-serveur/essai.py
mcp-servers/mon-serveur/.venv/bin/python mcp-servers/mon-serveur/essai.py chercher_marqueurs '{"marqueur": "FIXME"}'
```

## 8.4 Niveau 3 : l'inspecteur

```bash
npx @modelcontextprotocol/inspector .venv/bin/python server.py      # Python
npx @modelcontextprotocol/inspector node dist/index.js               # TypeScript
```

Une interface web pour lister les outils, lire les schémas et appeler à la main. La commande `mcp dev` du SDK Python fait la même chose mais demande `uv` **et** `npx` ; l'appel direct ci-dessus ne demande que `npx`.

## 8.5 Niveau 4 : dans Claude Code

1. `python3 outils/verifier-mcp.py .` → 0 erreur.
2. `claude mcp list` → `connected`.
3. `/mcp` → les outils attendus, avec le bon nom.
4. **Une demande en langage naturel, sans nommer l'outil** : « Où sont les FIXME dans le backend ? ». Claude doit trouver l'outil seul. S'il ne le trouve pas, la description ne commence pas par les bons mots (chapitre 7, règle 5).
5. Les permissions se comportent comme prévu : pas de question pour un outil `allow`, une question pour un `ask`, un refus pour un `deny`, **et pas de contournement** après un refus.
6. Claude répète la limite (« seules les annotations sont lues ») dans sa réponse.

## 8.6 Niveau 5 : un test doit pouvoir échouer

Un test qui passe toujours ne prouve rien. Pour chaque règle importante, **casse-la exprès** et regarde un test passer au rouge :

| Règle cassée | Test qui doit échouer |
|---|---|
| Retirer `if not cible.is_relative_to(RACINE)` | `test_refuse_de_sortir_du_projet` |
| `follow_redirects=True` | `test_redirection_jamais_suivie` |
| Retirer la vérification `https` | `test_serrure_adresse` |
| Remettre le numéro de ligne du début du bloc | `test_toutes_les_routes_avec_protection_et_ligne_exacte` |

Ce cours l'a fait sur chaque modèle, et ça a payé : `follow_redirects=True` passait d'abord **tous** les tests, parce que la fausse API renvoyait une redirection sans adresse de destination. Le test a été corrigé (redirection vers un autre hôte, et vérification qu'une seule requête est partie). Sans le test qui casse, la serrure n'aurait été protégée par rien.

Même chose pour `Map.class` : le premier test passait avec le bug, parce qu'aucune route ne dépendait de l'annotation de classe **après** la ligne fautive. Il a fallu ajouter une route.

## 8.7 Juger sur le diff, pas sur le résumé

Quand Claude modifie un serveur (ou l'application), son résumé dit ce qu'il **croit** avoir fait. Le diff dit ce qu'il **a** fait. Sur Olia-Learn :

- un résumé annonçait « une seule fonction partagée » alors que le diff en contenait **deux copies** ;
- l'ancienne version de l'outil `routes` donnait **62 numéros de ligne faux sur 126**, avec un résumé parfaitement confiant. Seule la comparaison avec les fichiers source l'a montré.

Méthode : relis le diff, **vérifie quelques résultats à la main** contre la source (ouvre `fichier:ligne`), et relance les tests toi-même.

## À retenir

- Client **en mémoire** pour chaque ligne de la fiche, **vrai processus** pour le lancement.
- Faux projet (`tmp_path`), fausse API (`MockTransport`), **un test par bug trouvé**.
- Dans Claude Code : une demande **sans nommer l'outil**.
- **Un test doit pouvoir échouer** : casse la règle, vois le rouge.
- **Le diff, pas le résumé.** Et quelques vérifications à la main contre la source.

**Suite :** [9. Skills et MCP](09-skills-et-mcp.md)
