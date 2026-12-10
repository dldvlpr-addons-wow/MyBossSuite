#!/usr/bin/env bash
# Analyse les combats trouves par chercher_boss_sans_classement.py (boss-<id>.txt).
# Usage : recuperer_boss_sans_classement.sh <zone> <encounterID>...
# Boss deja analyse (dossier <id>/ present) : --positions-lite, sortie <id>-lotN/ (N libre).
# Boss jamais analyse : placement complet (--positions), sortie <id>/.
dir="$(cd "$(dirname "$0")" && pwd)"
cd "$dir/../../.." || exit 1
zone=$1; shift
for id in "$@"; do
    echo "== $zone $id"
    list="$dir/boss-$id.txt"
    if [ ! -s "$list" ]; then echo "   aucun combat trouve"; continue; fi
    args=()
    while read -r fight; do args+=(--report "$fight"); done < "$list"
    if [ -d "reports/forever-$zone/$id" ]; then
        n=2; while [ -e "reports/forever-$zone/$id-lot$n" ]; do n=$((n+1)); done
        mode=--positions-lite; out="reports/forever-$zone/$id-lot$n"
    else
        mode=--positions; out="reports/forever-$zone/$id"
    fi
    python3 tools/wcl-ingest/wcl_report.py --site forever.warcraftlogs.com \
        "${args[@]}" $mode --max-points "${MAX_POINTS:-1500}" --bundle "$out"
    status=$?
    [ $status -eq 3 ] && { echo "budget atteint, relancer dans l'heure"; exit 3; }
    [ $status -ne 0 ] && echo "   echec ($status) pour $zone/$id"
done
exit 0
