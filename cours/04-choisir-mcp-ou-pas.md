# 4. MCP ou pas ?

> **Objectif :** savoir, devant un besoin, s'il faut un serveur MCP, un skill, un script, un CLI existant ou simplement une ligne dans `CLAUDE.md`.

Écrire un serveur est facile. Le maintenir, le sécuriser et le tester l'est moins. Le bon réflexe est de **commencer par la solution la plus simple** et de ne monter vers MCP que si elle ne suffit pas.

## 4.1 La grille de décision

Pose les questions **dans l'ordre**. La première réponse « oui » donne la solution.

| # | Question | Si oui |
|---|---|---|
| 1 | L'action est-elle **interdite** dans ce projet (payer, supprimer en production, écrire sur le serveur) ? | **Aucun outil.** Une règle `deny` et une consigne dans `CLAUDE.md`. Claude te donne la commande, tu la lances |
| 2 | Faut-il un **secret** (clé d'API, mot de passe) ? | **MCP**, ou un **script appelé par un skill**, qui lit le secret lui-même. Jamais le secret dans la conversation |
| 3 | Faut-il garder un **état entre deux actions** (navigateur ouvert, connexion, session) ? | **MCP** : un script relancé à chaque fois repart de zéro |
| 4 | Un **CLI connu** fait-il déjà le travail (`git`, `gh`, `docker`, `kubectl`, `psql`) ? | **Le CLI + des permissions `Bash(...)`.** Claude les connaît déjà ; un serveur MCP ajouterait une couche à maintenir |
| 5 | Sinon : une analyse ou une action que Claude doit faire **toujours de la même façon** | **MCP ou skill + script.** MCP si l'action sert souvent, dans plusieurs projets ou plusieurs clients ; un script si c'est propre à un skill |
| — | Une **méthode** (des étapes, des critères) plutôt qu'une capacité | **Un skill** |
| — | Un **fait** stable du projet | **`CLAUDE.md`** |

## 4.2 Les cas réels de ce cours, passés à la grille

| Besoin | Réponse | Pourquoi |
|---|---|---|
| Vérifier l'affichage d'un site sur plusieurs formats | **MCP** (Playwright) **+ un skill** (`verif-responsive`) | Q3 : le navigateur garde la page, la taille, le menu ouvert. La méthode (formats, ordre, compte rendu) est un skill |
| Consulter un paiement de test AangaraaPay | **MCP** (`aangaraapay-test`) | Q2 : la clé ne doit jamais passer par la conversation |
| Lister les routes Spring et leur protection | **MCP** (`routes-spring`) | Q5 : Claude le faisait à la main, de façon différente à chaque fois, et se trompait de ligne. L'outil le fait toujours pareil, et il sert sur tous les projets Spring |
| Voir les conteneurs Docker qui tournent | **CLI** : `Bash(docker ps:*)` en `allow` | Q4 : `docker ps` existe et Claude le connaît |
| Ouvrir une pull request | **CLI** : `gh pr create` en `ask` | Q4 |
| Lancer une migration SQL sur la base de production | **Aucun outil** | Q1 : Claude écrit le SQL, tu le lances toi-même après relecture |
| « Toujours écrire les messages de commit en français » | **`CLAUDE.md`** | Un fait du projet |
| Les étapes d'une revue de sécurité | **Skill** | Une méthode |

## 4.3 Serveur maison ou serveur existant ?

Avant d'écrire un serveur, cherche s'il existe : beaucoup de services publient un serveur MCP officiel (navigateur, GitHub, bases de données, outils de suivi). Un serveur existant :

- ✅ est maintenu par d'autres ;
- ⚠️ expose souvent **plus d'outils** que tu n'en veux : classe-les tous (chapitre 3), et mets en `deny` ce qui ne te sert pas ;
- ⚠️ change de version : **épingle-la** et relis la liste des outils à chaque montée ;
- ⚠️ s'exécute sur ta machine avec tes droits : préfère les serveurs officiels des éditeurs, et lis ce qu'il fait avant de l'approuver.

Écris ton propre serveur quand le besoin est **propre à ton projet** (`routes-spring`), quand tu veux **moins** que ce qu'offre le serveur existant (un seul outil en lecture au lieu de vingt), ou quand il faut des **serrures** que le serveur existant n'a pas (sandbox seulement).

## 4.4 Skill + script, l'alternative légère

Un skill peut appeler un script avec `Bash` : c'est souvent suffisant pour une analyse ponctuelle. Comparaison :

| | Skill + script | Serveur MCP |
|---|---|---|
| Mise en place | Un fichier `SKILL.md` + un script | Un serveur, un environnement, une entrée `.mcp.json` |
| Validation des entrées | À la main dans le script | Par le schéma, avant d'exécuter |
| Permissions | Sur `Bash(chemin/du/script:*)` | Outil par outil |
| Réutilisable dans d'autres clients MCP | Non | Oui |
| Garde un état | Non | Oui |
| Le résultat | Du texte | Des données structurées et un schéma |

## 4.5 Le coût d'un serveur, à ne pas oublier

- **Du contexte** : chaque outil ajoute au moins son nom au début de chaque session, et sa description quand Claude le cherche.
- **De la surface** : chaque outil est une capacité de plus à classer et à surveiller.
- **De la maintenance** : dépendances, versions du SDK, tests à faire tourner.

Un serveur avec **un ou deux outils précis** vaut mieux qu'un serveur avec quinze outils « au cas où ».

## À retenir

- Questions dans l'ordre : **interdit ? secret ? état ? CLI connu ?** Sinon MCP ou skill + script.
- Une **méthode** → skill. Un **fait** → `CLAUDE.md`. Une **capacité** → MCP ou CLI.
- Un serveur existant se **classe**, s'**épingle** et se **lit** avant d'être approuvé.
- Peu d'outils, précis.

**Suite :** [5. Écrire un serveur](05-ecrire-un-serveur.md)
