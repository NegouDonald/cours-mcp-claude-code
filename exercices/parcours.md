# Parcours pratique : maîtriser MCP avec Claude Code en 6 niveaux

Ce parcours se fait **sur un vrai projet** à toi. Chaque niveau tient en une séance. Ne passe au suivant que lorsque tu sais répondre à la question de contrôle sans regarder.

**Avant de commencer :**
- Claude Code installé, Python 3.10 ou plus, Node 20 ou plus ;
- un projet avec un `CLAUDE.md`, `git status` propre, une branche de travail : `git checkout -b exercice/mcp` ;
- **rappel** : si un push sur `main` déploie ton projet, ne pousse rien pendant les exercices.

---

## Niveau 1 — Brancher un serveur existant

**Objectif :** portées, `.mcp.json`, version épinglée. Chapitres [1](../cours/01-comprendre.md) et [2](../cours/02-brancher-un-serveur.md).

1. Branche la documentation de Claude Code pour tous tes projets :
   `claude mcp add --scope user --transport http claude-code-docs https://code.claude.com/docs/mcp`
2. Copie [`exemples/playwright/mcp.json`](../exemples/playwright/mcp.json) en `.mcp.json` dans ton projet, avec l'adresse de ton frontend dans `--allowed-origins`.
3. `claude mcp list`, puis lance `claude` et approuve le serveur. `/mcp` : compte les outils de Playwright.
4. Demande : « Ouvre la page d'accueil et dis-moi ce que tu vois. »

**Résultat attendu :** deux serveurs `connected`, et Claude décrit ta page.

**Question de contrôle :** si `playwright` existe en portée `local` **et** dans `.mcp.json`, lequel est utilisé, et ses options sont-elles fusionnées ?
<details><summary>Réponse</summary>

Celui de la portée `local`, qui passe avant `project`. Il est pris **entier** : aucune option de `.mcp.json` n'est reprise. C'est une cause classique de « j'ai ajouté `--isolated` dans `.mcp.json` et ça ne change rien ».
</details>

---

## Niveau 2 — Classer les outils

**Objectif :** `allow` / `ask` / `deny`, et la règle « un outil, pas une capacité ». Chapitre [3](../cours/03-permissions.md).

1. Sans regarder l'exemple, classe les 25 outils de Playwright avec la [grille](../outils/grille-classement-outils.md). Écris-les dans `.claude/settings.json`.
2. Compare avec [`exemples/playwright/settings.json`](../exemples/playwright/settings.json). Pour chaque différence, écris une phrase de justification (la tienne ou celle de l'exemple).
3. `python3 outils/verifier-mcp.py .` : 0 erreur.
4. Ajoute exprès `"mcp__playwright__browser_click(selector:#payer)"` en `deny` et `"mcp__*"` en `allow`, relance le vérificateur, lis les messages, puis retire-les.
5. Dans Claude Code : vérifie qu'un outil `allow` ne demande rien et qu'un `ask` demande.

**Question de contrôle :** tu mets `browser_navigate` en `deny` pour empêcher Claude d'ouvrir un site inconnu. Pourquoi ça ne suffit pas, et que faut-il faire de plus ?
<details><summary>Réponse</summary>

Une règle protège un outil, pas une capacité : `browser_evaluate` peut naviguer avec une ligne de JavaScript, et `browser_run_code_unsafe` peut tout faire. Il faut les mettre en `deny` aussi, et ajouter dans `CLAUDE.md` la consigne de s'arrêter quand un outil est refusé (sinon Claude peut écrire un script qui fait la même chose).
</details>

---

## Niveau 3 — Choisir

**Objectif :** la grille de décision. Chapitre [4](../cours/04-choisir-mcp-ou-pas.md).

Pour chacun de ces besoins, donne la solution (aucun outil, CLI + permissions, skill, `CLAUDE.md`, MCP, skill + script) et la question de la grille qui décide :

1. Voir l'état des conteneurs Docker de ton serveur de développement.
2. Vérifier qu'un paiement de test est bien passé chez ton prestataire.
3. Lancer une migration SQL en production.
4. Lister les routes de ton backend et leur protection.
5. Les étapes d'une revue avant commit.
6. « Les messages de commit sont en français. »
7. Tester le parcours d'inscription dans un vrai navigateur.

**Question de contrôle :** pourquoi pas un serveur MCP pour `docker ps` ?
<details><summary>Réponse</summary>

Question 4 de la grille : un CLI connu fait déjà le travail, et Claude le connaît. `Bash(docker ps:*)` en `allow` suffit. Un serveur ajouterait du code à maintenir, du contexte et une surface à classer, sans rien apporter. (Réponses : 1 CLI, 2 MCP (secret), 3 aucun outil, 4 MCP (toujours pareil), 5 skill, 6 `CLAUDE.md`, 7 MCP Playwright (état) + éventuellement un skill.)
</details>

---

## Niveau 4 — Écrire son premier serveur

**Objectif :** le SDK, la sortie standard, les tests. Chapitres [5](../cours/05-ecrire-un-serveur.md) et [8](../cours/08-tester.md).

1. `outils/nouveau-serveur.sh marqueurs ~/projets/mon-app` : lis toute la sortie.
2. `essai.py` sur ton vrai projet : combien de TODO ?
3. Branche-le en portée `local` avec la commande affichée, ajoute la règle `allow`, puis demande à Claude, **sans nommer l'outil** : « Où sont les FIXME dans le backend ? »
4. Ajoute un `print("bonjour")` **au début** de `server.py` (avant `mcp = …`). Lance `essai.py`. Que vois-tu ? Retire-le.
5. Remplace `from typing_extensions import TypedDict` par `from typing import TypedDict`, et lance les tests **avec Python 3.10 ou 3.11** s'il est installé. Quel test échoue, et pourquoi ? Remets la ligne.

**Question de contrôle :** une exception imprévue dans ton outil (un bug) : que reçoit Claude, et où est le détail ?
<details><summary>Réponse</summary>

Claude reçoit seulement « Error executing tool … », en erreur. Le détail (la trace) est dans les journaux du serveur, sur la sortie d'erreur : tu le vois avec `essai.py` ou l'inspecteur. C'est une protection (une exception peut contenir des données). Les erreurs prévues, elles, se signalent avec `ToolError` et un message qui dit quoi corriger.
</details>

---

## Niveau 5 — Concevoir un outil

**Objectif :** les sept règles, la fiche, le test qui casse. Chapitre [7](../cours/07-concevoir-des-outils.md).

1. Choisis un vrai besoin de ton projet qui passe la grille du niveau 3 vers MCP.
2. Remplis la [fiche](../modeles/config/fiche-outil.md) **entièrement**, y compris « ce que le résultat ne prouve pas ». Fais-la relire par Claude : « Trouve les contradictions et les cas non couverts de cette fiche. Ne code rien. »
3. Écris **d'abord les tests**, un par ligne de la fiche. Ils échouent.
4. Écris l'outil. Les tests passent.
5. Pour chaque règle de sécurité, **casse-la** et vérifie qu'un test échoue.
6. Variante pour aller plus loin : implémente la [fiche v2 de `routes-spring`](../exemples/routes-spring/FICHE-v2.md) (accès effectif) sur ton backend Spring.

**Question de contrôle :** ton outil renvoie 50 résultats sur 300. Que doit contenir la réponse pour que Claude ne se trompe pas ?
<details><summary>Réponse</summary>

Le `total` (300), le nombre affiché (50), un indicateur `tronque` à vrai, et un `conseil` qui dit comment affiner (préciser le dossier, le module, un filtre) plutôt que de demander une limite plus grande. Sans ça, Claude prend 50 pour la totalité.
</details>

---

## Niveau 6 — Un skill qui pilote MCP

**Objectif :** capacité, méthode, limites. Chapitre [9](../cours/09-skills-et-mcp.md).

1. Installe [`exemples/verif-responsive`](../exemples/verif-responsive/) dans `.claude/skills/`. Remplis `pages.md` avec tes vraies pages et les règles de contenu de ton site.
2. Lance `/verif-responsive accueil` et lis **chaque capture** dans `.playwright-mcp/`. Le compte rendu correspond-il à ce que tu vois ?
3. Trouve un défaut que le skill **n'a pas vu**. Écris la consigne précise qui l'aurait vu, ajoute-la, relance.
4. Écris ton propre skill qui utilise **ton** serveur du niveau 5 (sur le modèle de `audit-acces`, chapitre 9.6).

**Question de contrôle :** ton skill dit « ne clique que sur le bouton du menu ». Qu'est-ce qui le garantit vraiment ?
<details><summary>Réponse</summary>

Rien dans le skill : un skill n'ajoute aucun droit et n'en retire aucun. La garantie vient de la permission `ask` sur `browser_click`, qui te montre chaque clic avant qu'il ait lieu. Le skill oriente Claude à l'intérieur des limites fixées par les permissions.
</details>

---

## Projet final

Choisis un de tes autres projets (Negou Tech, un site client, une API) et, en partant de zéro :

1. une ligne dans `CLAUDE.md` par serveur MCP utile, avec ses règles ([modèle](../modeles/config/CLAUDE-mcp.md)) ;
2. au moins un serveur existant, épinglé et classé ;
3. au moins un serveur maison, créé avec `nouveau-serveur.sh`, avec sa fiche, ses tests, et un test qui casse ;
4. `python3 outils/verifier-mcp.py .` : 0 erreur ;
5. la [liste de contrôle](../outils/checklist-nouveau-serveur.md) entièrement cochée ;
6. un commit relu **sur le diff**.
