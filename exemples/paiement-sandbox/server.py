"""Serveur MCP « aangaraapay-test » pour Olia-Learn (exemple réel du module 4).

Un seul outil, en lecture seule, sur le SANDBOX d'AangaraaPay.
D'après la documentation (https://api-production.aangaraa-pay.com/docs) :
POST /sandbox/aangaraa_check_status avec {"transaction_id": ..., "app_key": ...}.
Le sandbox est sur le même hôte que la production ; seul le chemin change
(/sandbox au lieu de /api/v1), et ses clés commencent par TEST-.

Les quatre choix de sécurité de ce fichier :
1. Deux serrures indépendantes contre la production : l'adresse est écrite
   ici et doit viser /sandbox, et la clé doit commencer par TEST-.
2. La clé de test est lue dans un fichier hors du dépôt : elle n'entre jamais
   dans la conversation et n'est jamais écrite dans les journaux.
3. Le transaction_id est validé avant l'appel, et la réponse est filtrée :
   seul le statut revient à Claude, jamais la réponse brute.
4. Rien n'est écrit sur la sortie standard : en stdio, elle porte le protocole.
   Les journaux vont sur la sortie d'erreur.
"""

import logging
import sys
from pathlib import Path
from typing import Annotated, Any
from urllib.parse import urlsplit

import httpx
from pydantic import Field
from typing_extensions import TypedDict  # pas typing : voir modeles/serveur-python

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations

URL_SANDBOX = "https://api-production.aangaraa-pay.com/sandbox"
CHEMIN_STATUT = "/aangaraa_check_status"
PREFIXE_CLE_SANDBOX = "TEST-"  # préfixe des clés sandbox, selon la documentation
# Même ordre de lecture que le backend : le premier champ présent l'emporte.
CHAMPS_STATUT = ("data.status", "data.payment_status", "data.transaction_status", "status")
# Comme le backend, on ne garde que ces valeurs : le "status" de premier niveau
# peut décrire le résultat de l'appel lui-même, pas le paiement.
STATUTS_CONNUS = ("SUCCESSFUL", "FAILED", "PENDING")

FICHIER_CLE = Path.home() / ".config" / "aangaraapay-test" / "cle"
DELAI_SECONDES = 10

# Remplacé par une fausse API dans les tests. Ne pas modifier ici.
TRANSPORT: httpx.AsyncBaseTransport | None = None

logging.basicConfig(
    stream=sys.stderr,
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s : %(message)s",
)
# httpx journalise chaque requête avec son adresse complète : on le fait taire.
logging.getLogger("httpx").setLevel(logging.WARNING)
journal = logging.getLogger("aangaraapay-test")

mcp = MCPServer(
    "aangaraapay-test",
    instructions=(
        "Consultation en lecture seule des paiements du SANDBOX d'AangaraaPay "
        "pour Olia-Learn. Aucun accès à la production, aucune modification."
    ),
)


class Statut(TypedDict):
    transaction_id: str
    statut: str


def _lire_cle() -> str:
    """Lit la clé de test. Les messages d'erreur ne disent pas où elle se trouve."""
    try:
        cle = FICHIER_CLE.read_text(encoding="utf-8").strip()
    except OSError:
        raise ToolError(
            "La clé de test AangaraaPay n'est pas installée sur cette machine. "
            "Demande à l'utilisateur de l'installer."
        ) from None
    if not cle:
        raise ToolError("La clé de test AangaraaPay est vide. Demande à l'utilisateur de la corriger.")
    if not cle.startswith(PREFIXE_CLE_SANDBOX):
        # Serrure n° 2 : une clé de production n'est jamais envoyée.
        raise ToolError(
            f"La clé installée n'est pas une clé sandbox (elle doit commencer par "
            f"{PREFIXE_CLE_SANDBOX}) : appel refusé. Demande à l'utilisateur de la remplacer."
        )
    return cle


def _verifier_adresse() -> None:
    # Serrure n° 1 : l'adresse doit viser le sandbox, jamais /api/v1.
    adresse = urlsplit(URL_SANDBOX)
    if adresse.scheme != "https" or not adresse.path.rstrip("/").endswith("/sandbox"):
        raise ToolError("L'adresse configurée ne vise pas le sandbox : appel refusé.")


def _noms_des_champs(donnees: Any, prefixe: str = "", profondeur: int = 2) -> list[str]:
    """Noms des champs de la réponse (jamais les valeurs), pour le journal."""
    if not isinstance(donnees, dict) or profondeur == 0:
        return []
    noms = []
    for cle, valeur in donnees.items():
        nom = f"{prefixe}{cle}"
        noms.append(nom)
        noms.extend(_noms_des_champs(valeur, f"{nom}.", profondeur - 1))
    return noms


def _extraire(donnees: Any, chemin: str) -> Any:
    """Suit un chemin pointé comme "data.status" dans la réponse JSON."""
    for morceau in chemin.split("."):
        if not isinstance(donnees, dict) or morceau not in donnees:
            return None
        donnees = donnees[morceau]
    return donnees


def _lire_statut(donnees: Any) -> str | None:
    for chemin in CHAMPS_STATUT:
        valeur = _extraire(donnees, chemin)
        if valeur is not None and str(valeur).upper() in STATUTS_CONNUS:
            return str(valeur).upper()
    return None


@mcp.tool(
    annotations=ToolAnnotations(
        read_only_hint=True,
        destructive_hint=False,
        idempotent_hint=True,
        open_world_hint=True,
    )
)
async def statut_paiement(
    transaction_id: Annotated[
        str,
        Field(
            description=(
                "transaction_id envoyé à AangaraaPay au lancement du paiement de test, "
                "par exemple TXN-TEST-001. Le sandbox n'utilise pas le payToken."
            ),
            pattern=r"^[A-Za-z0-9._-]{4,128}$",
        ),
    ],
) -> Statut:
    """Donne le statut d'un paiement du SANDBOX d'AangaraaPay (lecture seule).

    À utiliser pour vérifier que la connexion au sandbox AangaraaPay fonctionne
    avec la clé de test. Lit le statut comme le backend : SUCCESSFUL, FAILED ou PENDING.
    Attention : le sandbox répond toujours SUCCESSFUL pour une clé valide. Ce résultat
    prouve que la connexion marche, pas qu'un paiement a réellement réussi.
    Ne touche jamais la production et ne modifie rien.
    """
    _verifier_adresse()
    cle = _lire_cle()

    try:
        async with httpx.AsyncClient(timeout=DELAI_SECONDES, follow_redirects=False,
                                     transport=TRANSPORT) as client:
            reponse = await client.post(
                URL_SANDBOX.rstrip("/") + CHEMIN_STATUT,
                json={"transaction_id": transaction_id, "app_key": cle},
                headers={"Accept": "application/json"},
            )
    except httpx.TimeoutException:
        raise ToolError(f"AangaraaPay (sandbox) n'a pas répondu en {DELAI_SECONDES} s.") from None
    except httpx.HTTPError:
        raise ToolError("AangaraaPay (sandbox) est injoignable.") from None

    code = reponse.status_code
    try:
        donnees = reponse.json()
    except ValueError:
        donnees = None
    # Pour toi, dans le terminal : le code et les NOMS des champs, jamais les valeurs.
    journal.info("HTTP %s, champs reçus : %s", code, ", ".join(_noms_des_champs(donnees)) or "aucun")

    if code in (401, 403):
        raise ToolError("AangaraaPay (sandbox) refuse la clé de test.")
    if code == 404:
        raise ToolError("AangaraaPay (sandbox) ne connaît pas ce chemin : vérifier URL_SANDBOX dans server.py.")
    if code == 422:
        raise ToolError("AangaraaPay (sandbox) a refusé la demande : champ manquant ou mal formé (code 422).")
    if 300 <= code < 400:
        raise ToolError("AangaraaPay (sandbox) a répondu par une redirection, refusée par sécurité.")
    if code != 200:
        # Jamais le corps de la réponse : il peut contenir des données à ne pas montrer.
        raise ToolError(f"AangaraaPay (sandbox) a répondu avec le code HTTP {code}.")
    if donnees is None:
        raise ToolError("AangaraaPay (sandbox) a renvoyé une réponse qui n'est pas du JSON.")

    statut = _lire_statut(donnees)
    if statut is None:
        raise ToolError(
            "Aucun statut reconnu (SUCCESSFUL, FAILED ou PENDING) dans la réponse : "
            "le format de la réponse du sandbox est différent de celui attendu."
        )
    journal.info("statut lu pour %s : %s", transaction_id, statut)
    return Statut(transaction_id=transaction_id, statut=statut)


if __name__ == "__main__":
    mcp.run()  # sans argument : transport stdio
