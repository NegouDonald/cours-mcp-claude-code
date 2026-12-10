# 6. Secrets et API

> **Objectif :** donner à Claude l'accès à une API protégée par une clé, sans que la clé passe par la conversation, et sans qu'une erreur de configuration touche la production.

Le modèle complet : [`modeles/serveur-python-api/`](../modeles/serveur-python-api/). L'exemple réel : [`exemples/paiement-sandbox/`](../exemples/paiement-sandbox/).

## 6.1 Le principe : la clé ne voyage jamais par Claude

Tout ce qui entre dans la conversation (ton message, un résultat d'outil, un message d'erreur, la sortie d'une commande) peut être relu, résumé, recopié dans un fichier, envoyé à un autre outil. Donc :

| La clé ne doit jamais être… | Parce que… |
|---|---|
| tapée dans la conversation | elle est dans l'historique |
| écrite dans `.mcp.json` ou `settings.json` | ces fichiers sont versionnés |
| passée à `claude mcp add --env` | elle est écrite en clair dans `~/.claude.json` |
| renvoyée dans un résultat ou une erreur | elle entre dans le contexte |
| écrite dans les journaux | les journaux se copient, se collent, se partagent |
| lue par Claude avec `cat`, `grep` ou `source` | même raison |

**Le serveur lit la clé lui-même**, au moment de l'appel, et ne la rend jamais.

## 6.2 Où mettre la clé

### Un fichier hors du dépôt, droits 600

```bash
mcp-servers/paiements/configurer-cle.sh paiements
# → ~/.config/paiements/cle, lisible par toi seul
```

Le script lit la clé sans l'afficher (`read -s`), crée le fichier avec `umask 077` et vérifie les droits. Le serveur refuse un fichier lisible par d'autres :

```python
if FICHIER_CLE.stat().st_mode & (stat.S_IRWXG | stat.S_IRWXO):
    raise ToolError("Le fichier de la clé est lisible par d'autres utilisateurs : appel refusé. …")
```

### Une variable d'environnement, transmise par nom

Si ton équipe utilise un gestionnaire de secrets qui remplit l'environnement :

```json
"env": { "PAIEMENTS_CLE": "${PAIEMENTS_CLE}" }
```

Le fichier partagé ne contient que le **nom** ; la valeur vient de ton terminal au lancement de `claude`.

### Pour un serveur HTTP distant

```json
"headers": { "Authorization": "Bearer ${SERVICE_TOKEN}" }
```

Quand le service le propose, préfère l'authentification par navigateur (OAuth) gérée par `/mcp` : tu n'as alors aucune clé à stocker.

## 6.3 Les serrures : se protéger de ses propres erreurs

Une serrure est une vérification **dans le code**, avant l'appel, qui refuse une situation dangereuse même si la configuration est fausse. Il en faut **au moins deux, indépendantes** : une erreur humaine sur l'une est rattrapée par l'autre.

| Serrure | Ce qu'elle refuse | Code |
|---|---|---|
| **Hôte** | Une adresse en `http://`, ou vers un hôte non prévu | `urlsplit(URL_BASE)` : `scheme == "https"` et `hostname in HOTES_AUTORISES` |
| **Chemin** | La production quand le sandbox est sur le même hôte | Le chemin doit finir par `/sandbox` |
| **Préfixe de clé** | Une clé de production | `cle.startswith("TEST-")` |
| **Redirection** | Être emmené, avec la clé, vers un autre hôte | `httpx.AsyncClient(follow_redirects=False)` |
| **Entrée** | Un identifiant qui vise un autre chemin de l'API (`../admin`) | Motif `^[A-Za-z0-9_-]{1,64}$` : ni `/` ni `.` |

**L'histoire du module 4.** Chez AangaraaPay, le sandbox est sur le **même hôte** que la production : seule la fin du chemin change. Une serrure sur l'hôte seul n'aurait rien empêché. Au premier essai, l'adresse de production a été mise par erreur dans la configuration : la serrure sur le chemin l'a refusée avant tout appel. Les serrures ne sont pas de la paranoïa ; elles servent dès le premier jour.

## 6.4 Filtrer la réponse

Une API renvoie souvent bien plus que ce dont Claude a besoin : e-mail du client, numéro de téléphone, données internes. **Ne renvoie que les champs prévus**, dans un type de sortie explicite :

```python
CHAMPS_GARDES = {"id": "identifiant", "name": "nom", "status": "statut"}
return Element(**{sortie: str(donnees[champ]) for champ, sortie in CHAMPS_GARDES.items()})
```

Et en cas d'erreur HTTP, renvoie **le code**, jamais le corps : un corps d'erreur peut contenir la requête, des données ou des détails internes.

| Code | Message pour Claude |
|---|---|
| 401, 403 | « L'API refuse la clé. Demande à l'utilisateur de vérifier la clé installée. » |
| 404 | « Aucun élément avec l'identifiant X. Vérifie l'identifiant. » |
| 429 | « L'API limite le nombre d'appels. Attends une minute avant de réessayer. » |
| 3xx | « Redirection refusée par sécurité. » |
| autre | « L'API a répondu avec le code HTTP 503. » |

## 6.5 Journaliser sans fuir

```python
logging.getLogger("httpx").setLevel(logging.WARNING)   # sinon : chaque adresse complète, paramètres compris
journal.info("HTTP %s, champs reçus : %s", code, ", ".join(sorted(donnees)))   # les NOMS, jamais les valeurs
```

Le test `test_la_cle_n_apparait_ni_dans_le_resultat_ni_dans_les_journaux` du modèle le vérifie avec `caplog`.

## 6.6 Sandbox : ce que le résultat ne prouve pas

Un sandbox est fait pour tester **la connexion**, pas le comportement réel. Celui d'AangaraaPay répond `SUCCESSFUL` pour toute clé valide. Si l'outil ne le dit pas, Claude conclura « le paiement fonctionne ». La description de l'outil doit donc le dire :

> Attention : le sandbox répond toujours SUCCESSFUL pour une clé valide. Ce résultat prouve que la connexion marche, pas qu'un paiement a réellement réussi.

C'est la règle générale du cours : **écris ce que le résultat ne prouve pas.**

## 6.7 Les actions qui écrivent

Rembourser, annuler, envoyer un message : ce sont des actions **irréversibles**, souvent **sur de l'argent ou des personnes**.

1. D'abord, la grille du chapitre 4 : est-ce que Claude doit vraiment pouvoir le faire ? Souvent, la bonne réponse est **aucun outil** : Claude prépare, tu exécutes.
2. Si oui : **un outil séparé** de la lecture, **sandbox uniquement** tant que possible, règle `ask`, et `_meta["anthropic/requiresUserInteraction"]: True` pour que l'accord humain soit exigé même si quelqu'un met l'outil en `allow`.
3. Idéalement, **un serveur séparé** pour l'écriture : tu peux le brancher seulement quand tu en as besoin.

## 6.8 Tester sans la vraie API

Les tests automatiques ne touchent **jamais** la vraie API. Le modèle remplace le transport HTTP par une fausse API :

```python
def fausse_api(code=200, json=None):
    def repondre(requete):
        appels.append(requete)
        return httpx.Response(code, json=json or {})
    server.TRANSPORT = httpx.MockTransport(repondre)
```

Ce qui permet de tester ce qu'une vraie API ne te laissera jamais provoquer facilement : redirection vers un autre hôte, délai dépassé, réponse non JSON, format qui change, et surtout **que la serrure empêche l'appel** (`assert appels == []`).

## À retenir

- La clé est lue **par le serveur**, dans un fichier `600` ou une variable transmise par **nom**. Jamais dans la conversation, les fichiers versionnés, les résultats ou les journaux.
- **Deux serrures indépendantes** au moins, dans le code. Redirections refusées.
- **Seuls les champs prévus** reviennent à Claude ; une erreur donne le code, jamais le corps.
- La description dit **ce que le résultat ne prouve pas** (sandbox).
- Une action qui écrit : d'abord se demander s'il faut un outil. Sinon : séparé, `ask`, accord humain forcé.

**Suite :** [7. Concevoir des outils](07-concevoir-des-outils.md)
