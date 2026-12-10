"""Serveur MCP « modele-api » : modèle pour appeler une API web avec une clé secrète.

Ce que montre ce modèle :
1. La clé ne passe jamais par Claude : elle est lue dans une variable
   d'environnement ou dans un fichier hors du dépôt (droits 600), jamais renvoyée,
   jamais écrite dans les journaux.
2. Deux serrures indépendantes : l'adresse doit viser un hôte autorisé en https,
   et (si PREFIXE_CLE est rempli) la clé doit être une clé de test.
3. L'entrée est validée avant l'appel ; la réponse est filtrée : seuls les champs
   prévus reviennent à Claude, jamais la réponse brute.
4. Les redirections sont refusées, l'appel a un délai maximal, chaque code HTTP
   donne un message qui dit quoi faire.

Remplace tout ce qui est marqué À_REMPLACER.
"""

import logging
import os
import stat
import sys
from pathlib import Path
from typing import Annotated, Any
from urllib.parse import urlsplit

import httpx
from pydantic import Field
from typing_extensions import TypedDict

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations

NOM = "modele-api"

# --- Configuration (À_REMPLACER) ---
URL_BASE = "https://api.exemple.com/v1"
HOTES_AUTORISES = {"api.exemple.com"}       # serrure n° 1 : seuls ces hôtes, en https
PREFIXE_CLE = ""                             # serrure n° 2 : par exemple "TEST-" ; vide = pas de contrôle
VARIABLE_CLE = "MODELE_API_CLE"              # variable d'environnement lue en premier
FICHIER_CLE = Path.home() / ".config" / NOM / "cle"
DELAI_SECONDES = 10
# Champs de la réponse renvoyés à Claude : nom dans l'API → nom dans la sortie.
CHAMPS_GARDES = {"id": "identifiant", "name": "nom", "status": "statut"}

# Remplacé par un faux transport dans les tests. Ne pas modifier ici.
TRANSPORT: httpx.AsyncBaseTransport | None = None

logging.basicConfig(
    stream=sys.stderr,
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s : %(message)s",
)
# httpx journalise chaque requête avec son adresse complète : on le fait taire.
logging.getLogger("httpx").setLevel(logging.WARNING)
journal = logging.getLogger(NOM)

mcp = MCPServer(
    NOM,
    instructions=(
        "Consultation en lecture seule des éléments de l'API Exemple (À_REMPLACER). "
        "Ne crée, ne modifie et ne supprime rien."
    ),
)


class Element(TypedDict):
    identifiant: str
    nom: str
    statut: str


def _lire_cle() -> str:
    """Lit la clé. Les messages d'erreur ne contiennent jamais la clé."""
    cle = os.environ.get(VARIABLE_CLE, "").strip()
    if not cle:
        try:
            droits = FICHIER_CLE.stat().st_mode
        except OSError:
            raise ToolError(
                "La clé d'API n'est pas installée sur cette machine. "
                "Demande à l'utilisateur de lancer configurer-cle.sh."
            ) from None
        if droits & (stat.S_IRWXG | stat.S_IRWXO):
            raise ToolError(
                "Le fichier de la clé est lisible par d'autres utilisateurs : appel refusé. "
                "Demande à l'utilisateur de lancer : chmod 600 sur ce fichier."
            )
        cle = FICHIER_CLE.read_text(encoding="utf-8").strip()
    if not cle:
        raise ToolError("La clé d'API est vide. Demande à l'utilisateur de la réinstaller.")
    if PREFIXE_CLE and not cle.startswith(PREFIXE_CLE):
        raise ToolError(
            f"La clé installée n'est pas une clé de test (préfixe attendu : {PREFIXE_CLE}) : "
            "appel refusé. Demande à l'utilisateur de la remplacer."
        )
    return cle


def _verifier_adresse() -> None:
    adresse = urlsplit(URL_BASE)
    if adresse.scheme != "https" or adresse.hostname not in HOTES_AUTORISES:
        raise ToolError("L'adresse configurée n'est pas un hôte autorisé en https : appel refusé.")


def _noms_des_champs(donnees: Any) -> str:
    """Noms des champs reçus (jamais les valeurs), pour le journal."""
    return ", ".join(sorted(donnees)) if isinstance(donnees, dict) else "aucun"


def _client() -> httpx.AsyncClient:
    return httpx.AsyncClient(timeout=DELAI_SECONDES, follow_redirects=False, transport=TRANSPORT)


@mcp.tool(
    annotations=ToolAnnotations(
        read_only_hint=True,
        destructive_hint=False,
        idempotent_hint=True,
        open_world_hint=True,   # appelle un service extérieur
    )
)
async def consulter_element(
    identifiant: Annotated[
        str,
        Field(
            description="Identifiant de l'élément dans l'API Exemple, par exemple el_123.",
            pattern=r"^[A-Za-z0-9_-]{1,64}$",
        ),
    ],
) -> Element:
    """Donne le nom et le statut d'un élément de l'API Exemple (lecture seule).

    À utiliser pour vérifier l'état d'un élément à partir de son identifiant.
    Ne renvoie que l'identifiant, le nom et le statut. Ne modifie rien.
    """
    _verifier_adresse()
    cle = _lire_cle()

    try:
        async with _client() as client:
            reponse = await client.get(
                f"{URL_BASE.rstrip('/')}/elements/{identifiant}",
                headers={"Authorization": f"Bearer {cle}", "Accept": "application/json"},
            )
    except httpx.TimeoutException:
        raise ToolError(f"L'API n'a pas répondu en {DELAI_SECONDES} s. Réessaie plus tard.") from None
    except httpx.HTTPError:
        raise ToolError("L'API est injoignable depuis cette machine.") from None

    code = reponse.status_code
    try:
        donnees = reponse.json()
    except ValueError:
        donnees = None
    journal.info("HTTP %s, champs reçus : %s", code, _noms_des_champs(donnees))

    if code in (401, 403):
        raise ToolError("L'API refuse la clé. Demande à l'utilisateur de vérifier la clé installée.")
    if code == 404:
        raise ToolError(f"Aucun élément avec l'identifiant {identifiant}. Vérifie l'identifiant.")
    if code == 429:
        raise ToolError("L'API limite le nombre d'appels. Attends une minute avant de réessayer.")
    if 300 <= code < 400:
        raise ToolError("L'API a répondu par une redirection, refusée par sécurité.")
    if code != 200:
        # Jamais le corps de la réponse : il peut contenir des données à ne pas montrer.
        raise ToolError(f"L'API a répondu avec le code HTTP {code}.")
    if not isinstance(donnees, dict):
        raise ToolError("L'API a renvoyé une réponse qui n'est pas un objet JSON.")

    manquants = [champ for champ in CHAMPS_GARDES if champ not in donnees]
    if manquants:
        raise ToolError(
            f"Champs absents de la réponse : {', '.join(manquants)}. "
            "Le format de l'API a peut-être changé : vérifier CHAMPS_GARDES dans server.py."
        )
    return Element(**{sortie: str(donnees[champ]) for champ, sortie in CHAMPS_GARDES.items()})


if __name__ == "__main__":
    mcp.run()
