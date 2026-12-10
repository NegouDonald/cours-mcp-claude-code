#!/usr/bin/env bash
# Prépare tous les serveurs MCP d'un projet après un clone : environnements Python,
# dépendances Node, compilation. Les .venv, node_modules et dist ne sont pas versionnés :
# chaque membre de l'équipe lance ce script une fois, puis après chaque mise à jour.
#
#   outils/preparer-serveurs.sh [dossier-du-projet] [--tests]
#
#   --tests   installe aussi les dépendances de test et lance les tests de chaque serveur
set -euo pipefail

PROJET="."
TESTS=0
for arg in "$@"; do
  case "$arg" in
    --tests) TESTS=1 ;;
    -h|--help) sed -n '2,9p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) PROJET="$arg" ;;
  esac
done
PROJET="$(cd "$PROJET" && pwd)"
[[ -d "$PROJET/mcp-servers" ]] || { echo "Aucun dossier mcp-servers/ dans $PROJET." >&2; exit 1; }

ECHECS=()
for dossier in "$PROJET"/mcp-servers/*/; do
  nom="$(basename "$dossier")"
  echo "── $nom"
  if [[ -f "$dossier/requirements.txt" ]]; then
    fichier="requirements.txt"
    ((TESTS)) && [[ -f "$dossier/requirements-dev.txt" ]] && fichier="requirements-dev.txt"
    [[ -x "$dossier/.venv/bin/python" ]] || python3 -m venv "$dossier/.venv"
    if "$dossier/.venv/bin/pip" install --quiet --disable-pip-version-check -r "$dossier/$fichier"; then
      echo "  ✓ environnement Python prêt"
    else
      ECHECS+=("$nom (pip)"); continue
    fi
    if ((TESTS)) && [[ -d "$dossier/tests" ]]; then
      (cd "$dossier" && .venv/bin/python -m pytest -q -p no:cacheprovider) && echo "  ✓ tests" || ECHECS+=("$nom (tests)")
    fi
  elif [[ -f "$dossier/package.json" ]]; then
    if (cd "$dossier" && { [[ -f package-lock.json ]] && npm ci --no-audit --no-fund --silent || npm install --no-audit --no-fund --silent; } \
        && npm run --silent build); then
      echo "  ✓ dépendances Node installées et serveur compilé"
    else
      ECHECS+=("$nom (npm)"); continue
    fi
    if ((TESTS)); then
      (cd "$dossier" && npm test --silent) && echo "  ✓ tests" || ECHECS+=("$nom (tests)")
    fi
  else
    echo "  · ni requirements.txt ni package.json : ignoré"
  fi
done

echo
if ((${#ECHECS[@]})); then
  echo "✗ Échecs : ${ECHECS[*]}" >&2
  exit 1
fi
echo "✓ Tous les serveurs sont prêts. Dans Claude Code : /mcp pour les reconnecter."
