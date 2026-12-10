# 3. Les permissions

> **Objectif :** écrire des règles qui font vraiment ce que tu crois, et comprendre pourquoi une règle protège un outil mais pas une capacité.

## 3.1 Les trois listes

Dans `.claude/settings.json` (ou un autre fichier de réglages) :

```json
{
  "$schema": "https://json.schemastore.org/claude-code-settings.json",
  "permissions": {
    "allow": ["mcp__routes-spring__routes"],
    "ask":   ["mcp__playwright__browser_click"],
    "deny":  ["mcp__playwright__browser_evaluate"]
  }
}
```

| Liste | Effet |
|---|---|
| `allow` | Claude utilise l'outil sans te demander |
| `ask` | Claude te demande à chaque fois |
| `deny` | Claude ne peut pas l'utiliser |
| (aucune règle) | Claude te demande, comme pour `ask` |

**Ordre d'évaluation : `deny`, puis `ask`, puis `allow`. La première règle qui correspond décide.** Une règle plus précise ne passe pas devant : si `mcp__playwright` est en `deny`, un `allow` sur `mcp__playwright__browser_snapshot` n'y change rien.

## 3.2 La forme des règles MCP

| Règle | Correspond à |
|---|---|
| `mcp__playwright` | Tous les outils du serveur `playwright` |
| `mcp__playwright__*` | Pareil |
| `mcp__playwright__browser_snapshot` | Cet outil seulement |
| `mcp__github__get_*` | Les outils de `github` dont le nom commence par `get_` |

Quatre pièges, tous détectés par `outils/verifier-mcp.py` :

1. **Un joker en `allow` doit venir après `mcp__<serveur>__`.** `mcp__*` ou `mcp__*__read*` en `allow` sont **ignorés**. En `deny`, `mcp__*` bloque tous les outils MCP.
2. **Pas de parenthèses.** `mcp__fichiers__read_file(/etc/*)` est **ignorée** : on ne filtre pas les paramètres d'un outil MCP dans les réglages. Si un paramètre est dangereux, c'est **le serveur** qui doit le refuser (un motif, une serrure dans le code).
3. **Un point ou une espace dans le nom du serveur devient `_`** : le serveur `api.paiement` s'écrit `mcp__api_paiement__…`. Le plus simple : des noms en minuscules et tirets.
4. **Un outil renommé n'est plus couvert.** Une mise à jour de Playwright a renommé `browser_run_code` en `browser_run_code_unsafe` : un `deny` écrit pour l'ancien nom ne protège plus rien, sans aucun message. D'où les versions épinglées, et la relecture de la liste des outils à chaque montée de version.

`claude doctor` signale aussi les entrées de réglages rejetées.

## 3.3 Où écrire les règles

| Fichier | Partagé ? | Usage |
|---|---|---|
| `~/.claude/settings.json` | Non | Tes règles pour tous tes projets |
| `.claude/settings.json` | **Oui** (versionné) | Les règles de l'équipe pour ce projet |
| `.claude/settings.local.json` | Non (à mettre dans `.gitignore`) | Tes assouplissements personnels sur ce projet |
| Réglages gérés (entreprise) | Imposés | Les règles de l'organisation |

Les listes se **cumulent** entre fichiers. Un `deny` venu de n'importe où l'emporte donc toujours.

Détail de sécurité : dans le fichier partagé `.claude/settings.json`, les règles `allow` n'agissent qu'une fois le dossier marqué **de confiance** ; les règles `deny` et `ask` s'appliquent tout de suite. Un dépôt cloné ne peut donc pas s'auto-autoriser des outils avant ton accord.

## 3.4 Une règle protège un outil, pas une capacité

C'est **la** leçon de ce chapitre.

Tu interdis `browser_navigate` pour que Claude n'ouvre pas de sites inconnus. Mais `browser_evaluate` exécute du JavaScript dans la page, et une ligne de JavaScript (`location.href = "…"`) navigue aussi. Tant que `browser_evaluate` est permis, ta règle sur `browser_navigate` ne protège rien.

Même chose hors de MCP :

- interdire `Bash(curl:*)` n'empêche pas un outil MCP « fetch » d'appeler la même adresse ;
- interdire un outil MCP n'empêche pas Claude d'écrire un script Node qui fait la même chose, et de le lancer avec `Bash`.

**Méthode :** avant de classer un outil, demande-toi **quels autres outils obtiennent le même effet**, et classe-les ensemble. Les outils qui peuvent tout faire (exécuter du code, appeler n'importe quelle adresse) vont en `deny`, sinon ils contournent toutes tes autres règles.

Et ajoute la consigne dans `CLAUDE.md` ([modèle](../modeles/config/CLAUDE-mcp.md)) : « si un outil est refusé, s'arrêter et demander, ne pas chercher un autre chemin ». Les permissions bloquent l'outil ; la consigne bloque l'intention.

## 3.5 Classer les outils d'un serveur

La méthode complète est dans [`outils/grille-classement-outils.md`](../outils/grille-classement-outils.md). En bref, pour chaque outil :

| Question | Réponse qui pousse vers… |
|---|---|
| Qu'est-ce qu'il **change** ? Rien, ou ton environnement local seulement | `allow` |
| Il change le **monde extérieur** (site, base, API) | `ask` |
| Il fait **entrer des secrets** dans la conversation (jetons, cookies, données personnelles), même en lecture | `ask` |
| Il **peut faire ce que font les autres** (code arbitraire, adresse quelconque, envoi de fichiers) | `deny` |
| Effet irréversible, et aucun besoin dans ce projet | `deny` |
| Doute | `ask`, assoupli plus tard dans ton `settings.local.json` |

Exemple réel : les 25 outils de Playwright, dans [`exemples/playwright/`](../exemples/playwright/README.md).

## 3.6 Les annotations : des indices, pas des règles

Un serveur peut marquer ses outils (`readOnlyHint`, `destructiveHint`, `idempotentHint`, `openWorldHint`). Claude Code s'en sert pour des choses utiles : un outil en lecture seule et idempotent peut être relancé sans risque après une coupure de connexion, et les appels en lecture seule peuvent tourner en parallèle.

Mais **ce sont des déclarations du serveur**, pas des garanties. Un serveur tiers peut se tromper ou mentir. Les permissions, elles, sont **tes** règles.

## 3.7 Forcer une confirmation depuis le serveur

Un serveur peut exiger ton accord à chaque appel d'un outil, quelles que soient tes règles `allow`, avec la métadonnée `_meta["anthropic/requiresUserInteraction"]: true`. Utile pour l'auteur d'un serveur qui expose une action grave (rembourser, envoyer un message) et veut que ce soit toujours un humain qui valide.

```python
@mcp.tool(meta={"anthropic/requiresUserInteraction": True})
def rembourser(...): ...
```

## À retenir

- `deny` → `ask` → `allow` : **la première règle qui correspond décide**.
- Joker en `allow` seulement **après** `mcp__<serveur>__`. **Pas de parenthèses** pour MCP. Point et espace → `_`.
- **Une règle protège un outil, pas une capacité** : classe ensemble les outils qui obtiennent le même effet, mets en `deny` ceux qui peuvent tout faire.
- Un paramètre dangereux se bloque **dans le code** du serveur, pas dans les réglages.
- Les annotations sont des indices ; les permissions sont tes règles.

**Suite :** [4. MCP ou pas ?](04-choisir-mcp-ou-pas.md)
