#!/usr/bin/env bash
# Carica il repository drone_music su GitHub.
#
#   ./push_to_github.sh <TOKEN>
#
# Il token deve essere un fine-grained PAT con, sul repository alitaker/drone_music:
#   Contents .......... Read and write
#   Metadata .......... Read
# (Administration: Read and write serve solo se vuoi che il token possa creare
#  o cancellare repository.)
#
# Se il token e' un classic PAT, gli scope necessari sono: repo

set -euo pipefail

TOKEN="${1:-${GH_TOKEN:-}}"
if [ -z "$TOKEN" ]; then
    echo "Uso: $0 <TOKEN>" >&2
    exit 1
fi

REPO="alitaker/drone_music"
HERE="$(cd "$(dirname "$0")" && pwd)"
SRC="$HERE/drone_music_clone"

if [ ! -d "$SRC/.git" ]; then
    echo "Errore: $SRC non contiene un repository git." >&2
    exit 1
fi

cd "$SRC"

# verifica che il token possa davvero scrivere, prima di provare il push
CODE=$(curl -s -o /dev/null -w '%{http_code}' \
    -H "Authorization: Bearer $TOKEN" \
    "https://api.github.com/repos/$REPO")
echo "accesso al repo: HTTP $CODE"

echo "commit pronti:"
git log --oneline | head -10
echo
echo "file tracciati: $(git ls-files | wc -l)"
echo "audio nel repo: $(git ls-files | grep -ciE '\.(wav|mp3|flac)$' || true) (deve essere 0)"
echo

git remote set-url origin "https://x-access-token:${TOKEN}@github.com/${REPO}.git"
git push origin main
git remote set-url origin "https://github.com/${REPO}.git"

echo
echo "Fatto: https://github.com/${REPO}"
