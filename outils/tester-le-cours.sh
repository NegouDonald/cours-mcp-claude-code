#!/usr/bin/env bash
# Lance les tests de tous les modèles et exemples du cours, chacun dans un environnement
# neuf. À relancer après une mise à jour du SDK MCP, de Node ou de Python.
#
#   outils/tester-le-cours.sh              # tout
#   outils/tester-le-cours.sh --sans-node  # seulement Python
set -euo pipefail

COURS="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
NODE=1
[[ "${1:-}" == "--sans-node" ]] && NODE=0
TRAVAIL="$(mktemp -d)"
trap 'rm -rf "$TRAVAIL"' EXIT
ECHECS=()

python3 -c 'import sys; sys.exit(sys.version_info < (3, 10))' \
  || { echo "✗ Python 3.10 ou plus est nécessaire ($(python3 --version))." >&2; exit 1; }

for dossier in modeles/serveur-python modeles/serveur-python-api exemples/routes-spring exemples/paiement-sandbox; do
  echo "── $dossier ($(python3 --version))"
  copie="$TRAVAIL/$(basename "$dossier")"
  cp -r "$COURS/$dossier" "$copie"
  python3 -m venv "$copie/.venv"
  "$copie/.venv/bin/pip" install --quiet --disable-pip-version-check -r "$copie/requirements-dev.txt"
  (cd "$copie" && .venv/bin/python -m pytest -q -p no:cacheprovider) || ECHECS+=("$dossier")
done

if ((NODE)); then
  echo "── modeles/serveur-typescript (node $(node --version))"
  copie="$TRAVAIL/serveur-typescript"
  cp -r "$COURS/modeles/serveur-typescript" "$copie"
  # pipefail : un échec de npm test fait échouer la ligne, même filtrée par grep.
  (cd "$copie" && npm ci --no-audit --no-fund --silent && npm test 2>&1 | grep -E "^# (tests|pass|fail)") \
    || ECHECS+=("modeles/serveur-typescript")
fi

echo "── outils/verifier-mcp.py sur les exemples de configuration"
mkdir -p "$TRAVAIL/config/.claude"
cp "$COURS/exemples/playwright/mcp.json" "$TRAVAIL/config/.mcp.json"
cp "$COURS/exemples/playwright/settings.json" "$TRAVAIL/config/.claude/settings.json"
echo ".playwright-mcp/" > "$TRAVAIL/config/.gitignore"
python3 "$COURS/outils/verifier-mcp.py" "$TRAVAIL/config" >/dev/null || ECHECS+=("verifier-mcp (playwright)")

echo
if ((${#ECHECS[@]})); then
  echo "✗ Échecs : ${ECHECS[*]}" >&2
  exit 1
fi
echo "✓ Tous les tests du cours passent."
