"""Serveur MCP « modele-python » : modèle de départ pour un serveur local en Python.

Ce que montre ce modèle (garde-le comme référence, remplace le reste) :
- un OUTIL en lecture seule, avec entrées étroites, sortie structurée et bornée,
  et des erreurs qui disent à Claude quoi corriger ;
- une RESSOURCE, que tu cites dans Claude Code avec @modele-python:marqueurs://resume ;
- un PROMPT, que tu lances avec /mcp__modele-python__trier_marqueurs ;
- les règles du transport stdio : la sortie standard porte le protocole,
  les journaux vont sur la sortie d'erreur.

L'outil d'exemple cherche les marqueurs TODO / FIXME / HACK / XXX dans le projet.
Remplace-le par le tien après avoir rempli FICHE.md.
"""

import logging
import os
import sys
from collections import Counter
from pathlib import Path
from typing import Annotated, Literal

from pydantic import Field
# typing_extensions et non typing : avec typing.TypedDict, Python < 3.12
# ne produit pas de schéma de sortie, et Claude reçoit du texte au lieu de données.
from typing_extensions import TypedDict

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations

NOM = "modele-python"

# --- Journaux : TOUJOURS sur stderr. En stdio, la sortie standard porte le protocole.
# Le SDK Python 2.x la détourne vers stderr pendant le service, mais pas pendant le
# chargement du module, et les autres SDK ne le font pas : n'utilise jamais print(). ---
logging.basicConfig(
    stream=sys.stderr,
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s : %(message)s",
)
journal = logging.getLogger(NOM)

# --- Racine du projet ---
# Claude Code place CLAUDE_PROJECT_DIR dans l'environnement du serveur.
# Hors de Claude Code (tests, inspecteur), on prend le dossier courant.
RACINE = Path(os.environ.get("CLAUDE_PROJECT_DIR") or Path.cwd()).resolve()

MARQUEURS = ("TODO", "FIXME", "HACK", "XXX")
DOSSIERS_IGNORES = {".git", "node_modules", ".venv", "venv", "__pycache__", "dist",
                    "build", "target", ".idea", ".vscode", ".next", ".playwright-mcp"}
TAILLE_MAX_FICHIER = 1_000_000  # octets : au-delà, le fichier est ignoré
LONGUEUR_MAX_TEXTE = 160        # caractères gardés par ligne trouvée

mcp = MCPServer(
    NOM,
    # Lues par Claude au début de chaque session : dis en une ou deux phrases
    # à quoi sert le serveur et ce qu'il ne fait pas. Les mots de recherche d'abord.
    instructions=(
        "Marqueurs TODO, FIXME, HACK et XXX du projet courant, en lecture seule. "
        "Ne modifie aucun fichier."
    ),
)


# --- Types de sortie : ils deviennent le schéma de sortie de l'outil ---
class Marqueur(TypedDict):
    fichier: str
    ligne: int
    texte: str


class Resultat(TypedDict):
    total: int
    affiches: int
    tronque: bool
    marqueurs: list[Marqueur]
    conseil: str


# --- Fonctions internes (le « métier »), testables sans MCP ---
def _dossier_cible(dossier: str) -> Path:
    """Résout un chemin relatif au projet et refuse toute sortie du projet."""
    cible = (RACINE / dossier).resolve()
    if not cible.is_relative_to(RACINE):
        raise ToolError(
            "Le dossier doit être à l'intérieur du projet. "
            "Donne un chemin relatif sans « .. », par exemple src ou backend/src."
        )
    if not cible.is_dir():
        raise ToolError(
            f"Dossier introuvable dans le projet : {dossier}. "
            "Donne un chemin relatif à la racine du projet, ou laisse vide pour tout le projet."
        )
    return cible


def _fichiers(dossier: Path):
    """Parcourt les fichiers du dossier sans suivre les liens qui sortent du projet."""
    for parent, sous_dossiers, noms in os.walk(dossier, followlinks=False):
        sous_dossiers[:] = sorted(d for d in sous_dossiers if d not in DOSSIERS_IGNORES)
        for nom in sorted(noms):
            chemin = Path(parent) / nom
            try:
                if chemin.stat().st_size > TAILLE_MAX_FICHIER:
                    continue
                if not chemin.resolve().is_relative_to(RACINE):
                    continue
            except OSError:
                continue
            yield chemin


def _chercher(marqueur: str, dossier: Path) -> list[Marqueur]:
    trouves: list[Marqueur] = []
    for fichier in _fichiers(dossier):
        try:
            lignes = fichier.read_text(encoding="utf-8").splitlines()
        except (UnicodeDecodeError, OSError):
            continue  # fichier binaire ou illisible
        for numero, ligne in enumerate(lignes, 1):
            if marqueur in ligne:
                trouves.append(Marqueur(
                    fichier=fichier.relative_to(RACINE).as_posix(),
                    ligne=numero,
                    texte=ligne.strip()[:LONGUEUR_MAX_TEXTE],
                ))
    return trouves


# --- L'outil ---
@mcp.tool(
    annotations=ToolAnnotations(
        read_only_hint=True,     # ne modifie rien
        destructive_hint=False,
        idempotent_hint=True,    # deux appels identiques donnent le même résultat
        open_world_hint=False,   # ne sort pas de la machine (pas de réseau)
    ),
    # Facultatif : relève le seuil de taille au-delà duquel Claude Code range le
    # résultat dans un fichier. Inutile ici, puisque la sortie est déjà bornée.
    # meta={"anthropic/maxResultSizeChars": 100_000},
)
def chercher_marqueurs(
    marqueur: Annotated[
        Literal["TODO", "FIXME", "HACK", "XXX"],
        Field(description="Le marqueur à chercher."),
    ] = "TODO",
    dossier: Annotated[
        str,
        Field(
            description="Dossier relatif à la racine du projet, par exemple src. Vide pour tout le projet.",
            pattern=r"^[A-Za-z0-9_./-]*$",
            max_length=200,
        ),
    ] = "",
    limite: Annotated[
        int,
        Field(description="Nombre maximal de lignes renvoyées.", ge=1, le=200),
    ] = 50,
) -> Resultat:
    """Cherche les marqueurs TODO, FIXME, HACK ou XXX dans les fichiers du projet (lecture seule).

    Renvoie le fichier, le numéro de ligne et le texte de chaque marqueur, dans
    l'ordre des fichiers. Ignore .git, node_modules, .venv, dist, build, target et
    les fichiers de plus de 1 Mo. Si le résultat est tronqué, relance avec un
    dossier plus précis plutôt qu'avec une limite plus grande.
    """
    cible = _dossier_cible(dossier)
    trouves = _chercher(marqueur, cible)
    affiches = trouves[:limite]
    tronque = len(trouves) > limite
    journal.info("%s dans %s : %d trouvés", marqueur, dossier or ".", len(trouves))
    return Resultat(
        total=len(trouves),
        affiches=len(affiches),
        tronque=tronque,
        marqueurs=affiches,
        conseil=(
            f"{len(trouves) - limite} résultats non affichés : précise le dossier."
            if tronque else ""
        ),
    )


# --- Une ressource (facultatif : supprime-la si ton serveur n'en a pas besoin) ---
@mcp.resource(
    "marqueurs://resume",
    name="resume-marqueurs",
    description="Nombre de marqueurs TODO, FIXME, HACK et XXX dans tout le projet.",
    mime_type="text/markdown",
)
def resume_marqueurs() -> str:
    compte = Counter({m: len(_chercher(m, RACINE)) for m in MARQUEURS})
    lignes = ["# Marqueurs du projet", ""]
    lignes += [f"- {m} : {compte[m]}" for m in MARQUEURS]
    return "\n".join(lignes)


# --- Un prompt (facultatif) : devient la commande /mcp__modele-python__trier_marqueurs ---
@mcp.prompt()
def trier_marqueurs(marqueur: str = "TODO") -> str:
    """Trie les marqueurs du projet par urgence."""
    return (
        f"Utilise l'outil chercher_marqueurs avec le marqueur {marqueur}. "
        "Classe les résultats en trois groupes : à corriger avant la mise en production, "
        "à planifier, à supprimer. Ne modifie aucun fichier. "
        "Pour chaque ligne, donne fichier:ligne et une phrase de justification."
    )


if __name__ == "__main__":
    journal.info("démarrage, racine du projet : %s", RACINE)
    mcp.run()  # sans argument : transport stdio
