#!/usr/bin/env bash
# Enregistre la clé d'API dans ~/.config/<nom>/cle, avec les droits 600, sans l'afficher.
# La clé ne passe ni par l'historique du terminal, ni par la conversation avec Claude.
#
#   ./configurer-cle.sh             # nom par défaut : aangaraapay-test
#   ./configurer-cle.sh mon-serveur
set -euo pipefail

NOM="${1:-aangaraapay-test}"
if [[ ! "$NOM" =~ ^[a-z][a-z0-9-]*$ ]]; then
  echo "Nom invalide : $NOM (lettres minuscules, chiffres et tirets)." >&2
  exit 1
fi

DOSSIER="$HOME/.config/$NOM"
umask 077
mkdir -p "$DOSSIER"

printf "Colle la clé d'API (rien ne s'affiche), puis Entrée : " >&2
IFS= read -rs CLE
echo >&2
if [[ -z "$CLE" ]]; then
  echo "Clé vide : rien n'est enregistré." >&2
  exit 1
fi

printf '%s' "$CLE" > "$DOSSIER/cle"
chmod 600 "$DOSSIER/cle"
unset CLE
echo "Clé enregistrée dans $DOSSIER/cle (droits 600)." >&2
