# Liste de contrôle : un nouveau serveur MCP

Coche dans l'ordre. Une case non cochée = le serveur n'est pas fini.

## Avant le code

- [ ] **MCP est le bon choix** : la grille du [chapitre 4](../cours/04-choisir-mcp-ou-pas.md) mène à MCP (état entre actions, secret, ou outil que Claude complète toujours de la même façon), pas à un CLI existant ni à un skill.
- [ ] **Une fiche par outil** (`FICHE.md`), toutes les cases remplies, y compris « ce que le résultat ne prouve pas ».
- [ ] **Lecture et écriture séparées.** Un outil qui écrit a sa propre fiche, sa propre règle (`ask` au minimum), et si possible son propre serveur.
- [ ] **Le pire cas est empêché dans le code**, pas seulement dans la description : chemin hors du projet, hôte de production, clé de production, identifiant qui vise un autre chemin.

## Le code

- [ ] Créé avec `outils/nouveau-serveur.sh` (ou copié d'un modèle), nom en minuscules et tirets.
- [ ] Rien sur la sortie standard : journaux sur `stderr`, pas de `print()` ni de `console.log`.
- [ ] Racine du projet lue dans `CLAUDE_PROJECT_DIR`, aucun chemin de ta machine en dur.
- [ ] Chaque entrée : type précis, liste fermée ou motif, bornes, description d'une ligne.
- [ ] Sortie structurée (`TypedDict` de `typing_extensions` en Python, `outputSchema` en TypeScript).
- [ ] Sortie bornée, avec `total`, `tronque` et un conseil pour affiner.
- [ ] Erreurs prévues : `ToolError` (ou `isError: true`) avec un message qui dit **quoi corriger**. Aucune donnée sensible dans les messages.
- [ ] Annotations : `readOnlyHint`, `destructiveHint`, `idempotentHint`, `openWorldHint` exactes.
- [ ] Description : les mots de recherche d'abord, quand l'utiliser, la limite principale, « lecture seule ». L'essentiel dans les 4 096 premiers caractères.
- [ ] `instructions=` du serveur : une ou deux phrases, ce qu'il fait et ce qu'il ne fait pas.

## Secrets (si le serveur appelle une API)

- [ ] La clé est lue dans une variable d'environnement ou un fichier `600` hors du dépôt, installée par toi dans ton terminal.
- [ ] Elle n'apparaît ni dans les résultats, ni dans les erreurs, ni dans les journaux (testé).
- [ ] Hôte vérifié (https + liste d'hôtes), redirections refusées, délai maximal.
- [ ] Sandbox ou clé de test si elle existe, avec une serrure sur le préfixe de la clé.
- [ ] Seuls les champs utiles de la réponse reviennent à Claude.

## Les tests

- [ ] Un test par ligne de la fiche, avec le client MCP en mémoire.
- [ ] Un test qui lance le **vrai processus** en stdio.
- [ ] Pour une API : une **fausse API** (`httpx.MockTransport`), jamais la vraie dans les tests automatiques.
- [ ] **Un test a échoué au moins une fois** : tu as retiré une règle exprès et vu le test passer au rouge.
- [ ] `essai.py` (ou `npm run essai`) donne le résultat attendu sur le vrai projet.

## Le branchement

- [ ] Portée choisie : `local` pour essayer, `project` (`.mcp.json`) pour l'équipe, `user` pour un outil personnel valable partout.
- [ ] Dans `.mcp.json` : chemins en `${CLAUDE_PROJECT_DIR:-.}/…`, secrets en `${VARIABLE}`, paquets `npx` épinglés.
- [ ] Règle de permission écrite, outil par outil : `allow` pour la lecture bornée, `ask` pour ce qui agit ou sort de la machine, `deny` pour ce qui contourne les autres règles.
- [ ] `python3 outils/verifier-mcp.py <projet>` : 0 erreur.
- [ ] `claude mcp list` : le serveur est `connected`. `/mcp` : les outils attendus apparaissent.
- [ ] Un vrai essai dans Claude Code, avec une demande en langage naturel : Claude trouve l'outil seul, la permission se comporte comme prévu.
- [ ] `CLAUDE.md` du projet : le serveur et ses règles sont décrits ([modèle](../modeles/config/CLAUDE-mcp.md)).

## Le commit

- [ ] Relu **sur le diff**, pas sur le résumé de Claude.
- [ ] Pas de `.venv`, `node_modules`, `dist`, clé ou `settings.local.json` dans le commit.
- [ ] Un commit pour le serveur, séparé des corrections de l'application.
