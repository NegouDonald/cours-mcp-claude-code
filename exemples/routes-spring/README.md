# Exemple : `routes-spring`, les routes d'un backend Spring Boot

Le serveur `olia-routes` du module 4, rendu utilisable sur **n'importe quel projet Spring Boot**.
Un outil en lecture seule, `routes`, qui liste chaque route HTTP (méthode, chemin, `fichier:ligne`) avec l'annotation de sécurité qui la protège.

Sur Olia-Learn, c'est par cet outil qu'a commencé l'audit des accès qui a mené aux corrections de sécurité déployées ensuite (quiz, vidéos, support).

```
routes-spring/
├── server.py            ← l'outil routes (version 1 : annotations seules)
├── tests/test_server.py ← 7 tests sur un faux backend Spring, dont les 3 bugs réels du module 4
├── essai.py
├── FICHE-v2.md          ← la fiche de la version 2 (accès effectif) : exercice de conception
└── requirements*.txt
```

## Installer dans un projet Spring

```bash
mkdir -p ~/projets/mon-api/mcp-servers
cp -r exemples/routes-spring ~/projets/mon-api/mcp-servers/
cd ~/projets/mon-api/mcp-servers/routes-spring
python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
.venv/bin/python -m pytest
cd ~/projets/mon-api && CLAUDE_PROJECT_DIR=$PWD mcp-servers/routes-spring/.venv/bin/python mcp-servers/routes-spring/essai.py routes '{"sans_protection": true}'
```

Dans `.mcp.json` :

```json
{
  "mcpServers": {
    "routes-spring": {
      "command": "${CLAUDE_PROJECT_DIR:-.}/mcp-servers/routes-spring/.venv/bin/python",
      "args": ["${CLAUDE_PROJECT_DIR:-.}/mcp-servers/routes-spring/server.py"]
    }
  }
}
```

Le paquet de base est trouvé tout seul : c'est le dossier de la classe `@SpringBootApplication`. S'il y a plusieurs applications dans le dépôt, choisis avec la variable `SPRING_SOURCES` (relative au projet), dans `"env"` :

```json
"env": { "SPRING_SOURCES": "Backend_AppNTA/src/main/java/com/techwave/AppNTA" }
```

Permission (lecture seule, sans réseau) : `"allow": ["mcp__routes-spring__routes"]`.

## Ce que l'outil ne prouve pas

Il le dit lui-même dans le champ `attention` de chaque réponse :

- **« aucune » ne veut pas dire « ouverte à tous »** : la configuration globale (`SecurityConfig`, `requestMatchers`) peut protéger la route ;
- **une annotation ne veut pas dire « bien protégée »** : `hasRole('TEACHER')` laisse passer **tous** les enseignants, y compris ceux qui ne sont pas l'auteur de la formation. Sur Olia-Learn, c'est exactement la faille des quiz.

C'est pour ça que l'outil est un **point de départ d'audit**, pas un verdict. La version 2 (`FICHE-v2.md`) calcule l'accès effectif ; elle ne voit toujours pas les vérifications faites dans les services.

## Ce que l'exemple enseigne

| Point | Où le voir |
|---|---|
| Racine du projet depuis `CLAUDE_PROJECT_DIR`, jamais en dur | `RACINE` |
| Configuration par variable d'environnement, passée dans `.mcp.json` | `SPRING_SOURCES` |
| Une entrée étroite qui ne peut pas désigner un chemin | `module`, motif `^[A-Za-z_][A-Za-z0-9_]*$` |
| Erreur qui liste les valeurs possibles | « Module inconnu : … Modules existants : … » |
| Sortie bornée et conseil pour affiner | `MAX_ROUTES`, `tronque`, `conseil` |
| La limite écrite dans la description **et** dans chaque réponse | docstring, `attention` |
| Un test par bug trouvé | `tests/test_server.py` |
