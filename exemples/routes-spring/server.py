"""Serveur MCP « routes-spring » : les routes HTTP d'un backend Spring Boot.

Un seul outil, en lecture seule : la liste des routes (méthode, chemin, fichier:ligne)
avec l'annotation de sécurité qui protège chacune (@PreAuthorize, @Secured,
@RolesAllowed). Né sur Olia-Learn, utilisable sur tout projet Spring.

Pas de clé, pas de réseau : le serveur lit seulement les fichiers Java du projet.
Le paquet de base est trouvé tout seul (la classe @SpringBootApplication), ou donné
par la variable SPRING_SOURCES, relative à la racine du projet.
"""

import logging
import os
import re
import sys
from pathlib import Path
from typing import Annotated

from pydantic import Field
from typing_extensions import TypedDict

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations

NOM = "routes-spring"
RACINE = Path(os.environ.get("CLAUDE_PROJECT_DIR") or Path.cwd()).resolve()
MAX_ROUTES = 200
DOSSIERS_IGNORES = {".git", "node_modules", ".venv", "target", "build", "dist", ".idea", ".gradle"}

MAPPINGS = {"GetMapping": "GET", "PostMapping": "POST", "PutMapping": "PUT",
            "PatchMapping": "PATCH", "DeleteMapping": "DELETE", "RequestMapping": None}
SECURITE = ("PreAuthorize", "Secured", "RolesAllowed")
ATTENTION = ("Seules les annotations sont lues. Les règles globales de la configuration "
             "de sécurité (SecurityConfig, requestMatchers) et les vérifications faites dans "
             "les services ne sont pas prises en compte : « aucune » ne prouve pas qu'une "
             "route est ouverte à tous, et une annotation ne prouve pas qu'elle est bien protégée.")

logging.basicConfig(stream=sys.stderr, level=logging.INFO,
                    format="%(asctime)s %(levelname)s %(name)s : %(message)s")
journal = logging.getLogger(NOM)

mcp = MCPServer(
    NOM,
    instructions="Routes HTTP du backend Spring Boot du projet et leurs annotations de sécurité, en lecture seule.",
)


class Route(TypedDict):
    methode: str
    chemin: str
    protection: str
    fichier: str


class Resultat(TypedDict):
    total: int
    affichees: int
    tronque: bool
    routes: list[Route]
    attention: str
    conseil: str


def _paquet_de_base() -> Path:
    """Le dossier du paquet de base : SPRING_SOURCES, sinon celui de la classe @SpringBootApplication."""
    sources = os.environ.get("SPRING_SOURCES")
    if sources:
        paquet = (RACINE / sources).resolve()
        if not paquet.is_relative_to(RACINE) or not paquet.is_dir():
            raise ToolError(f"SPRING_SOURCES ne désigne pas un dossier du projet : {sources}.")
        return paquet
    candidats = []
    for parent, dossiers, fichiers in os.walk(RACINE):
        dossiers[:] = sorted(d for d in dossiers if d not in DOSSIERS_IGNORES)
        if "src/main/java" not in Path(parent).as_posix():
            continue
        for nom in fichiers:
            if nom.endswith(".java"):
                chemin = Path(parent) / nom
                if "@SpringBootApplication" in chemin.read_text(encoding="utf-8", errors="replace"):
                    candidats.append(chemin.parent)
    if len(candidats) == 1:
        return candidats[0]
    if not candidats:
        raise ToolError(
            "Aucune classe @SpringBootApplication trouvée dans le projet. Demande à l'utilisateur "
            "de définir SPRING_SOURCES (dossier du paquet de base, relatif au projet) dans .mcp.json."
        )
    raise ToolError(
        "Plusieurs applications Spring dans le projet : "
        + ", ".join(str(c.relative_to(RACINE)) for c in candidats)
        + ". Demande à l'utilisateur de choisir avec SPRING_SOURCES dans .mcp.json."
    )


def _annotations(texte: str) -> list[tuple[str, str]]:
    """Découpe « @A(...) @B @C(...) » en [(nom, arguments)], en respectant chaînes et parenthèses."""
    resultat, i = [], 0
    while (i := texte.find("@", i)) != -1:
        m = re.match(r"@([\w.]+)\s*", texte[i:])
        if not m:
            i += 1
            continue
        nom, i = m.group(1).split(".")[-1], i + m.end()
        args = ""
        if i < len(texte) and texte[i] == "(":
            profondeur, debut, guillemet = 0, i, None
            while i < len(texte):
                c = texte[i]
                if guillemet:
                    if c == "\\":
                        i += 1
                    elif c == guillemet:
                        guillemet = None
                elif c in "\"'":
                    guillemet = c
                elif c == "(":
                    profondeur += 1
                elif c == ")":
                    profondeur -= 1
                    if profondeur == 0:
                        break
                i += 1
            args = texte[debut + 1:i]
            i += 1
        resultat.append((nom, args))
    return resultat


# Une chaîne "..." ou un tableau {"...", "..."} (les accolades des chemins comme {id} sont dans les chaînes).
VALEUR = r'(\{(?:[^}"]|"[^"]*")*\}|"[^"]*")'


def _chemins(args: str) -> list[str]:
    m = re.search(r"\b(?:value|path)\s*=\s*" + VALEUR, args) or re.match(r"\s*" + VALEUR, args)
    return (re.findall(r'"([^"]*)"', m.group(1)) if m else []) or [""]


def _protection(annotations: list[tuple[str, str]]) -> str | None:
    for nom, args in annotations:
        if nom in SECURITE:
            return f"@{nom}({' '.join(args.split())})"
    return None


def _routes_du_fichier(fichier: Path, paquet: Path) -> list[Route]:
    routes: list[Route] = []
    prefixes, protection_classe = [""], None
    tampon: list[tuple[int, str]] = []  # (numéro de ligne, texte) des annotations en attente
    for numero, ligne in enumerate(fichier.read_text(encoding="utf-8").splitlines(), 1):
        brute = ligne.strip()
        if not brute or brute.startswith(("//", "/*", "*")):
            continue
        texte_tampon = " ".join(t for _, t in tampon)
        if brute.startswith("@") or (tampon and texte_tampon.count("(") > texte_tampon.count(")")):
            tampon.append((numero, brute))
            continue
        annotations = _annotations(texte_tampon)
        lignes_tampon, tampon = tampon, []
        # Une vraie déclaration de classe, pas « Map.class » dans une méthode.
        if re.match(r"(?:(?:public|final|abstract)\s+)*class\s+\w+", brute):
            for nom, args in annotations:
                if nom == "RequestMapping":
                    prefixes = _chemins(args)
            protection_classe = _protection(annotations)
            continue
        for nom, args in annotations:
            if nom not in MAPPINGS:
                continue
            methodes = [MAPPINGS[nom]] if MAPPINGS[nom] else (
                re.findall(r"RequestMethod\.(\w+)", args) or ["TOUTES"])
            protection = _protection(annotations) or protection_classe or "aucune"
            # Ligne de l'annotation de mapping elle-même, pas du début du bloc
            # (un bloc Swagger @Operation peut faire vingt lignes au-dessus).
            ligne_mapping = next((n for n, t in lignes_tampon if re.match(rf"@(?:[\w.]+\.)?{nom}\b", t)),
                                 lignes_tampon[0][0])
            for prefixe in prefixes:
                for chemin in _chemins(args):
                    complet = "/" + "/".join(p.strip("/") for p in (prefixe, chemin) if p.strip("/"))
                    for methode in methodes:
                        routes.append(Route(
                            methode=methode, chemin=complet, protection=protection,
                            fichier=f"{fichier.relative_to(paquet).as_posix()}:{ligne_mapping}",
                        ))
    return routes


@mcp.tool(annotations=ToolAnnotations(read_only_hint=True, destructive_hint=False,
                                      idempotent_hint=True, open_world_hint=False))
def routes(
    module: Annotated[str | None, Field(
        description="Sous-dossier du paquet de base, par exemple quizs ou payments. Vide pour tous.",
        pattern=r"^[A-Za-z_][A-Za-z0-9_]*$",
    )] = None,
    sans_protection: Annotated[bool, Field(
        description="true pour ne garder que les routes sans annotation de sécurité.",
    )] = False,
) -> Resultat:
    """Liste les routes HTTP du backend Spring (méthode, chemin, annotation de sécurité, fichier:ligne).

    À utiliser pour cartographier l'API ou repérer les routes sans @PreAuthorize,
    @Secured ou @RolesAllowed. Lecture seule. Limite : seules les annotations sont
    lues, pas la configuration globale de sécurité (SecurityConfig) ni les
    vérifications faites dans les services.
    """
    paquet = _paquet_de_base()
    modules = sorted(d.name for d in paquet.iterdir() if d.is_dir())
    if module and module not in modules:
        raise ToolError(f"Module inconnu : {module}. Modules existants : {', '.join(modules)}.")

    toutes: list[Route] = []
    for fichier in sorted((paquet / module if module else paquet).rglob("*.java")):
        texte = fichier.read_text(encoding="utf-8")
        if "@RestController" in texte or "@Controller" in texte:
            toutes.extend(_routes_du_fichier(fichier, paquet))
    if sans_protection:
        toutes = [r for r in toutes if r["protection"] == "aucune"]
    tronque = len(toutes) > MAX_ROUTES
    journal.info("module=%s sans_protection=%s : %d routes", module, sans_protection, len(toutes))
    return Resultat(
        total=len(toutes),
        affichees=min(len(toutes), MAX_ROUTES),
        tronque=tronque,
        routes=toutes[:MAX_ROUTES],
        attention=ATTENTION,
        conseil=(f"Seules les {MAX_ROUTES} premières routes sont affichées : précise un module "
                 f"({', '.join(modules)})." if tronque else ""),
    )


if __name__ == "__main__":
    mcp.run()
