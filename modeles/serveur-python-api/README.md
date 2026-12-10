# Modèle : serveur MCP qui appelle une API avec une clé secrète

Point de départ pour donner à Claude un accès **en lecture** à une API web (paiement, CRM, messagerie…) **sans que la clé passe par la conversation**.

```
modele-api/
├── server.py            ← l'outil consulter_element, avec ses deux serrures
├── configurer-cle.sh    ← enregistre la clé dans ~/.config/modele-api/cle (droits 600)
├── tests/test_server.py ← 17 tests contre une FAUSSE API (aucun appel réseau)
├── FICHE.md
├── requirements.txt
└── requirements-dev.txt
```

## Créer un serveur à partir de ce modèle

```bash
outils/nouveau-serveur.sh paiements ~/projets/mon-app --modele api
```

Puis, dans `mcp-servers/paiements/server.py`, remplace tout ce qui est marqué `À_REMPLACER` :

| Constante | Rôle |
|---|---|
| `URL_BASE` | Adresse de l'API, **de préférence le sandbox** |
| `HOTES_AUTORISES` | Les seuls hôtes acceptés (serrure n° 1) |
| `PREFIXE_CLE` | Préfixe des clés de test, par exemple `TEST-` (serrure n° 2). Vide = pas de contrôle |
| `VARIABLE_CLE` | Variable d'environnement lue en premier |
| `CHAMPS_GARDES` | Les seuls champs de la réponse renvoyés à Claude |

Adapte ensuite l'outil (chemin, méthode, champs), la fiche et les tests. Vérifie qu'un test échoue quand tu retires une serrure.

## Installer la clé

**Dans ton terminal, jamais dans la conversation avec Claude :**

```bash
mcp-servers/paiements/configurer-cle.sh paiements
```

Ou par variable d'environnement, si ton équipe utilise un gestionnaire de secrets : exporte `MODELE_API_CLE` (renommée) avant de lancer `claude`, et transmets-la au serveur dans `.mcp.json` :

```json
{
  "mcpServers": {
    "paiements": {
      "command": "${CLAUDE_PROJECT_DIR:-.}/mcp-servers/paiements/.venv/bin/python",
      "args": ["${CLAUDE_PROJECT_DIR:-.}/mcp-servers/paiements/server.py"],
      "env": { "PAIEMENTS_CLE": "${PAIEMENTS_CLE}" }
    }
  }
}
```

`${PAIEMENTS_CLE}` est remplacé au lancement par la valeur de ton environnement : le fichier partagé ne contient que le **nom** de la variable. Si la variable n'existe pas, Claude Code laisse le texte `${PAIEMENTS_CLE}` tel quel et le signale dans `claude mcp list`.

## Tester

```bash
.venv/bin/python -m pytest            # contre la fausse API
.venv/bin/python essai.py consulter_element '{"identifiant": "el_123"}'   # contre la vraie (sandbox)
```

`essai.py` est le même que dans `modeles/serveur-python/` : copie-le si tu en as besoin (le script `nouveau-serveur.sh` le fait).

## Permission

- Clé de test et lecture seule : `"allow": ["mcp__paiements__consulter_element"]`.
- Clé de production : `"ask"`, et réfléchis à `_meta["anthropic/requiresUserInteraction"]` (voir le chapitre 6 du cours).
- Un outil qui **écrit** (rembourser, annuler, envoyer) : un serveur séparé, ou pas d'outil du tout.
