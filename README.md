# Cours de référence : MCP avec Claude Code

Un dépôt pour **apprendre**, **retrouver** et **réutiliser** tout ce qu'il faut pour bien travailler avec MCP (*Model Context Protocol*) dans Claude Code : brancher des serveurs, les sécuriser, en écrire, les tester, et les piloter avec des skills.

- Tu veux **comprendre une notion** → le [cours](#le-cours), ou l'[aide-mémoire](AIDE-MEMOIRE.md) pour une réponse rapide.
- Tu veux **créer un serveur MCP** dans un projet → [`outils/nouveau-serveur.sh`](outils/nouveau-serveur.sh), puis la [liste de contrôle](outils/checklist-nouveau-serveur.md).
- Tu veux **brancher un serveur existant** proprement → l'[exemple Playwright](exemples/playwright/) et la [grille de classement](outils/grille-classement-outils.md).
- Tu veux **vérifier une configuration** → [`outils/verifier-mcp.py`](outils/verifier-mcp.py).
- Tu veux **t'entraîner** → le [parcours en 6 niveaux](exercices/parcours.md).

Ce dépôt complète le cours sur les skills (`cours-skills-claude-code`) : même organisation, mêmes habitudes.

## Démarrage rapide

```bash
# 1. Créer un serveur MCP dans un projet : copie du modèle, environnement, tests
outils/nouveau-serveur.sh inventaire ~/projets/mon-app
outils/nouveau-serveur.sh paiements ~/projets/mon-app --modele api          # avec une clé secrète
outils/nouveau-serveur.sh notes ~/projets/mon-app --modele typescript

# … et le brancher directement
outils/nouveau-serveur.sh inventaire ~/projets/mon-app --brancher local     # toi seul (claude mcp add)
outils/nouveau-serveur.sh inventaire ~/projets/mon-app --brancher project   # l'équipe (.mcp.json)

# 2. Vérifier la configuration MCP d'un projet
python3 outils/verifier-mcp.py ~/projets/mon-app

# 3. Après un clone : préparer tous les serveurs du projet (.venv, npm, compilation)
outils/preparer-serveurs.sh ~/projets/mon-app --tests

# 4. Dans Claude Code, sur le projet
#    claude mcp list          → les serveurs et leur état
#    /mcp                     → les outils, reconnexion après modification
```

Le nouveau serveur arrive avec un outil d'exemple qui marche et des tests qui passent. Ta première tâche : remplir sa `FICHE.md` pour **ton** outil, avant d'écrire du code.

## Organisation du dépôt

```
cours-mcp-claude-code/
├── README.md                      ← ce fichier
├── AIDE-MEMOIRE.md                ← tout l'essentiel sur une page
├── cours/                         ← le cours, en 10 chapitres
├── modeles/
│   ├── serveur-python/            ← serveur local, lecture du projet (8 tests)
│   ├── serveur-python-api/        ← serveur qui appelle une API avec une clé (17 tests)
│   ├── serveur-typescript/        ← le même en TypeScript, SDK v2 (7 tests)
│   └── config/                    ← .mcp.json, settings.json, fiche d'outil, bloc CLAUDE.md
├── exemples/
│   ├── playwright/                ← brancher, épingler, classer 25 outils
│   ├── routes-spring/             ← routes d'un backend Spring et leur protection (7 tests)
│   ├── paiement-sandbox/          ← AangaraaPay en sandbox, deux serrures (7 tests)
│   └── verif-responsive/          ← un skill qui pilote Playwright
├── outils/
│   ├── nouveau-serveur.sh         ← crée un serveur dans un projet à partir d'un modèle
│   ├── preparer-serveurs.sh       ← prépare les serveurs d'un projet après un clone
│   ├── verifier-mcp.py            ← repère les erreurs de .mcp.json et des règles de permission
│   ├── tester-le-cours.sh         ← lance tous les tests du dépôt
│   ├── checklist-nouveau-serveur.md
│   └── grille-classement-outils.md
├── exercices/
│   └── parcours.md                ← 6 niveaux pratiques, avec questions de contrôle
└── .github/workflows/tests.yml    ← les tests à chaque push, et chaque lundi
```

## Le cours

| Chapitre | Tu y apprends |
|---|---|
| [1. Comprendre](cours/01-comprendre.md) | Client et serveur, outils / ressources / prompts, transports, comment Claude choisit un outil, le trajet d'un appel |
| [2. Brancher un serveur](cours/02-brancher-un-serveur.md) | Portées, `claude mcp add`, `.mcp.json`, variables, `CLAUDE_PROJECT_DIR`, délais et tailles |
| [3. Les permissions](cours/03-permissions.md) | `deny` → `ask` → `allow`, forme des règles et pièges, « une règle protège un outil, pas une capacité » |
| [4. MCP ou pas ?](cours/04-choisir-mcp-ou-pas.md) | La grille de décision : aucun outil, CLI, skill, `CLAUDE.md` ou MCP |
| [5. Écrire un serveur](cours/05-ecrire-un-serveur.md) | Le SDK Python pièce par pièce, la sortie standard, la racine du projet, TypeScript |
| [6. Secrets et API](cours/06-secrets-et-api.md) | Clé hors de la conversation, serrures, filtrage, sandbox, actions qui écrivent |
| [7. Concevoir des outils](cours/07-concevoir-des-outils.md) | Les 7 règles, la fiche, nommer, classer |
| [8. Tester un serveur](cours/08-tester.md) | Client en mémoire, vrai processus, inspecteur, test qui casse, juger sur le diff |
| [9. Skills et MCP](cours/09-skills-et-mcp.md) | Capacité, méthode, limites ; écrire un skill qui pilote un vrai navigateur |
| [10. Dépannage](cours/10-depannage.md) | Symptôme → cause → solution |

## Les règles d'or

1. **D'abord la solution la plus simple.** Interdit → aucun outil. CLI connu → le CLI. Méthode → un skill. MCP pour un état, un secret, ou un travail toujours identique.
2. **Une règle protège un outil, pas une capacité.** Classe ensemble les outils qui obtiennent le même effet ; mets en `deny` ceux qui peuvent tout faire.
3. **Un skill n'ajoute aucun droit.** Ce qui doit être garanti va dans les permissions ou dans le code du serveur.
4. **Le secret ne passe jamais par Claude.** Le serveur le lit, ne le rend jamais, et deux serrures indépendantes protègent la production.
5. **La fiche avant le code** : une intention, entrées étroites, sortie bornée, erreurs qui disent quoi faire, et **ce que le résultat ne prouve pas**.
6. **Un test doit pouvoir échouer.** Casse la règle exprès, vois le rouge.
7. **Le diff, pas le résumé.**
8. **Versions épinglées.** Un outil renommé rend une règle inopérante, sans message.

## Prérequis

- Claude Code installé.
- Pour les serveurs Python : Python 3.10 ou plus. Pour TypeScript : Node 20 ou plus.
- Les scripts : `bash`, `python3` (Linux, macOS ou WSL). `nouveau-serveur.sh` utilise `perl` pour renommer, présent sur Linux et macOS.

## Versions vérifiées

Tout le code a été exécuté et testé en décembre 2026 avec :

| Composant | Version |
|---|---|
| SDK Python `mcp` | 2.3 (Python 3.10 et 3.13) |
| SDK TypeScript `@modelcontextprotocol/server` et `client` | 2.5.0 (Node 22, TypeScript 7.0.2, zod 4) |
| `@playwright/mcp` | 0.0.86 (25 outils) |

Les SDK évoluent. Après une mise à jour, relance `outils/tester-le-cours.sh` : la CI le fait aussi chaque lundi. Pour le comportement de Claude Code, la référence reste la documentation officielle : <https://code.claude.com/docs/en/mcp>.

## Publier ce dépôt sur GitHub

```bash
cd cours-mcp-claude-code
git init -b main
git add .
git commit -m "Cours de référence MCP pour Claude Code"
gh repo create cours-mcp-claude-code --private --source . --push
```

Les tests tournent alors à chaque push (onglet *Actions* du dépôt).
