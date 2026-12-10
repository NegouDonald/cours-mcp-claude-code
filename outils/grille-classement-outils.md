# Grille : classer les outils d'un serveur MCP en `allow`, `ask` ou `deny`

À faire **pour chaque outil**, à chaque nouveau serveur et à chaque montée de version (les outils changent de nom).

## 1. Lister les outils réels

Ne te fie pas au README du serveur : demande-lui.

```bash
# Ton serveur
.venv/bin/python essai.py
# Un serveur tiers (adapte la commande)
python3 - <<'EOF'
import asyncio
from mcp import Client, StdioServerParameters
async def main():
    async with Client(StdioServerParameters(command="npx", args=["-y", "@playwright/mcp@0.0.86"])) as c:
        for t in (await c.list_tools()).tools:
            a = t.annotations
            print(t.name, "lecture" if a and a.read_only_hint else "-", (t.description or "").splitlines()[0][:80])
asyncio.run(main())
EOF
```

Ou, dans Claude Code : `/mcp`, puis le serveur.

## 2. Trois questions par outil

| Question | Si la réponse est… | Alors |
|---|---|---|
| **A. Qu'est-ce qu'il change ?** Rien / mon environnement local seulement / le monde extérieur (site, base, API, fichiers partagés) | Rien ou local seulement | Candidat `allow` |
| | Le monde extérieur | `ask` au minimum |
| **B. Qu'est-ce qu'il fait entrer dans la conversation ?** Des données publiques / des données de l'appli / des secrets (jetons, cookies, données personnelles) | Des secrets | `ask` même s'il est en lecture seule |
| **C. Est-ce qu'il peut faire ce que font les autres outils ?** (exécuter du code, appeler n'importe quelle adresse, envoyer des fichiers) | Oui | `deny` : sinon il contourne toutes tes autres règles |

Puis :

- **Pire effet irréversible** (payer, supprimer, envoyer à un tiers) et aucune raison de l'utiliser dans ce projet → `deny`.
- **Doute** → `ask`. Tu pourras passer en `allow` dans **ton** `settings.local.json` après quelques jours d'usage.

## 3. Écrire les règles

```json
{
  "permissions": {
    "allow": ["mcp__serveur__lire_x", "mcp__serveur__chercher_y"],
    "ask":   ["mcp__serveur__modifier_z"],
    "deny":  ["mcp__serveur__executer_code"]
  }
}
```

Rappels de syntaxe (détails au [chapitre 3](../cours/03-permissions.md)) :

- `mcp__serveur` ou `mcp__serveur__*` : tous les outils du serveur.
- Joker en `allow` : seulement **après** `mcp__serveur__` (`mcp__github__get_*`). `mcp__*` en `allow` est ignoré.
- Pas de parenthèses : `mcp__serveur__outil(...)` est ignoré. Un paramètre dangereux se bloque **dans le code** du serveur.
- Un point ou une espace dans le nom du serveur devient `_`.
- Ordre d'évaluation : `deny`, puis `ask`, puis `allow`. La première règle qui correspond décide.

## 4. Vérifier

```bash
python3 outils/verifier-mcp.py <projet>
```

Puis un essai réel : un outil `allow` ne demande rien, un outil `ask` demande, un outil `deny` est refusé, **et Claude ne cherche pas un autre chemin** (sinon, ajoute la règle « outil refusé » de [`CLAUDE-mcp.md`](../modeles/config/CLAUDE-mcp.md)).

## Exemple complet

Les 25 outils de Playwright 0.0.86, classés et justifiés : [`exemples/playwright/`](../exemples/playwright/README.md).
