# Exemple : `verif-responsive`, un skill qui pilote un serveur MCP

Le skill du module 6 : il vérifie l'affichage d'une page sur mobile, tablette et ordinateur, en clair et en sombre, **avec les seuls outils Playwright**, et rend un compte rendu sans rien corriger.

Il montre la répartition des rôles : **le serveur MCP donne la capacité** (un navigateur), **le skill donne la méthode** (quels formats, dans quel ordre, quoi regarder, comment rendre compte), **les permissions donnent les limites**.

| Fichier | Rôle |
|---|---|
| [`SKILL.md`](SKILL.md) | Les règles et les 8 étapes |
| [`pages.md`](pages.md) | Les seules adresses autorisées, et les règles de contenu du site : **à remplir** |
| [`rapport.md`](rapport.md) | Le modèle de compte rendu |

## Installer

```bash
mkdir -p ~/projets/mon-app/.claude/skills
cp -r exemples/verif-responsive ~/projets/mon-app/.claude/skills/
```

Puis :

1. Remplis `pages.md` : adresses des environnements, règles de contenu, pages publiques. Supprime les lignes `À_REMPLACER`.
2. Branche Playwright avec `--allowed-origins` contenant **les mêmes adresses** (voir [`../playwright/`](../playwright/)).
3. Ajoute `.playwright-mcp/` au `.gitignore`.
4. Vérifie : `python3 outils/verifier-skill.py ~/projets/mon-app/.claude/skills` (outil du cours sur les skills) et `python3 outils/verifier-mcp.py ~/projets/mon-app`.

## Lancer

```
/verif-responsive accueil
/verif-responsive accueil prod
```

`disable-model-invocation: true` : seul toi le lances. Il ouvre des pages et fait des captures, ce n'est pas à Claude de décider quand.

## Permissions nécessaires

| Outil | Règle conseillée | Pourquoi le skill en a besoin |
|---|---|---|
| `browser_navigate` | `ask` (ou `allow` en local) | Ouvrir la page, la recharger pour le mode sombre |
| `browser_resize`, `browser_take_screenshot`, `browser_emulate_media`, `browser_wait_for`, `browser_snapshot`, `browser_console_messages` | `allow` | Observer |
| `browser_click` | `ask` | Ouvrir et fermer le menu mobile : les seuls clics permis par le skill |

**Un skill n'ajoute aucun droit.** Le skill peut dire « ne clique que sur le menu », mais seule la permission `ask` sur `browser_click` te laisse vérifier chaque clic.

## Ce que les essais ont appris (v1 → v2)

| Problème vu en vrai | Correction dans le skill |
|---|---|
| « Un seul clic » et « vérifie que le menu se ferme » : consigne contradictoire, Claude hésitait | « Les seuls clics permis sont ceux qui ouvrent puis referment le menu » |
| Le mode sombre ne changeait rien | Le site ne lit le thème qu'au chargement : émuler **puis recharger** |
| Titre incomplet, blocs grisés sur les captures | Attendre 3 s ; capturer un bloc grisé seul avant de le signaler |
| Capture refusée dans `/tmp` | Le serveur n'écrit que dans le projet : captures dans `.playwright-mcp/` |
| Menu mobile sans fond derrière lui, invisible avec l'ancienne consigne | « Tout le contenu derrière le menu est masqué ou assombri, pas seulement le haut » |
| E-mail affiché ≠ adresse du lien `mailto:` | Lire l'adresse des liens, pas seulement le texte |

Chaque ligne de ce tableau est venue d'un **vrai passage** du skill, lu capture par capture. Un skill s'écrit en le faisant tourner.
