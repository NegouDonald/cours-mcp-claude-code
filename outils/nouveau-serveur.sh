#!/usr/bin/env bash
# Crée un nouveau serveur MCP dans un projet, à partir d'un modèle du cours.
#
#   outils/nouveau-serveur.sh <nom> <dossier-du-projet> [options]
#
# Options :
#   --modele python|api|typescript   modèle de départ (défaut : python)
#   --brancher local|project         branche le serveur dans Claude Code :
#                                      local   → claude mcp add (toi seul, ce projet)
#                                      project → ajoute l'entrée dans .mcp.json (partagé)
#   --sans-installation              ne crée pas l'environnement et ne lance pas les tests
#
# Exemples :
#   outils/nouveau-serveur.sh inventaire ~/projets/mon-app
#   outils/nouveau-serveur.sh paiements ~/projets/mon-app --modele api --brancher project
set -euo pipefail

COURS="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
MODELE="python"
BRANCHER=""
INSTALLER=1
ARGS=()

erreur() { echo "✗ $*" >&2; exit 1; }
etape() { echo; echo "── $*"; }

while (($#)); do
  case "$1" in
    --modele) MODELE="${2:-}"; shift 2 ;;
    --brancher) BRANCHER="${2:-}"; shift 2 ;;
    --sans-installation) INSTALLER=0; shift ;;
    -h|--help) sed -n '2,16p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    -*) erreur "Option inconnue : $1 (voir --help)" ;;
    *) ARGS+=("$1"); shift ;;
  esac
done
((${#ARGS[@]} == 2)) || erreur "Usage : $0 <nom> <dossier-du-projet> [--modele python|api|typescript] [--brancher local|project]"

NOM="${ARGS[0]}"
[[ "$NOM" =~ ^[a-z][a-z0-9-]{1,40}$ ]] \
  || erreur "Nom invalide : « $NOM ». Lettres minuscules, chiffres et tirets, 2 à 41 caractères (pas de point ni d'espace : ils deviennent _ dans les règles de permission)."
[[ -d "${ARGS[1]}" ]] || erreur "Dossier du projet introuvable : ${ARGS[1]}"
PROJET="$(cd "${ARGS[1]}" && pwd)"

case "$MODELE" in
  python) SOURCE="$COURS/modeles/serveur-python"; ANCIEN="modele-python"; OUTIL="chercher_marqueurs" ;;
  api) SOURCE="$COURS/modeles/serveur-python-api"; ANCIEN="modele-api"; OUTIL="consulter_element" ;;
  typescript) SOURCE="$COURS/modeles/serveur-typescript"; ANCIEN="modele-typescript"; OUTIL="chercher_marqueurs" ;;
  *) erreur "Modèle inconnu : $MODELE (python, api ou typescript)" ;;
esac
case "$BRANCHER" in ""|local|project) ;; *) erreur "--brancher : local ou project" ;; esac

DEST="$PROJET/mcp-servers/$NOM"
[[ ! -e "$DEST" ]] || erreur "$DEST existe déjà : choisis un autre nom ou supprime ce dossier."

# ── 1. Copier le modèle, sans les fichiers générés
etape "Copie du modèle « $MODELE » dans mcp-servers/$NOM/"
mkdir -p "$DEST"
tar -C "$SOURCE" \
  --exclude=.venv --exclude=node_modules --exclude=dist --exclude=__pycache__ --exclude=.pytest_cache \
  -cf - . | tar -C "$DEST" -xf -

# ── 2. Renommer (perl : même comportement sous Linux et macOS)
MAJ="$(echo "$NOM" | tr 'a-z-' 'A-Z_')"
grep -rlI --null "$ANCIEN" "$DEST" | xargs -0 perl -pi -e "s/\Q$ANCIEN\E/$NOM/g"
if [[ "$MODELE" == "api" ]]; then
  grep -rlI --null "MODELE_API_CLE" "$DEST" | xargs -0 perl -pi -e "s/MODELE_API_CLE/${MAJ}_CLE/g"
fi
find "$DEST" -type f | sed "s|^$PROJET/|  |" | sort

# ── 3. Ignorer les fichiers générés dans git
etape "Mise à jour de .gitignore"
GITIGNORE="$PROJET/.gitignore"
touch "$GITIGNORE"
for motif in "mcp-servers/*/.venv/" "mcp-servers/*/node_modules/" "mcp-servers/*/dist/" "__pycache__/"; do
  if ! grep -qxF "$motif" "$GITIGNORE"; then
    echo "$motif" >> "$GITIGNORE"
    echo "  + $motif"
  fi
done

# ── 4. Installer et tester
if [[ "$MODELE" == "typescript" ]]; then
  LANCEMENT=(node "$DEST/dist/index.js")
  JSON_COMMANDE='"command": "node",'
  JSON_ARGS="\"args\": [\"\${CLAUDE_PROJECT_DIR:-.}/mcp-servers/$NOM/dist/index.js\"]"
  if ((INSTALLER)); then
    etape "Installation et tests (npm)"
    command -v node >/dev/null || erreur "node introuvable : installe Node 20 ou plus."
    node -e 'process.exit(Number(process.versions.node.split(".")[0]) >= 20 ? 0 : 1)' \
      || erreur "Node $(node --version) : il faut Node 20 ou plus."
    (cd "$DEST" && npm ci --no-audit --no-fund && npm test) || erreur "Les tests échouent : regarde la sortie ci-dessus."
  fi
else
  LANCEMENT=("$DEST/.venv/bin/python" "$DEST/server.py")
  JSON_COMMANDE="\"command\": \"\${CLAUDE_PROJECT_DIR:-.}/mcp-servers/$NOM/.venv/bin/python\","
  JSON_ARGS="\"args\": [\"\${CLAUDE_PROJECT_DIR:-.}/mcp-servers/$NOM/server.py\"]"
  if ((INSTALLER)); then
    etape "Installation et tests (Python)"
    command -v python3 >/dev/null || erreur "python3 introuvable."
    python3 -c 'import sys; sys.exit(sys.version_info < (3, 10))' \
      || erreur "$(python3 --version) : le SDK MCP demande Python 3.10 ou plus."
    python3 -m venv "$DEST/.venv"
    "$DEST/.venv/bin/pip" install --quiet --disable-pip-version-check -r "$DEST/requirements-dev.txt"
    (cd "$DEST" && .venv/bin/python -m pytest -q -p no:cacheprovider) || erreur "Les tests échouent : regarde la sortie ci-dessus."
  fi
fi

# ── 5. Brancher dans Claude Code
if [[ "$BRANCHER" == "local" ]]; then
  etape "Branchement en portée local (claude mcp add)"
  command -v claude >/dev/null || erreur "La commande claude est introuvable. Lance à la main : cd $PROJET && claude mcp add $NOM -- ${LANCEMENT[*]}"
  (cd "$PROJET" && claude mcp add "$NOM" -- "${LANCEMENT[@]}")
elif [[ "$BRANCHER" == "project" ]]; then
  etape "Branchement en portée project (.mcp.json)"
  python3 - "$PROJET/.mcp.json" "$NOM" "$MODELE" <<'PYTHON'
import json, sys
from pathlib import Path
chemin, nom, modele = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
donnees = json.loads(chemin.read_text(encoding="utf-8")) if chemin.exists() else {}
serveurs = donnees.setdefault("mcpServers", {})
if nom in serveurs:
    sys.exit(f"✗ « {nom} » existe déjà dans .mcp.json : rien n'est modifié.")
base = "${CLAUDE_PROJECT_DIR:-.}/mcp-servers/" + nom
if modele == "typescript":
    serveurs[nom] = {"command": "node", "args": [base + "/dist/index.js"]}
else:
    serveurs[nom] = {"command": base + "/.venv/bin/python", "args": [base + "/server.py"]}
chemin.write_text(json.dumps(donnees, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
print(f"  + {nom} ajouté à .mcp.json")
PYTHON
fi

# ── 6. La suite
etape "Serveur « $NOM » créé"
cat <<EOF
Prochaines étapes :
  1. Remplis mcp-servers/$NOM/FICHE.md pour TON outil, avant d'écrire du code.
  2. Remplace l'outil d'exemple ($OUTIL) dans le code, puis les tests.
  3. Casse une règle exprès et vérifie qu'un test échoue.
EOF
[[ "$MODELE" == "api" ]] && echo "  4. Installe la clé dans ton terminal : mcp-servers/$NOM/configurer-cle.sh $NOM"
if [[ -z "$BRANCHER" ]]; then
  cat <<EOF

Pour le brancher, au choix :
  • toi seul, ce projet :
      cd $PROJET && claude mcp add $NOM -- ${LANCEMENT[*]}
  • toute l'équipe, dans .mcp.json :
      "$NOM": { $JSON_COMMANDE $JSON_ARGS }
EOF
fi
cat <<EOF

Permission, dans .claude/settings.json (outil en lecture seule) :
    "allow": ["mcp__${NOM}__$OUTIL"]      ← à changer quand tu renommes l'outil

Puis : claude mcp list   et   /mcp dans une session.
Vérifie la configuration : python3 $COURS/outils/verifier-mcp.py $PROJET
EOF
