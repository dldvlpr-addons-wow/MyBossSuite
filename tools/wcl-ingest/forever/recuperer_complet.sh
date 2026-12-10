#!/usr/bin/env bash
# Retelecharge en mode complet (--positions : casts des joueurs compris) les lots
# recuperes en --positions-lite. Rend mesurables, sur tous les combats :
# dispels, interruptions, defensifs, placement par role.
# Listes des combats : combats/<zone>-<id>-lot<N>.txt (CODE:FIGHT, sans nom de joueur).
# Sortie : reports/forever-<zone>/<id>-lot<N>/ (remplace le lot allege).
# Budget : s'arrete (code 3) avant MAX_POINTS (defaut 3400) points dans l'heure ;
# relancer plus tard, les lots deja faits (fichier .complet) sont sautes.
# Usage : tools/wcl-ingest/forever/recuperer_complet.sh [zone ...]
dir="$(cd "$(dirname "$0")" && pwd)"
cd "$dir/../../.." || exit 1

for list in "$dir"/combats/*-lot*.txt; do
    name=$(basename "$list" .txt)              # ex. hyjal-3337-lot2
    zone=${name%-*-lot*}                        # hyjal, barrow-deeps, onyxia
    lot=${name#"$zone"-}                        # 3337-lot2
    if [ $# -gt 0 ] && [[ " $* " != *" $zone "* ]]; then continue; fi
    out="reports/forever-$zone/$lot"
    [ -f "$out/.complet" ] && continue
    echo "== $zone $lot"
    args=()
    while read -r fight; do [ -n "$fight" ] && args+=(--report "$fight"); done < "$list"
    python3 tools/wcl-ingest/wcl_report.py --site forever.warcraftlogs.com \
        "${args[@]}" --positions --max-points "${MAX_POINTS:-3400}" --bundle "$out"
    status=$?
    [ $status -eq 3 ] && { echo "budget atteint, relancer dans l'heure"; exit 3; }
    if [ $status -eq 0 ]; then touch "$out/.complet"; else echo "   echec ($status) pour $zone/$lot"; fi
done
echo "termine"
exit 0
