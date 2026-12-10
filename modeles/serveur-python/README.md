# Modèle : serveur MCP local en Python

Point de départ pour un serveur MCP **local** (transport stdio), en lecture seule, testé.
SDK : `mcp` 2.3 ou plus récent dans la version 2 (Python 3.10 ou plus).

```
modele-python/
├── server.py            ← le serveur : un outil, une ressource, un prompt
├── essai.py             ← lance le serveur en stdio, comme Claude Code
├── tests/test_server.py ← tests automatiques (client MCP en mémoire + vrai lancement)
├── FICHE.md             ← la fiche de l'outil : à remplir AVANT le code
├── requirements.txt     ← dépendances du serveur
└── requirements-dev.txt ← + pytest
```

## Créer un serveur à partir de ce modèle

Le plus simple, depuis le dépôt du cours :

```bash
outils/nouveau-serveur.sh mon-serveur ~/projets/mon-app
```

Le script copie ce modèle dans `~/projets/mon-app/mcp-servers/mon-serveur/`, crée l'environnement Python, lance les tests et t'affiche la commande pour le brancher.

À la main :

```bash
cp -r modeles/serveur-python ~/projets/mon-app/mcp-servers/mon-serveur
cd ~/projets/mon-app/mcp-servers/mon-serveur
sed -i 's/modele-python/mon-serveur/g' server.py FICHE.md README.md
python3 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/python -m pytest
```

## Essayer

```bash
.venv/bin/python essai.py                                   # outils, ressources, prompts
.venv/bin/python essai.py chercher_marqueurs '{"marqueur": "FIXME"}'
npx @modelcontextprotocol/inspector .venv/bin/python server.py   # interface graphique
```

## Brancher dans Claude Code

Pour toi seul, sur ce projet (portée `local`), avec des chemins absolus :

```bash
cd ~/projets/mon-app
claude mcp add mon-serveur -- "$PWD/mcp-servers/mon-serveur/.venv/bin/python" "$PWD/mcp-servers/mon-serveur/server.py"
```

Pour toute l'équipe (portée `project`), dans `.mcp.json` à la racine du projet :

```json
{
  "mcpServers": {
    "mon-serveur": {
      "command": "${CLAUDE_PROJECT_DIR:-.}/mcp-servers/mon-serveur/.venv/bin/python",
      "args": ["${CLAUDE_PROJECT_DIR:-.}/mcp-servers/mon-serveur/server.py"]
    }
  }
}
```

`CLAUDE_PROJECT_DIR` n'existe que dans l'environnement du serveur, pas dans celui de Claude Code : dans `.mcp.json`, la valeur par défaut `:-.` est obligatoire, et elle vaut le dossier d'où tu lances `claude`. Lance donc `claude` depuis la racine du projet. Chaque membre de l'équipe crée son propre `.venv` (voir `outils/preparer-serveurs.sh` dans le cours).

Puis autorise l'outil en lecture seule dans `.claude/settings.json` :

```json
{ "permissions": { "allow": ["mcp__mon-serveur__chercher_marqueurs"] } }
```

Vérifie : `claude mcp list`, puis `/mcp` dans une session.

## Adapter le modèle

1. Remplis `FICHE.md` pour **ton** outil (intention, entrées, sortie, bornes, erreurs).
2. Remplace `_chercher` et l'outil `chercher_marqueurs` par les tiens. Garde : `Annotated` + `Field` pour chaque entrée, un `TypedDict` de `typing_extensions` pour la sortie, `ToolError` avec un message qui dit quoi corriger, les annotations.
3. Supprime la ressource et le prompt si tu n'en as pas besoin.
4. Réécris les tests à partir de la fiche, **puis casse une règle exprès** pour vérifier qu'un test échoue.
5. Mets à jour `instructions=` et la docstring : les premiers mots sont ceux que Claude cherchera.

## Les règles que ce modèle respecte

- Rien sur la sortie standard : les journaux vont sur `stderr`.
- La racine du projet vient de `CLAUDE_PROJECT_DIR`, jamais d'un chemin écrit en dur.
- Chaque entrée est étroite : liste fermée, motif, bornes.
- La sortie est bornée et dit si elle est tronquée.
- Une erreur prévue lève `ToolError` avec une consigne. Une erreur imprévue renvoie seulement « Error executing tool … » à Claude, et le détail va dans les journaux.
