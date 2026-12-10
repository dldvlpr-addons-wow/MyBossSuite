#!/usr/bin/env bash
# Lot suivant : LIMIT nouveaux kills classes par boss, sans aucun des combats
# deja analyses (rapport.json de <id>/ et de tous les <id>-lot*/).
# Sortie dans <id>-lotN/, N = premier numero libre.
# Economie de points : --positions-lite (pas de casts joueurs, deux tiers des
# evenements) et arret avant le boss suivant des que MAX_POINTS (defaut 1500)
# sont depenses dans l'heure. Relancer plus tard : le cache garde ce qui est deja lu.
cd "$(dirname "$0")/../../.." || exit 1

BOSSES="
onyxia 251084
hyjal 3337 3338 3345 3346 3341 3342 3343 3344 3340 3347 3348 3339 3349
barrow-deeps 3489 3486 3491 3483 3484
"

failed=""
while read -r zone ids; do
    [ -z "$zone" ] && continue
    for id in $ids; do
        echo "== $zone $id"
        excludes=()
        while read -r fight; do
            excludes+=(--exclude "$fight")
        done < <(python3 -I -c 'import glob,json,sys
seen=set()
for p in glob.glob(sys.argv[1]+"/rapport.json")+glob.glob(sys.argv[1]+"-lot*/rapport.json"):
    for b in json.load(open(p))["bosses"]:
        for f in b["fightSummary"]: seen.add(f["log"])
print("\n".join(sorted(seen)))' "reports/forever-$zone/$id")
        n=2; while [ -e "reports/forever-$zone/$id-lot$n" ]; do n=$((n+1)); done
        out="reports/forever-$zone/$id-lot$n"
        echo "   $(( ${#excludes[@]} / 2 )) combat(s) deja analyse(s) exclu(s)"
        python3 tools/wcl-ingest/wcl_report.py --site forever.warcraftlogs.com \
            --encounter "$id" --limit "${LIMIT:-10}" --positions-lite --max-points "${MAX_POINTS:-1500}" "${excludes[@]}" \
            --bundle "$out"
        status=$?
        if [ "$status" -eq 3 ]; then
            echo "budget de points atteint : arret avant $zone/$id, relancer dans l'heure"
            exit 3
        fi
        if [ "$status" -eq 4 ]; then
            echo "   rien de neuf au classement pour $zone/$id"; rmdir "$out" 2>/dev/null
        elif [ "$status" -ne 0 ]; then
            failed="$failed $zone/$id"
        elif python3 -I -c 'import json,sys
sys.exit(1 if json.load(open(sys.argv[1]))["failed"] else 0)' "$out/rapport.json"; then
            :
        else
            failed="$failed $zone/$id(partiel)"
        fi
    done
done <<< "$BOSSES"

[ -n "$failed" ] && echo "ECHECS :$failed" || echo "tout est recupere"
