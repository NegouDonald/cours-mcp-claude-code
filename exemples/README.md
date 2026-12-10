# Exemples : des cas réels, prêts à réutiliser

Tous viennent du travail sur Olia-Learn, puis ont été rendus utilisables sur d'autres projets.

| Exemple | Ce qu'il montre | Chapitres |
|---|---|---|
| [`playwright/`](playwright/) | Brancher un serveur existant, épingler sa version, **classer ses 25 outils** en `allow` / `ask` / `deny` | 2, 3, 4 |
| [`routes-spring/`](routes-spring/) | Un serveur maison qui **lit le code** : routes d'un backend Spring et leurs annotations de sécurité. Avec la fiche de sa v2 | 5, 7, 8 |
| [`paiement-sandbox/`](paiement-sandbox/) | Un serveur maison qui **appelle une API de paiement** avec une clé de test, et deux serrures contre la production | 6, 8 |
| [`verif-responsive/`](verif-responsive/) | Un **skill qui pilote** un serveur MCP : vérifier l'affichage d'un site sur trois formats | 9 |

Les serveurs Python s'installent tous de la même façon :

```bash
cp -r exemples/<exemple> ~/projets/mon-app/mcp-servers/<nom>
cd ~/projets/mon-app/mcp-servers/<nom>
python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
.venv/bin/python -m pytest
```

Ou, pour tous les serveurs d'un projet d'un coup : `outils/preparer-serveurs.sh ~/projets/mon-app`.
