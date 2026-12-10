# Exemple : `aangaraapay-test`, un paiement en sandbox sans exposer la clé

Le serveur écrit au module 4 pour Olia-Learn. C'est l'exemple réel du modèle [`serveur-python-api`](../../modeles/serveur-python-api/) : même structure, appliquée à une vraie API de paiement.

Un outil en lecture seule, `statut_paiement`, qui interroge le **sandbox** d'AangaraaPay.

## Ce que la documentation d'AangaraaPay impose

| Fait | Conséquence dans `server.py` |
|---|---|
| Le sandbox est **sur le même hôte que la production**, seul le chemin change (`/sandbox` au lieu de `/api/v1`) | Une serrure sur l'**hôte** ne suffit pas : la serrure n° 1 vérifie que le chemin finit par `/sandbox` |
| Les clés sandbox commencent par `TEST-` | Serrure n° 2 : une clé sans ce préfixe n'est jamais envoyée |
| La consultation est un `POST` avec `transaction_id` et `app_key` **dans le corps** | La clé est dans le corps JSON, jamais dans l'adresse ni dans les journaux |
| Le sandbox répond **toujours** `SUCCESSFUL` pour une clé valide | La description le dit : le résultat prouve que la connexion marche, pas qu'un paiement a réussi |

## L'histoire à retenir

Au premier essai, l'adresse de **production** a été mise dans la configuration par erreur. La serrure d'adresse l'a refusée avant tout appel. C'est pour ça qu'il y a **deux** serrures indépendantes : une erreur humaine sur l'une est rattrapée par l'autre.

## Ce que ce serveur ne teste pas

Le backend d'Olia-Learn utilise encore l'ancienne interface (`payToken`, `/api/v1`). Ce serveur teste **la connexion au sandbox avec ta clé de test**, pas le code de paiement d'Olia-Learn. Pour tester le backend lui-même, il faudrait d'abord le mettre à jour vers l'interface sandbox : c'est un chantier séparé, avec ses propres tests.

## Installer

```bash
cp -r exemples/paiement-sandbox ~/projets/olia/mcp-servers/aangaraapay-test
cd ~/projets/olia/mcp-servers/aangaraapay-test
python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
.venv/bin/python -m pytest              # 7 tests contre une fausse API
./configurer-cle.sh                     # la clé TEST-…, dans TON terminal
.venv/bin/python essai.py statut_paiement '{"transaction_id": "TXN-TEST-001"}'
```

Permission : `allow` sur `mcp__aangaraapay-test__statut_paiement` (lecture seule, clé de test, sandbox).
