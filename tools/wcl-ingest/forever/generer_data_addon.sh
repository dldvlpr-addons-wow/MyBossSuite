#!/usr/bin/env bash
# Data BossTimer Forever depuis le cache WCL (lots 1 et 2 de reports/), hors ligne.
# Ligne : zone-reports dossier-data encounter npc "nom" "zone affichee" [extra-npc...]
cd "$(dirname "$0")/../../.." || exit 1
while IFS='|' read -r rzone dir enc npc name zone extras; do
    [ -z "$rzone" ] && continue
    wcl=$enc; [ "$enc" = 1084 ] && wcl=251084
    args=()
    for d in "reports/forever-$rzone/$wcl" "reports/forever-$rzone/$wcl"-lot*; do
        [ -f "$d/rapport.json" ] || continue
        while read -r l; do args+=(--report "$l"); done < <(python3 -I -c 'import json,sys
for b in json.load(open(sys.argv[1]))["bosses"]:
    for f in b["fightSummary"]: print(f["log"])' "$d/rapport.json")
    done
    extra=(); for e in $extras; do extra+=(--extra-npc-id "$e"); done
    replace=()  # plus de --replace : Onyxia est deja Forever, il effacerait les consignes manuelles
    echo "== $name ($((${#args[@]} / 2)) combats)"
    python3 tools/wcl-ingest/wcl_ingest.py --site forever.warcraftlogs.com $([ -z "$ONLINE" ] && echo --offline) \
        "${args[@]}" --encounter "$enc" --npc-id "$npc" "${extra[@]}" --flavor vanilla \
        --raid "$dir" --boss "$name" --zone "$zone" --kind raid --no-phases \
        --limit 60 "${replace[@]}" 2>&1 | awk '/ignore \(hors ligne/ {lost++; next} {print} END {if (lost) print "   " lost " log(s) absent(s) du cache, ignore(s)"}' 
done <<'EOF'
onyxia|Onyxias_Lair|1084|10184|Onyxia|Onyxia's Lair|
hyjal|Hyjal_Summit|3337|249790|Bandalar|Hyjal Summit|
hyjal|Hyjal_Summit|3338|250070|Old Gloomlurker|Hyjal Summit|
hyjal|Hyjal_Summit|3345|250075|Gharalis the Abyssal|Hyjal Summit|254472
hyjal|Hyjal_Summit|3346|250077|Kathris the Haunted|Hyjal Summit|
hyjal|Hyjal_Summit|3341|249787|Anara Chillwind|Hyjal Summit|265464
hyjal|Hyjal_Summit|3342|253861|Elder Minderel|Hyjal Summit|254160 254161
hyjal|Hyjal_Summit|3343|250074|Tracker Stillwind|Hyjal Summit|
hyjal|Hyjal_Summit|3344|250076|Ancient of Decay|Hyjal Summit|
hyjal|Hyjal_Summit|3340|257638|Sylvestris Dusksong|Hyjal Summit|250071
hyjal|Hyjal_Summit|3347|250084|Council of Thorns|Hyjal Summit|250085 250083 250082
hyjal|Hyjal_Summit|3348|250078|Nythus the Dreambound|Hyjal Summit|
hyjal|Hyjal_Summit|3339|250081|Time-Lost Battalion|Hyjal Summit|250080 261790
hyjal|Hyjal_Summit|3349|250079|The Wild King|Hyjal Summit|
barrow-deeps|Barrow_Deeps|3489|259902|Khalith the Dreadspinner|Barrow Deeps|271308
barrow-deeps|Barrow_Deeps|3486|259904|Elder Tangleclaw|Barrow Deeps|
barrow-deeps|Barrow_Deeps|3491|259867|Chillhowl|Barrow Deeps|
barrow-deeps|Barrow_Deeps|3483|259866|Well of Sorrow|Barrow Deeps|
barrow-deeps|Barrow_Deeps|3484|259907|Amethrax|Barrow Deeps|
EOF
tools/gen-toc.sh
