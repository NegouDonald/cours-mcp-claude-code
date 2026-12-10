# Exemple : brancher Playwright et classer ses 25 outils

Le serveur MCP officiel de Playwright donne à Claude un vrai navigateur : ouvrir une page, la lire, la capturer, cliquer. C'est le cas typique où **MCP s'impose** : le navigateur garde un **état** entre deux actions (page ouverte, taille de fenêtre, menu ouvert), ce qu'un script relancé à chaque fois ne sait pas faire.

| Fichier | Va dans ton projet |
|---|---|
| [`mcp.json`](mcp.json) | `.mcp.json` (fusionne avec l'existant) |
| [`settings.json`](settings.json) | `.claude/settings.json` (fusionne les listes) |

## Le lancement

```json
"args": ["-y", "@playwright/mcp@0.0.86", "--isolated", "--allowed-origins", "http://localhost:3000;http://localhost:8080"]
```

| Option | Pourquoi |
|---|---|
| `@0.0.86` | **Version épinglée.** Sans version, `npx` prend la dernière : les outils peuvent changer de nom (une nouvelle version a renommé `browser_run_code` en `browser_run_code_unsafe`), et tes règles de permission ne correspondent plus à rien, sans aucun message. Monte de version exprès, puis relis la liste des outils. |
| `--isolated` | Profil de navigateur neuf à chaque session, gardé en mémoire : pas de cookies, pas de session ouverte de tes vrais comptes. |
| `--allowed-origins` | Liste des origines autorisées, séparées par `;`. **Ce n'est pas une barrière de sécurité** : la documentation de Playwright le dit, et cette option ne couvre pas les redirections. C'est un garde-fou contre les erreurs, pas contre une page malveillante. |
| `--blocked-origins` | L'inverse : des origines interdites. |
| `--output-dir` | Où vont les captures. Par défaut `.playwright-mcp/` dans le projet. Le serveur refuse d'écrire hors du projet et de ce dossier. |
| `--viewport-size`, `--caps` | Taille de fenêtre au départ ; capacités supplémentaires (désactivées par défaut). |

Ajoute `.playwright-mcp/` à ton `.gitignore`.

## Le classement des 25 outils (version 0.0.86)

Méthode : pour chaque outil, **le pire qu'il puisse faire avec les pires arguments**. Les indications `readOnlyHint` / `destructiveHint` envoyées par le serveur sont des indices, pas une garantie : Playwright marque presque tout comme « destructif » par prudence.

### `allow` — observer, sans effet sur le site

| Outil | Pire effet |
|---|---|
| `browser_snapshot`, `browser_find` | Lire le texte de la page (qui peut contenir des instructions malveillantes : c'est le risque de toute lecture) |
| `browser_take_screenshot` | Écrire une image dans `.playwright-mcp/` |
| `browser_console_messages`, `browser_network_requests` | Lire la console, la **liste** des requêtes |
| `browser_wait_for` | Attendre |
| `browser_resize`, `browser_emulate_media` | Changer la taille ou le thème **de ton navigateur**, pas du site |
| `browser_hover` | Survoler un élément (ne soumet rien) |
| `browser_tabs`, `browser_close` | Gérer les onglets, fermer le navigateur |

### `ask` — agir sur le site, ou exposer des données

| Outil | Pire effet |
|---|---|
| `browser_navigate`, `browser_navigate_back` | Ouvrir une adresse : une page piégée peut pousser Claude à ouvrir une adresse qui emporte des données dans l'URL |
| `browser_network_request` | **Lecture seule, mais** renvoie les en-têtes et le corps d'une requête : jetons, cookies, données personnelles entrent dans la conversation |
| `browser_click`, `browser_type`, `browser_fill_form`, `browser_select_option`, `browser_press_key`, `browser_drag`, `browser_handle_dialog` | Soumettre un formulaire, payer, supprimer, valider une boîte de dialogue. `press_key` aussi : `Entrée` soumet un formulaire |

Si tu ne travailles que sur `localhost`, tu peux passer `browser_navigate` en `allow` dans **ton** `.claude/settings.local.json`, pas dans le fichier partagé.

### `deny` — capacités sans limite

| Outil | Pourquoi l'interdire |
|---|---|
| `browser_evaluate` | Exécute du JavaScript dans la page : il peut naviguer, appeler n'importe quelle adresse, lire les cookies. **Il contourne toutes les autres règles** : interdire `browser_navigate` ne sert à rien si `browser_evaluate` est permis |
| `browser_run_code_unsafe` | Exécute du code dans le **serveur** Playwright, c'est-à-dire sur ta machine |
| `browser_file_upload`, `browser_drop` | Envoyer des fichiers de ta machine à un site |

> **Une règle protège un outil, pas une capacité.** Avant d'interdire un outil, cherche les autres outils qui obtiennent le même effet, et classe-les ensemble.

## La règle à ajouter dans `CLAUDE.md`

```markdown
- Navigateur : utiliser uniquement les outils mcp__playwright__. S'ils sont indisponibles
  ou refusés, s'arrêter et le signaler. Ne jamais écrire ni lancer de script Playwright,
  Puppeteer ou curl à la place.
```

Sans cette consigne, quand un outil est refusé, Claude peut chercher un autre chemin (écrire un script Node qui fait la même chose avec `Bash`). Les permissions bloquent l'outil ; la consigne bloque l'intention.

## Vérifier

```bash
python3 outils/verifier-mcp.py ~/projets/mon-app   # version épinglée, règles valides
claude mcp list                                    # playwright : connected
```

Puis, dans une session : « Ouvre http://localhost:3000 et dis-moi ce que tu vois. » Claude doit demander la permission pour `browser_navigate`, pas pour `browser_snapshot`.
