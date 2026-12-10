# 9. Skills et MCP ensemble

> **Objectif :** écrire un skill qui pilote un serveur MCP, en sachant ce que le skill peut et ne peut pas garantir.

L'exemple complet : [`exemples/verif-responsive/`](../exemples/verif-responsive/).

## 9.1 Qui fait quoi

| Pièce | Rôle | Dans `verif-responsive` |
|---|---|---|
| **Serveur MCP** | La **capacité** | Playwright : ouvrir, redimensionner, capturer, lire la console |
| **Skill** | La **méthode** | Trois formats dans un ordre fixe, quoi regarder sur chaque capture, le menu mobile, le mode sombre, le compte rendu |
| **Permissions** | Les **limites** | `browser_click` en `ask`, `browser_evaluate` en `deny` |
| **`CLAUDE.md`** | Les **règles du projet** | « Navigateur : uniquement `mcp__playwright__`, sinon s'arrêter » |
| **Fichiers du skill** | Les **données** | `pages.md` : les seules adresses autorisées |

Sans le skill, Claude sait utiliser Playwright mais vérifie une page différemment à chaque fois. Sans le serveur, le skill n'a pas de navigateur. Sans les permissions, rien ne garantit que les consignes sont respectées.

## 9.2 Un skill n'ajoute aucun droit

C'est la règle centrale. Un skill est **du texte que Claude lit** : il oriente, il ne bloque pas.

- « Les seuls clics permis ouvrent puis referment le menu » : une **consigne**. La **garantie**, c'est `browser_click` en `ask`, qui te montre chaque clic.
- « N'ouvre que les adresses de `pages.md` » : une consigne. Le garde-fou, c'est `--allowed-origins` (qui n'est pas une barrière de sécurité) et `browser_navigate` en `ask`.
- `allowed-tools` dans l'en-tête d'un skill **pré-approuve** des outils pendant le tour où le skill est actif ; les outils non listés suivent tes réglages normaux. Ce n'est pas une liste restrictive : ça ne retire rien.

Donc : **tout ce qui doit être garanti va dans les permissions** ; le skill dit comment travailler à l'intérieur de ces limites.

## 9.3 L'en-tête d'un skill qui pilote MCP

```yaml
---
name: verif-responsive
description: Vérifie l'affichage d'une page publique du site sur mobile, tablette et ordinateur, en clair et en sombre, avec les outils Playwright, puis rend un compte rendu sans rien corriger.
disable-model-invocation: true
argument-hint: "[page] [local|prod]"
arguments: [page, environnement]
---
```

| Champ | Pourquoi ici |
|---|---|
| `disable-model-invocation: true` | Le skill ouvre un navigateur et fait des captures : c'est toi qui décides quand. Sa description ne coûte alors rien au contexte |
| `arguments: [page, environnement]` | Arguments **nommés** : `$page` et `$environnement` dans le corps. Un argument absent devient une chaîne vide (alors qu'un `$1` absent resterait écrit tel quel) |
| `argument-hint` | Ce que tu vois en tapant `/verif-responsive` |

Le corps nomme les outils par leur nom court (`browser_resize`, `browser_take_screenshot` avec `fullPage`) : Claude les reconnaît, et toi tu sais exactement quelles permissions le skill demandera.

## 9.4 Écrire les étapes pour un vrai navigateur

Les leçons des trois passages réels de `verif-responsive` :

| Ce qui a raté | Pourquoi | La consigne qui corrige |
|---|---|---|
| Claude hésitait à refermer le menu | La v1 disait « un seul clic » **et** « vérifie que le menu se ferme » : contradiction | « Les seuls clics permis ouvrent puis referment le menu » |
| Le mode sombre ne changeait rien | Le site ne lit le thème du système qu'au chargement | « Émule le schéma sombre, **puis recharge la page** » |
| Titres incomplets, blocs grisés | Animations d'entrée, blocs qui n'apparaissent qu'au défilement | « Attends 3 s » ; « capture un bloc grisé seul avant de le signaler » |
| Capture refusée | Playwright n'écrit que dans le projet et `.playwright-mcp/` | « Enregistre les captures dans `.playwright-mcp/<page>-<env>-<format>.png` » |
| Le défaut principal (menu mobile sans fond) n'était pas vu | La consigne disait seulement « le menu s'ouvre » | « Le menu a un fond opaque, et **tout** le contenu derrière est masqué ou assombri » |
| L'e-mail affiché et le lien `mailto:` différaient | Seul le texte affiché était lu | « Regarde l'adresse des liens, pas seulement le texte » |

Trois enseignements :

1. **Un skill s'écrit en le faisant tourner**, puis en lisant le résultat capture par capture. Aucune de ces corrections ne se devinait à l'avance.
2. **Une consigne vague ne voit pas le défaut.** « Vérifie le menu » ne trouve rien ; « fond opaque, tout le contenu derrière masqué » trouve le bug.
3. **Les contradictions bloquent Claude.** Relis le skill en cherchant deux phrases qui ne peuvent pas être vraies ensemble.

## 9.5 Les règles de fin

Un skill qui observe se termine par :

- un **compte rendu au format fixe** (`rapport.md`) : tableau format / problème / gravité / élément / capture, puis ce qui n'a **pas** pu être vérifié ;
- **« Rien n'a été corrigé. »** La correction est une autre tâche, avec sa propre relecture.

Et un skill qui sépare les **défauts du site** de ce qui vient de **l'outil** (« une requête bloquée par `--allowed-origins` n'est pas un défaut du site ») évite de te faire chercher des bugs qui n'existent pas.

## 9.6 Un skill pour utiliser ton propre serveur

Le même schéma vaut pour tes serveurs. Exemple : un skill `audit-acces` qui

1. appelle `mcp__routes-spring__routes` avec `sans_protection: true` ;
2. pour chaque route, ouvre `fichier:ligne` et la configuration de sécurité ;
3. classe : protégée ailleurs / ouverte volontairement / à corriger ;
4. rend un tableau, sans rien modifier, en répétant la limite de l'outil.

Le serveur donne la liste fiable ; le skill donne la méthode d'audit ; la règle `allow` sur `routes` (lecture seule) le rend fluide.

## À retenir

- **Serveur = capacité, skill = méthode, permissions = limites, `CLAUDE.md` = règles du projet.**
- **Un skill n'ajoute aucun droit** ; `allowed-tools` pré-approuve, ne restreint pas.
- `disable-model-invocation: true` pour un skill qui agit ; arguments **nommés**.
- Écris les étapes **en faisant tourner le skill**, et chasse les contradictions.
- Fin : compte rendu fixe, « non vérifié », **rien corrigé**.

**Suite :** [10. Dépannage](10-depannage.md)
