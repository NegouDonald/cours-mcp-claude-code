#!/usr/bin/env python3
"""Vérifie la configuration MCP d'un projet Claude Code : .mcp.json et règles de permission.

    python3 outils/verifier-mcp.py [dossier-du-projet]      # par défaut : le dossier courant
    python3 outils/verifier-mcp.py chemin/vers/.mcp.json     # un fichier seul

Ce qui est vérifié :
  .mcp.json
    - JSON valide, clé mcpServers ;
    - entrée avec url mais sans type (lue comme stdio), transport sse (obsolète) ;
    - ${CLAUDE_PROJECT_DIR} sans valeur par défaut, variables absentes de ton environnement ;
    - secrets écrits en clair dans env ou headers ;
    - paquets npx / bunx / uvx sans version épinglée ;
    - chemins propres à ta machine ou relatifs, fichiers de lancement introuvables ;
    - noms de serveurs avec un point ou une espace.
  .claude/settings.json et .claude/settings.local.json
    - règles mcp__ avec parenthèses (ignorées) ;
    - jokers en allow non ancrés sur mcp__<serveur>__ (ignorés) ;
    - serveurs inconnus, même règle en allow et en deny ;
    - enableAllProjectMcpServers.

Ce qui n'est PAS vérifié : les noms des outils (lance /mcp ou essai.py pour les voir),
et les serveurs en portée local ou user (utilise claude mcp list).
Sortie : code 1 s'il y a au moins une erreur.
"""

import json
import os
import re
import sys
from pathlib import Path

ROUGE, JAUNE, VERT, GRIS, FIN = "\033[31m", "\033[33m", "\033[32m", "\033[90m", "\033[0m"
if not sys.stdout.isatty() or os.environ.get("NO_COLOR"):
    ROUGE = JAUNE = VERT = GRIS = FIN = ""

MOTS_SECRETS = re.compile(r"(KEY|TOKEN|SECRET|PASSWORD|PASSWD|PWD|CREDENTIAL|AUTH|COOKIE|SESSION)", re.I)
FORMES_SECRETS = re.compile(r"^(sk|pk|rk|ghp|gho|ghs|github_pat|xox[abposr]|glpat|AKIA)[-_A-Za-z0-9]{8,}")
VARIABLE = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)(:-[^}]*)?\}")
EXTENSIONS_SCRIPT = (".py", ".js", ".mjs", ".cjs", ".ts", ".sh")
LANCEURS = {"npx": "npm", "bunx": "npm", "uvx": "pypi"}


class Rapport:
    def __init__(self):
        self.erreurs = 0
        self.attentions = 0

    def titre(self, texte):
        print(f"\n── {texte}")

    def erreur(self, sujet, texte):
        self.erreurs += 1
        print(f"  {ROUGE}✗ erreur{FIN} [{sujet}] {texte}")

    def attention(self, sujet, texte):
        self.attentions += 1
        print(f"  {JAUNE}⚠ attention{FIN} [{sujet}] {texte}")

    def ok(self, texte):
        print(f"  {VERT}✓{FIN} {texte}")

    def info(self, texte):
        print(f"  {GRIS}· {texte}{FIN}")


def lire_json(chemin: Path, r: Rapport):
    try:
        return json.loads(chemin.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        r.erreur(chemin.name, f"JSON invalide ligne {e.lineno}, colonne {e.colno} : {e.msg}.")
    except OSError as e:
        r.erreur(chemin.name, f"illisible : {e}.")
    return None


def nom_dans_les_regles(nom: str) -> str:
    """Claude Code remplace les points et les espaces par _ dans le nom des règles."""
    return re.sub(r"[.\s]", "_", nom)


def textes(entree: dict):
    """(champ, valeur) pour chaque texte où Claude Code remplace les variables."""
    if isinstance(entree.get("command"), str):
        yield "command", entree["command"]
    for i, a in enumerate(entree.get("args") or []):
        if isinstance(a, str):
            yield f"args[{i}]", a
    for champ in ("env", "headers"):
        for cle, valeur in (entree.get(champ) or {}).items():
            if isinstance(valeur, str):
                yield f"{champ}.{cle}", valeur
    if isinstance(entree.get("url"), str):
        yield "url", entree["url"]


def ressemble_a_un_chemin(texte: str) -> bool:
    if texte.startswith(("./", "../")):
        return True
    return not texte.startswith(("-", "@", "$", "/", "http")) and texte.endswith(EXTENSIONS_SCRIPT)


def verifier_version(nom, entree, r):
    commande = os.path.basename(entree.get("command", ""))
    if commande not in LANCEURS:
        return
    paquet = next((a for a in entree.get("args") or [] if isinstance(a, str) and not a.startswith("-")), None)
    if paquet is None:
        r.erreur(nom, f"{commande} sans nom de paquet.")
        return
    if LANCEURS[commande] == "npm":
        m = re.match(r"^(@[^/]+/)?[^@]+@(.+)$", paquet)
        version = m.group(2) if m else None
    else:
        m = re.match(r"^[^=@]+(?:==|@)(.+)$", paquet)
        version = m.group(1) if m else None
    if version is None or version in ("latest", "next"):
        r.attention(nom, f"« {paquet} » n'est pas épinglé : écris une version exacte (par exemple "
                         f"{paquet.split('@latest')[0]}@1.2.3). Sans elle, une mise à jour peut renommer "
                         "des outils et rendre tes règles de permission inopérantes, sans message.")


def verifier_mcp_json(chemin: Path, projet: Path, r: Rapport) -> list[str]:
    r.titre(str(chemin))
    donnees = lire_json(chemin, r)
    if donnees is None:
        return []
    serveurs = donnees.get("mcpServers") if isinstance(donnees, dict) else None
    if not isinstance(serveurs, dict):
        r.erreur(chemin.name, "il faut un objet « mcpServers » à la racine du fichier.")
        return []
    if not serveurs:
        r.info("aucun serveur déclaré.")
    partage = chemin.name == ".mcp.json"

    for nom, entree in serveurs.items():
        avant = r.erreurs + r.attentions
        if not isinstance(entree, dict):
            r.erreur(nom, "l'entrée doit être un objet.")
            continue
        if not re.fullmatch(r"[A-Za-z0-9_-]+", nom):
            r.attention(nom, f"nom avec des caractères spéciaux : dans les règles de permission, écris "
                             f"mcp__{nom_dans_les_regles(nom)}__… . Préfère lettres, chiffres, tirets.")
        genre = entree.get("type")
        if "url" in entree and genre is None:
            r.erreur(nom, "une entrée avec « url » mais sans « type » est lue comme un serveur stdio : "
                          "ajoute \"type\": \"http\".")
        elif genre == "sse":
            r.attention(nom, "le transport sse est obsolète : utilise \"type\": \"http\" si le serveur le permet.")
        elif genre not in (None, "stdio", "http", "sse"):
            r.erreur(nom, f"type inconnu : {genre} (stdio, http ou sse).")
        if genre in (None, "stdio") and "url" not in entree and not entree.get("command"):
            r.erreur(nom, "serveur stdio sans « command ».")
        if genre in ("http", "sse"):
            url = entree.get("url", "")
            if not url:
                r.erreur(nom, "serveur http sans « url ».")
            elif url.startswith("http://") and not re.match(r"http://(localhost|127\.0\.0\.1|\[::1\])[:/]", url):
                r.attention(nom, "adresse en http:// vers une autre machine : le trafic et les jetons passent en clair.")

        for champ, texte in textes(entree):
            for variable, defaut in VARIABLE.findall(texte):
                if variable == "CLAUDE_PROJECT_DIR" and not defaut and champ in ("command",) + tuple(
                        f"args[{i}]" for i in range(len(entree.get("args") or []))):
                    r.erreur(nom, f"{champ} : ${{CLAUDE_PROJECT_DIR}} n'existe que dans l'environnement du "
                                  "serveur, pas au moment du lancement. Écris ${CLAUDE_PROJECT_DIR:-.}.")
                elif not defaut and variable != "CLAUDE_PROJECT_DIR" and variable not in os.environ:
                    r.attention(nom, f"{champ} : la variable {variable} n'est pas définie dans ton environnement. "
                                     f"Claude Code laissera le texte ${{{variable}}} tel quel.")
            if champ.startswith(("env.", "headers.")) and "${" not in texte and texte.strip():
                cle = champ.split(".", 1)[1]
                valeur = re.sub(r"^(Bearer|Basic|Token)\s+", "", texte.strip(), flags=re.I)
                if FORMES_SECRETS.match(valeur) or (MOTS_SECRETS.search(cle) and len(valeur) >= 8):
                    variable = re.sub(r"[^A-Z0-9]+", "_", (nom if champ.startswith("headers.") else cle).upper())
                    if champ.startswith("headers."):
                        exemple = "Bearer ${" + variable + "_TOKEN}"
                    else:
                        exemple = "${" + variable + "}"
                    r.erreur(nom, f"{champ} : secret écrit en clair. Écris \"{exemple}\" et définis la "
                                  "variable dans ton terminal, ou lis la clé dans un fichier hors du dépôt.")
            if partage and re.match(r"^(/home/|/Users/|[A-Za-z]:\\Users\\)", texte):
                r.attention(nom, f"{champ} : chemin propre à ta machine dans un fichier partagé. "
                                 "Écris ${CLAUDE_PROJECT_DIR:-.}/… pour un fichier du projet.")
            if champ == "command" or champ.startswith("args["):
                if ressemble_a_un_chemin(texte):
                    r.attention(nom, f"{champ} : chemin relatif « {texte} », qui dépend du dossier d'où tu lances "
                                     "claude. Écris ${CLAUDE_PROJECT_DIR:-.}/… .")

        verifier_version(nom, entree, r)

        # Les fichiers de lancement existent-ils ?
        for champ, texte in textes(entree):
            if not (champ == "command" or champ.startswith("args[")):
                continue
            if texte.startswith("${CLAUDE_PROJECT_DIR:-"):
                fichier = projet / VARIABLE.sub("", texte, count=1).lstrip("/")
                if not fichier.exists():
                    conseil = (" Crée l'environnement : outils/preparer-serveurs.sh." if "/.venv/" in texte
                               else " Compile-le (npm run build) ?" if "/dist/" in texte else "")
                    r.attention(nom, f"{champ} : {fichier.relative_to(projet)} introuvable.{conseil}")

        if r.erreurs + r.attentions == avant:
            r.ok(f"{nom}")
    return list(serveurs)


def verifier_regle(regle: str, liste: str, fichier: str, serveurs: set, r: Rapport):
    if not regle.startswith("mcp__"):
        return
    if "(" in regle:
        r.erreur(fichier, f"{liste} « {regle} » : les règles mcp__ avec parenthèses sont ignorées. "
                          "Pour bloquer un paramètre dangereux, refuse-le dans le code du serveur.")
        return
    reste = regle[len("mcp__"):]
    separateur = reste.find("__")
    joker = regle.find("*")
    ancre = separateur != -1 and joker > len("mcp__") + separateur + 1
    if joker != -1 and not ancre:
        if liste == "allow":
            r.erreur(fichier, f"allow « {regle} » : joker non ancré, règle ignorée. Un joker en allow doit "
                              "venir après mcp__<serveur>__, par exemple mcp__github__get_*.")
            return
        if regle == "mcp__*" and liste == "deny":
            r.attention(fichier, "deny « mcp__* » : bloque tous les outils de tous les serveurs MCP.")
            return
    serveur = reste[:separateur] if separateur != -1 else reste.rstrip("*")
    if "." in serveur or " " in serveur:
        r.erreur(fichier, f"{liste} « {regle} » : dans une règle, les points et espaces du nom de serveur "
                          f"deviennent _ : écris mcp__{nom_dans_les_regles(serveur)}… .")
    elif serveurs and serveur and "*" not in serveur and serveur not in serveurs:
        r.attention(fichier, f"{liste} « {regle} » : serveur « {serveur} » absent de .mcp.json "
                             "(normal s'il est en portée local ou user : vérifie avec claude mcp list).")


def verifier_settings(chemin: Path, serveurs: list[str], r: Rapport):
    r.titre(str(chemin))
    donnees = lire_json(chemin, r)
    if not isinstance(donnees, dict):
        return
    noms = {nom_dans_les_regles(s) for s in serveurs}
    avant = r.erreurs + r.attentions
    permissions = donnees.get("permissions") or {}
    regles = {liste: [x for x in permissions.get(liste) or [] if isinstance(x, str)] for liste in ("allow", "ask", "deny")}
    for liste, contenu in regles.items():
        for regle in contenu:
            verifier_regle(regle, liste, chemin.name, noms, r)
    mcp = {liste: {x for x in contenu if x.startswith("mcp__")} for liste, contenu in regles.items()}
    for regle in sorted(mcp["allow"] & mcp["deny"]):
        r.attention(chemin.name, f"« {regle} » est en allow et en deny : deny l'emporte toujours.")
    for regle in sorted(mcp["allow"] & mcp["ask"]):
        r.attention(chemin.name, f"« {regle} » est en allow et en ask : ask passe avant allow.")
    if donnees.get("enableAllProjectMcpServers") is True:
        r.attention(chemin.name, "enableAllProjectMcpServers approuve tous les serveurs de .mcp.json, y compris "
                                 "ceux qu'un futur commit ajoutera, sans te demander.")
    for cle in ("enabledMcpjsonServers", "disabledMcpjsonServers"):
        for s in donnees.get(cle) or []:
            if serveurs and s not in serveurs:
                r.attention(chemin.name, f"{cle} cite « {s} », absent de .mcp.json.")
    total = sum(len(v) for v in mcp.values())
    if r.erreurs + r.attentions == avant:
        r.ok(f"{total} règle(s) MCP valide(s)" if total else "aucune règle MCP")
    r.info("Les noms d'outils ne sont pas vérifiés : compare avec /mcp ou essai.py.")


def verifier_gitignore(projet: Path, serveurs: list[str], r: Rapport):
    gitignore = projet / ".gitignore"
    contenu = gitignore.read_text(encoding="utf-8") if gitignore.exists() else ""
    manques = []
    if any("playwright" in s for s in serveurs) and ".playwright-mcp" not in contenu:
        manques.append(".playwright-mcp/")
    if (projet / "mcp-servers").is_dir() and ".venv" not in contenu:
        manques.append("mcp-servers/*/.venv/")
    if (projet / ".claude" / "settings.local.json").exists() and "settings.local.json" not in contenu:
        manques.append(".claude/settings.local.json")
    if manques:
        r.titre(".gitignore")
        r.attention(".gitignore", "à ajouter : " + ", ".join(manques))


def main() -> int:
    cible = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
    r = Rapport()
    print(f"Vérification MCP : {cible}")
    if cible.is_file():
        projet = cible.parent
        if cible.name.endswith("settings.json") or cible.name.endswith("settings.local.json"):
            verifier_settings(cible, [], r)
        else:
            verifier_mcp_json(cible, projet, r)
    elif cible.is_dir():
        mcp_json = cible / ".mcp.json"
        serveurs = []
        if mcp_json.exists():
            serveurs = verifier_mcp_json(mcp_json, cible, r)
        else:
            r.titre(".mcp.json")
            r.info("absent : pas de serveur en portée project (les portées local et user : claude mcp list).")
        for nom in ("settings.json", "settings.local.json"):
            chemin = cible / ".claude" / nom
            if chemin.exists():
                verifier_settings(chemin, serveurs, r)
        verifier_gitignore(cible, serveurs, r)
    else:
        print(f"{ROUGE}Introuvable : {cible}{FIN}")
        return 2
    couleur = ROUGE if r.erreurs else (JAUNE if r.attentions else VERT)
    print(f"\n{couleur}Bilan : {r.erreurs} erreur(s), {r.attentions} point(s) d'attention.{FIN}")
    return 1 if r.erreurs else 0


if __name__ == "__main__":
    sys.exit(main())
