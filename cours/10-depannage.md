# 10. Dépannage

> **Objectif :** retrouver vite la cause d'un problème MCP. Symptôme → cause → solution.

**Premier réflexe, toujours :**

```bash
python3 outils/verifier-mcp.py .     # la configuration
claude mcp list                      # l'état des serveurs
```

Puis `/mcp` dans la session, et l'essai hors de Claude Code (`essai.py`, inspecteur) pour savoir si le problème vient du **serveur** ou du **branchement**.

## 10.1 Le serveur ne démarre pas

| Symptôme | Cause probable | Solution |
|---|---|---|
| `failed` dans `claude mcp list` | La commande ne se lance pas : mauvais chemin, `.venv` absent, `dist/` pas compilé | Lance **la commande exacte** de la configuration dans un terminal. `outils/preparer-serveurs.sh` crée les `.venv` et compile |
| Marche dans ton terminal, pas dans Claude Code | Chemin relatif lancé depuis un autre dossier ; variable d'environnement absente côté Claude Code | Chemins en `${CLAUDE_PROJECT_DIR:-.}/…` et lance `claude` depuis la racine ; passe les variables par `"env"` |
| `${CLAUDE_PROJECT_DIR}` apparaît tel quel dans l'erreur | Pas de valeur par défaut : la variable n'existe que pour le serveur | Écris `${CLAUDE_PROJECT_DIR:-.}` |
| Avertissement sur une variable dans `claude mcp list` | `${VARIABLE}` non définie dans ton terminal, sans valeur par défaut | `export VARIABLE=…` avant `claude`, ou ajoute `:-défaut` |
| « En attente d'approbation » | Serveur de `.mcp.json` que tu n'as pas encore approuvé | Lance `claude` et réponds ; `claude mcp reset-project-choices` pour revenir sur un refus |
| Délai dépassé au démarrage | Premier `npx` qui télécharge le paquet, serveur lent | `MCP_TIMEOUT=30000 claude`, ou `"timeout"` dans l'entrée ; lance une fois `npx -y paquet@version --help` pour remplir le cache |
| `ModuleNotFoundError: mcp` | Le serveur tourne avec le Python du système, pas celui du `.venv` | `command` doit être `…/.venv/bin/python` |
| `SyntaxError` ou erreur d'import du SDK | Python < 3.10 | Le SDK `mcp` 2.x demande Python 3.10 ou plus |
| Une entrée HTTP ne marche pas du tout | `url` sans `"type": "http"` : lue comme stdio | Ajoute `"type": "http"` |

## 10.2 Le serveur démarre, mais…

| Symptôme | Cause probable | Solution |
|---|---|---|
| Claude n'utilise pas l'outil | Il ne le trouve pas : description qui ne commence pas par les mots de la demande ; ou deux outils qui se recoupent | Réécris le début de la description (chapitre 7, règle 5). Essaie : « utilise l'outil X » pour confirmer qu'il existe |
| L'outil n'est pas dans `/mcp` | Serveur pas reconnecté après modification ; décorateur oublié ; exception au chargement | Reconnecte dans `/mcp` ; lance `essai.py` pour voir la liste et les journaux |
| « Error executing tool … » sans détail | Exception imprévue dans ton code : le détail n'est **que** dans les journaux du serveur | Reproduis avec `essai.py` : la trace s'affiche sur la sortie d'erreur. Puis transforme le cas en `ToolError` avec une consigne, et ajoute un test |
| Appel bloqué jusqu'au délai, sans réponse | Texte écrit sur la sortie standard sans retour à la ligne : la réponse est corrompue | Cherche `print(`, `console.log`, `process.stdout.write` ; journaux sur `stderr` uniquement |
| « Failed to parse JSONRPC message » dans les journaux | Une ligne parasite sur la sortie standard (souvent un `print` au chargement) | Même solution |
| Claude reçoit du texte au lieu de données | Pas de schéma de sortie : `typing.TypedDict` sur Python < 3.12 | `from typing_extensions import TypedDict` |
| Le serveur lit le mauvais dossier | Racine déduite de `__file__` ou du dossier courant | `CLAUDE_PROJECT_DIR` |
| Résultat coupé, ou rangé dans un fichier | Au-delà de 25 000 tokens ou 50 000 caractères | Borne la sortie dans l'outil (`limite`, `tronque`, `conseil`) plutôt que de relever les seuils |
| Le code modifié ne change rien | Le processus tourne encore avec l'ancien code | `/mcp` → reconnecter, ou nouvelle session. En TypeScript : `npm run build` d'abord |

## 10.3 Les permissions ne font pas ce que tu crois

| Symptôme | Cause probable | Solution |
|---|---|---|
| Un outil en `allow` demande quand même | Règle ignorée : joker non ancré, parenthèses, point dans le nom du serveur ; ou une règle `ask`/`deny` plus large ailleurs ; ou `allow` dans le fichier partagé d'un dossier pas encore de confiance | `outils/verifier-mcp.py` ; `claude doctor` ; cherche la règle dans tous les fichiers de réglages |
| Un outil en `deny` est utilisé | Nom de l'outil changé à une montée de version ; règle écrite pour un autre nom de serveur | `/mcp` pour les noms réels ; versions épinglées ; relis la liste à chaque mise à jour |
| Claude contourne un refus (script, autre outil) | Une règle protège un outil, pas une capacité | Classe ensemble les outils au même effet ; `deny` sur ceux qui peuvent tout faire ; consigne « outil refusé : s'arrêter » dans `CLAUDE.md` |
| Tu veux bloquer un paramètre précis | Impossible dans les réglages pour MCP | Refuse-le **dans le code** du serveur (motif, serrure) |

## 10.4 Playwright

| Symptôme | Cause probable | Solution |
|---|---|---|
| Page bloquée | Origine absente de `--allowed-origins` | Ajoute-la (séparateur `;`) et redémarre le serveur |
| Capture refusée | Chemin hors du projet ou de `.playwright-mcp/` | Enregistre dans `.playwright-mcp/` |
| Mode sombre sans effet | Le site lit le thème au chargement | Émule, **puis recharge** |
| Capture d'une page à moitié dessinée | Animations | Attends (`browser_wait_for`) avant de capturer |
| Tu es connecté avec ton vrai compte | Profil persistant | `--isolated` |
| Les outils ont changé de nom | `npx` sans version | Épingle `@playwright/mcp@x.y.z` |

## 10.5 Les tests

| Symptôme | Cause probable | Solution |
|---|---|---|
| Les tests passent même quand tu casses la règle | Le test ne met pas la règle à l'épreuve (fausse API trop gentille, aucun cas qui dépend de la règle) | Écris le cas qui ne passe **que** si la règle est là ; vérifie que la fausse API n'a reçu aucun appel (`assert appels == []`) |
| Les tests dépendent de ta machine | Ils lisent le vrai projet ou la vraie clé | `tmp_path`, `monkeypatch`, fausse API |
| Test stdio qui ne trouve pas le serveur | Chemin relatif au dossier courant de pytest | Chemins construits depuis `Path(__file__)` dans le test |

## Si rien de tout ça ne marche

1. Réduis : un serveur minimal (chapitre 5.2) marche-t-il au même endroit ?
2. Compare : `essai.py` marche-t-il ? Alors le problème est dans le branchement, pas dans le serveur.
3. Lance `claude --debug` pour voir les échanges et les erreurs de démarrage des serveurs.
4. Relis la documentation officielle : <https://code.claude.com/docs/en/mcp>.

**Retour au [sommaire](../README.md).**
