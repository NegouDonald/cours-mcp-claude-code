# 1. Comprendre MCP

> **Objectif :** savoir expliquer ce qu'est MCP, ce que fait un serveur, comment Claude Code voit ses outils, et ce qui se passe pendant un appel.

## 1.1 La définition

**MCP** (*Model Context Protocol*) est un protocole ouvert : une façon standard, pour une application d'IA, de se brancher sur des outils et des données extérieurs.

- **Claude Code est le client.** Il lance ou contacte des serveurs, leur demande ce qu'ils savent faire, et appelle leurs outils quand Claude le décide.
- **Un serveur MCP est un programme** qui expose des capacités : lire les routes d'un backend, piloter un navigateur, consulter un paiement, interroger une base.
- **Le protocole est commun** : un serveur écrit une fois marche avec Claude Code, Claude Desktop et tout autre client MCP.

Sans MCP, Claude ne peut agir qu'avec ses outils intégrés (lire et écrire des fichiers, lancer des commandes). Avec MCP, tu lui donnes des **capacités nouvelles et délimitées**.

## 1.2 L'image à retenir : la réception d'un hôtel (suite)

Le cours sur les skills comparait Claude Code à une réception d'hôtel. On continue :

| À la réception | Dans Claude Code |
|---|---|
| Le règlement affiché derrière le comptoir | `CLAUDE.md` |
| Le classeur des procédures | Les skills |
| **Le terminal de paiement, le téléphone de la compagnie de taxis, le logiciel de réservation** | **Les serveurs MCP** : des appareils branchés, chacun avec ses boutons |
| **Les boutons de chaque appareil** (« encaisser », « consulter une réservation ») | **Les outils** du serveur |
| **Ce que le gérant autorise** : le réceptionniste peut consulter les réservations seul, mais doit appeler le gérant pour un remboursement | **Les permissions** : `allow`, `ask`, `deny` |

Un skill dit **comment** faire une tâche. Un serveur MCP donne **de quoi** la faire. Les permissions disent **jusqu'où**.

## 1.3 Ce qu'un serveur peut offrir

| Primitive | Qui la déclenche | Dans Claude Code | Exemple |
|---|---|---|---|
| **Outil** (*tool*) | Claude, quand il en a besoin | Appel automatique, soumis aux permissions | `routes`, `browser_snapshot`, `statut_paiement` |
| **Ressource** (*resource*) | Toi, en la citant | `@serveur:protocole://chemin` dans ton message | `@modele-python:marqueurs://resume` |
| **Prompt** | Toi, comme une commande | `/mcp__serveur__prompt arguments` | `/mcp__modele-python__trier_marqueurs FIXME` |

En pratique, **les outils font 95 % du travail**. Les ressources et les prompts sont utiles, mais facultatifs.

## 1.4 Les transports : comment Claude Code parle au serveur

| Transport | Le serveur est… | Usage typique |
|---|---|---|
| **stdio** | un processus lancé par Claude Code sur ta machine. Les messages passent par l'entrée et la sortie standard | Tes serveurs maison, Playwright, tout ce qui lit ton projet |
| **HTTP** (*Streamable HTTP*) | un service web, sur ta machine ou ailleurs | Services hébergés (documentation, GitHub, Sentry…), serveurs partagés par une équipe |
| **SSE** | un service web, ancienne version | Obsolète : préfère HTTP |

Conséquence importante du stdio : **la sortie standard du serveur porte le protocole**. Tout texte qui y est écrit en plus (un `print()`, un `console.log`) se mélange aux messages. Le chapitre 5 montre ce qui casse exactement.

## 1.5 Comment Claude voit les outils

Claude ne charge pas tout d'un coup. Au début de la session, Claude Code ne met dans le contexte que **le nom des outils** et les **instructions de chaque serveur** ; la description complète d'un outil est chargée quand Claude cherche un outil pour sa tâche (*tool search*).

Conséquences pour toi, quand tu écris un serveur :

- **Le nom compte.** `routes` ou `statut_paiement` se comprennent seuls ; `outil1` non.
- **Les premiers mots de la description comptent le plus** : ce sont eux que Claude lit pour décider. Les instructions du serveur et les descriptions chargées d'emblée sont coupées à 4 096 caractères ; une description chargée par la recherche, à 16 384.
- Chaque outil s'appelle, pour les permissions, **`mcp__<serveur>__<outil>`** : `mcp__playwright__browser_snapshot`.

## 1.6 Le trajet d'un appel

```
Toi : « Quelles routes de quiz n'ont pas d'annotation de sécurité ? »
  │
  ▼
Claude choisit l'outil mcp__routes-spring__routes { module: "quizs", sans_protection: true }
  │
  ▼
Claude Code vérifie les permissions : deny ? ask ? allow ?      ← chapitre 3
  │  (si ask : il te demande)
  ▼
Le client envoie la demande au serveur (stdio ou HTTP)
  │
  ▼
Le serveur valide les arguments contre le schéma, exécute, répond :  ← chapitres 5 et 7
  - un résultat structuré (structuredContent) et/ou du texte,
  - ou une erreur (isError) avec un message
  │
  ▼
Claude Code limite la taille du résultat, puis le met dans le contexte  ← chapitre 2
  │
  ▼
Claude lit le résultat et te répond
```

Chaque flèche est un endroit où quelque chose peut mal tourner, et donc un endroit où tu peux mettre un garde-fou. Ce cours les reprend un par un.

## 1.7 Ce qui va dans un serveur, et ce qui n'y va pas

Un serveur MCP n'est **pas** la bonne réponse à tout. Le chapitre 4 donne la grille complète ; l'essentiel :

| Besoin | Meilleure réponse |
|---|---|
| Une **méthode** (les étapes d'une revue, d'un audit) | Un skill |
| Un **fait permanent** du projet (commandes, conventions) | `CLAUDE.md` |
| Un outil en ligne de commande qui existe déjà (`git`, `gh`, `docker`) | Le CLI + des permissions `Bash(...)` |
| Garder un **état** entre deux actions (un navigateur ouvert) | MCP |
| Utiliser un **secret** sans qu'il passe par la conversation | MCP (ou un script appelé par un skill) |
| Une analyse que Claude refait **toujours de la même façon**, et qu'il rate parfois | MCP (ou un script) |

## À retenir

- Claude Code est le **client**, un serveur MCP **expose des outils**, les permissions **délimitent**.
- Trois primitives : **outils** (Claude les appelle), **ressources** (tu les cites avec `@`), **prompts** (tu les lances avec `/mcp__…`).
- **stdio** pour le local, **HTTP** pour le distant. En stdio, la sortie standard appartient au protocole.
- Claude choisit un outil sur son **nom** et les **premiers mots de sa description**.
- Un outil s'appelle `mcp__<serveur>__<outil>` dans les permissions.

**Suite :** [2. Brancher un serveur](02-brancher-un-serveur.md)
