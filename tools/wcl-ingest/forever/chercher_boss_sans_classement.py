"""Cherche, dans les raids deja connus d'une zone (codes des rapport.json de
reports/forever-<zone>/), les combats d'autres boss : kills non classes et wipes.

Usage : chercher_boss_sans_classement.py <zone> <encounterID>...
  barrow-deeps 3485 3487 3490   (boss absents du classement)
  hyjal 3347 3348 3349          (boss a peu de kills classes)

Le filtre zoneID de reportData.reports ne renvoie aucun log Forever : on lit
donc la liste des combats de chaque raid connu, 10 raids par requete.
Les combats deja analyses (rapport.json de <id>/ et <id>-lot*/) sont ecartes.
Kills d'abord, puis les wipes les plus avances (fightPercentage le plus bas).
Ecrit boss-<id>.txt : une ligne CODE:FIGHT par combat, au plus LIMIT.
"""
import glob
import json
import os
import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "tools" / "wcl-ingest"))
import wcl_api  # noqa: E402

if len(sys.argv) < 3:
    sys.exit(__doc__)
ZONE = sys.argv[1]
BOSSES = tuple(int(b) for b in sys.argv[2:])
LIMIT = int(os.environ.get("LIMIT", "10"))
OUT = pathlib.Path(__file__).parent
ROOT = str(REPO / "reports" / ("forever-" + ZONE))


def logs(pattern):
    return {entry["log"]
            for path in glob.glob(pattern)
            for boss in json.load(open(path, encoding="utf-8"))["bosses"]
            for entry in boss["fightSummary"]}


codes = sorted({log.split(":")[0] for log in logs(ROOT + "/*/rapport.json")})
known = {b: logs("%s/%d/rapport.json" % (ROOT, b)) | logs("%s/%d-lot*/rapport.json" % (ROOT, b))
         for b in BOSSES}
wcl_api.use_site("forever.warcraftlogs.com")
token = wcl_api.get_token(*wcl_api.load_credentials())
# RANKED="3489 3484" : ajoute tous les raids de la 1re page du classement de
# ces boss (environ 1 point par boss), pas seulement les 20 deja analyses.
for ranked in os.environ.get("RANKED", "").split():
    _, ranked_fights = wcl_api.discover_reports(token, int(ranked), 10000, None)
    codes = sorted(set(codes) | {code for code, _ in ranked_fights})
print("%d raids connus" % len(codes))
found = {b: [] for b in BOSSES}
for start in range(0, len(codes), 10):
    batch = codes[start:start + 10]
    query = "query{reportData{%s}}" % " ".join(
        'r%d: report(code:"%s"){code fights{id encounterID kill fightPercentage}}' % (i, code)
        for i, code in enumerate(batch))
    data = wcl_api.graphql(token, query, {}, cached=False, store=False)["reportData"]
    for report in data.values():
        for fight in (report or {}).get("fights") or []:
            boss = fight["encounterID"]
            if boss in found and "%s:%d" % (report["code"], fight["id"]) not in known[boss]:
                found[boss].append((not fight["kill"], fight["fightPercentage"] or 100,
                                    report["code"], fight["id"]))

for boss in BOSSES:
    fights = sorted(found[boss])[:LIMIT]
    kills = sum(1 for wipe, *_ in found[boss] if not wipe)
    print("%d : %d nouveau(x) combat(s) dont %d kill(s), %d gardes"
          % (boss, len(found[boss]), kills, len(fights)))
    (OUT / ("boss-%d.txt" % boss)).write_text(
        "".join("%s:%d\n" % (code, fight) for *_, code, fight in fights), encoding="utf-8")
print(wcl_api.rate_limit_line(token))
