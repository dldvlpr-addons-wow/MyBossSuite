#!/usr/bin/env python3
"""Chaine WCL de bout en bout, sans reseau : cache disque, --offline, retry,
selection des logs, rapport, validateur de data.

Le cache est rempli ici avec des reponses construites a la main, au format de
l'API. Les sorties completes de `wcl_ingest` et de `wcl_report` sont comparees
a des fichiers de reference (`tests/fixtures/wcl/*.golden`) : un changement
d'heuristique montre son effet exact. Apres un changement voulu :

    UPDATE_GOLDEN=1 python3 tests/test_wcl_offline.py
"""

import contextlib
import email.message
import io
import json
import math
import os
import sys
import tempfile
import urllib.error
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools" / "wcl-ingest"))
sys.path.insert(0, str(ROOT / "tools" / "wa-extract"))

import validate_data  # noqa: E402
import wcl_alerts  # noqa: E402
import wcl_api  # noqa: E402
import wcl_ingest  # noqa: E402
import wcl_report  # noqa: E402
import wcl_strat  # noqa: E402

GOLDEN = ROOT / "tests" / "fixtures" / "wcl"
SITE = "classic.warcraftlogs.com"
passed = failed = 0


def ok(condition, label):
    global passed, failed
    if condition:
        passed += 1
        print(f"  ok   {label}")
    else:
        failed += 1
        print(f"  FAIL {label}")


def golden(name, text, label):
    path = GOLDEN / name
    if os.environ.get("UPDATE_GOLDEN"):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    expected = path.read_text(encoding="utf-8") if path.exists() else None
    ok(expected == text, label)
    if expected is not None and expected != text:
        import difflib
        sys.stdout.writelines(difflib.unified_diff(
            expected.splitlines(True), text.splitlines(True), "attendu", "obtenu"))


def run(main, argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = main(argv)
    return code, out.getvalue(), err.getvalue()


# ----------------------------------------------------------------------------
# Deux pulls synthetiques d'un meme boss
# ----------------------------------------------------------------------------

BOSS, FLAME, VOLLEY, MELEE = 10184, 17086, 18435, 1
ACTORS = [
    {"id": 1, "gameID": BOSS, "name": "Onyxia", "type": "NPC", "subType": "Boss"},
    {"id": 2, "gameID": 0, "name": "Alice", "type": "Player", "subType": "Mage"},
    {"id": 3, "gameID": 0, "name": "Bob", "type": "Player", "subType": "Priest"},
    {"id": 4, "gameID": 0, "name": "Carol", "type": "Player", "subType": "Hunter"},
]
ABILITIES = [{"gameID": FLAME, "name": "Flame Breath"},
             {"gameID": VOLLEY, "name": "Fireball Volley"}]


def fight(code, fight_id, shift, encounter=1084, name="Onyxia", kill=True):
    start = 1_000_000.0 * fight_id
    end = start + 100_000

    def at(seconds):
        return start + (seconds + shift) * 1000

    # Positions (centiemes d'unite) : boss en 0,0 ; Alice a 5, Bob a 6, Carol a 30.
    casts = [{"type": "cast", "sourceID": 1, "abilityGameID": FLAME, "timestamp": at(t),
              "resourceActor": 1, "x": 0, "y": 0}
             for t in (12, 37, 62, 87)]
    casts += [{"type": "begincast", "sourceID": 1, "abilityGameID": VOLLEY, "timestamp": at(20)},
              {"type": "cast", "sourceID": 1, "abilityGameID": VOLLEY, "timestamp": at(22)},
              # Ecartes, et comptes : source inconnue, sort absent.
              {"type": "cast", "sourceID": 99, "abilityGameID": FLAME, "timestamp": at(30)},
              {"type": "cast", "sourceID": 1, "timestamp": at(31)}]
    damage = [{"type": "damage", "sourceID": 1, "targetID": 2, "abilityGameID": FLAME,
               "amount": 3000, "timestamp": at(12.2), "resourceActor": 2, "x": 500, "y": 0},
              {"type": "damage", "sourceID": 1, "targetID": 3, "abilityGameID": FLAME,
               "amount": 2500, "timestamp": at(12.3), "resourceActor": 2, "x": 600, "y": 0},
              {"type": "damage", "sourceID": 1, "targetID": 2, "abilityGameID": MELEE,
               "amount": 900, "timestamp": at(5)},
              {"type": "damage", "sourceID": 1, "targetID": 3, "abilityGameID": VOLLEY,
               "amount": 400, "tick": True, "timestamp": at(23)}]
    debuffs = [{"type": "applydebuff", "sourceID": 1, "targetID": 3, "abilityGameID": VOLLEY,
                "timestamp": at(22.1)},
               {"type": "removedebuff", "sourceID": 1, "targetID": 3, "abilityGameID": VOLLEY,
                "timestamp": at(30)}]
    # Bob meurt apres le tick de Fireball Volley ; la source d'une mort est -1.
    deaths = [{"type": "death", "sourceID": -1, "targetID": 3, "timestamp": at(24)}]
    friendly_casts = [{"type": "cast", "sourceID": 4, "abilityGameID": 75, "timestamp": at(11),
                       "resourceActor": 1, "x": 3000, "y": 0}]
    return {"code": code, "id": fight_id, "start": start, "end": end, "kill": kill,
            "deaths": deaths, "friendly_casts": friendly_casts,
            "encounter": encounter, "name": name,
            "casts": casts, "damage": damage, "debuffs": debuffs}


FIGHTS = [fight("ABC", 3, 0.0), fight("DEF", 1, 1.0, kill=False)]
# Second boss du meme rapport ABC, pour `--report ABC` (raid entier).
RAGNAROS = fight("ABC", 5, 2.0, encounter=672, name="Ragnaros", kill=False)


def put(query, variables, data):
    wcl_api._write_cache(wcl_api.cache_path(query, variables), data)


def events_query(data_type, hostility, resources=False):
    return wcl_api.EVENTS_QUERY % {"data_type": data_type, "hostility": hostility,
                                   "resources": "true" if resources else "false"}


def fill_cache():
    for f in FIGHTS + [RAGNAROS]:
        put(wcl_api.FIGHT_QUERY, {"code": f["code"], "fight": f["id"]},
            {"reportData": {"report": {
                "fights": [{"id": f["id"], "startTime": f["start"], "endTime": f["end"],
                            "encounterID": f["encounter"], "name": f["name"], "kill": f["kill"],
                            "friendlyPlayers": [2, 3]}],
                "masterData": {"actors": ACTORS, "abilities": ABILITIES}}}})
        for data_type, hostility, key, resources in (
                ("Casts", "Enemies", "casts", (False, True)),
                ("DamageTaken", "Friendlies", "damage", (False, True)),
                ("Debuffs", "Friendlies", "debuffs", (False,)),
                ("Deaths", "Friendlies", "deaths", (False,)),
                ("Casts", "Friendlies", "friendly_casts", (True,))):
            for with_resources in resources:
                # Sans includeResources, WCL ne donne pas de position.
                data = f[key] if with_resources else [
                    {k: v for k, v in e.items() if k not in ("x", "y", "resourceActor")}
                    for e in f[key]]
                put(events_query(data_type, hostility, with_resources),
                    {"code": f["code"], "fight": f["id"], "start": f["start"], "end": f["end"],
                     "filter": None},
                    {"reportData": {"report": {"events": {"data": data,
                                                          "nextPageTimestamp": None}}}})
    # phaseTransitions pour le premier log seulement : le second doit se
    # degrader (avertissement unique), pas faire tomber le passage.
    first = FIGHTS[0]
    put(wcl_api.PHASES_QUERY, {"code": first["code"], "fight": first["id"]},
        {"reportData": {"report": {
            "fights": [{"id": first["id"], "phaseTransitions": [
                {"id": 1, "startTime": first["start"]},
                {"id": 2, "startTime": first["start"] + 50_000}]}],
            "phases": [{"encounterID": 1084, "phases": [{"id": 1, "name": "Sol"},
                                                        {"id": 2, "name": "Vol"}]}]}}})
    put(wcl_api.REPORT_FIGHTS_QUERY, {"code": "ABC"}, {"reportData": {"report": {
        "title": "Raid", "endTime": 0, "fights": [
            {"id": 3, "name": "Onyxia", "encounterID": 1084, "kill": True},
            {"id": 4, "name": "Trash", "encounterID": 0, "kill": False},
            {"id": 5, "name": "Ragnaros", "encounterID": 672, "kill": False}]}}})
    put(wcl_api.RANKINGS_QUERY,
        {"encounterId": 1084, "partition": None, "difficulty": None, "size": None},
        {"worldData": {"encounter": {"name": "Onyxia", "fightRankings": {"rankings": [
            {"report": {"code": f["code"], "fightID": f["id"]}} for f in FIGHTS]}}}})


# ----------------------------------------------------------------------------
print("cache disque")

with tempfile.TemporaryDirectory() as tmp:
    wcl_api.use_site(SITE)
    wcl_api.use_cache(tmp)
    sent = []
    saved_post = wcl_api._post

    def fake_post(token, query, variables):
        sent.append(query)
        return {"data": {"n": len(sent)}}

    wcl_api._post = fake_post
    try:
        first = wcl_api.graphql("t", "query { a }", {"x": 1})
        again = wcl_api.graphql("t", "query {   a }", {"x": 1})
        ok(first == again == {"n": 1} and len(sent) == 1,
           "seconde lecture servie par le cache (espaces de la requete ignores)")
        wcl_api.use_site("fresh.warcraftlogs.com")
        wcl_api.graphql("t", "query { a }", {"x": 1})
        ok(len(sent) == 2, "autre site : autre entree de cache")
        wcl_api.use_site(SITE)
        wcl_api.graphql("t", "query { b }", {}, cached=False)
        wcl_api.graphql("t", "query { b }", {}, cached=False)
        ok(len(sent) == 4, "cached=False : jamais relue en ligne")
        wcl_api.use_cache(tmp, offline=True)
        ok(wcl_api.graphql("t", "query { b }", {}, cached=False) == {"n": 4},
           "... mais servie hors ligne")
        try:
            wcl_api.graphql("t", "query { absent }", {})
            ok(False, "hors ligne : une absence leve WCLError")
        except wcl_api.WCLError as exc:
            ok("--offline" in str(exc) and len(sent) == 4,
               "hors ligne : une absence leve WCLError, sans requete")
        wcl_api.use_cache(tmp, refresh=True)
        ok(wcl_api.graphql("t", "query { a }", {"x": 1}) == {"n": 5}, "--refresh : relue sur l'API")
        wcl_api.use_cache(tmp)
        ok(wcl_api.graphql("t", "query { a }", {"x": 1}) == {"n": 5}, "... et reecrite dans le cache")
        wcl_api.graphql("t", "query { c }", {}, store=False)
        wcl_api.graphql("t", "query { c }", {}, store=False)
        ok(len(sent) == 7, "store=False : jamais ecrite")
        path = wcl_api.cache_path("query { d }", {})
        path.write_text("{tronque", encoding="utf-8")
        ok(wcl_api.graphql("t", "query { d }", {}) == {"n": 8}, "entree illisible : relue sur l'API")
        wcl_api.use_cache(None)
        wcl_api.graphql("t", "query { a }", {"x": 1})
        ok(len(sent) == 9, "cache desactive par defaut (bibliotheque, tests)")
        import stat
        entry = next(Path(tmp).rglob("*.json"))
        ok(stat.S_IMODE(entry.stat().st_mode) == 0o600
           and stat.S_IMODE(entry.parent.stat().st_mode) == 0o700,
           "cache en 0600/0700 (rapports prives)")
    finally:
        wcl_api._post = saved_post
        wcl_api.use_cache(None)
        wcl_api.use_site(wcl_api.DEFAULT_SITE)

# ----------------------------------------------------------------------------
print()
print("pagination et logs en cours")

saved_graphql = wcl_api.graphql
pages = []


def looping(token, query, variables, **k):
    pages.append(variables["start"])
    return {"reportData": {"report": {"events": {"data": [{"n": 1}], "nextPageTimestamp": 5.0}}}}


wcl_api.graphql = looping
try:
    try:
        wcl_api.fetch_events("t", "C", 1, 5.0, 10.0, "Casts")
        ok(False, "curseur qui n'avance pas : WCLError")
    except wcl_api.WCLError as exc:
        ok("bloquee" in str(exc) and len(pages) == 1, "curseur qui n'avance pas : arret au premier tour")
    counter = iter(range(1, 10**6))
    wcl_api.graphql = lambda token, query, variables, **k: {"reportData": {"report": {"events": {
        "data": [], "nextPageTimestamp": float(next(counter))}}}}
    try:
        wcl_api.fetch_events("t", "C", 1, 0.0, 10.0**9, "Casts")
        ok(False, "plafond de pages : WCLError")
    except wcl_api.WCLError as exc:
        ok("pages" in str(exc), "plafond de %d pages : WCLError" % wcl_api.MAX_PAGES)
finally:
    wcl_api.graphql = saved_graphql

with tempfile.TemporaryDirectory() as tmp:
    import time as _time
    wcl_api.use_site(SITE)
    wcl_api.use_cache(tmp)
    saved_post = wcl_api._post
    now_ms = _time.time() * 1000

    def report_post(token, query, variables):
        end = {"LIVE": now_ms - 60_000, "NULL": None}.get(variables["code"], now_ms - 86_400_000)
        if "title" in query:
            return {"data": {"reportData": {"report": {"title": "T", "endTime": end, "fights": []}}}}
        if "masterData" in query:
            return {"data": {"reportData": {"report": {
                "endTime": end, "fights": [{"id": 1, "startTime": 0, "endTime": 1000}],
                "masterData": {"actors": [], "abilities": []}}}}}
        return {"data": {"reportData": {"report": {"events": {"data": [{"n": 1}],
                                                              "nextPageTimestamp": None}}}}}

    wcl_api._post = report_post
    try:
        for code in ("LIVE", "DONE"):
            wcl_api.fetch_fight("t", code, 1)
            wcl_api.fetch_events("t", code, 1, 0.0, 1000.0, "Casts")
        files = list(Path(tmp).rglob("*.json"))
        ok(len(files) == 2, "rapport recent (live) : ni combat ni evenements en cache ; termine : les deux")
        seen_queries = []
        wcl_api._post = lambda token, query, variables: seen_queries.append(query) or report_post(
            token, query, variables)
        wcl_api.fetch_fights("t", "DONE")
        wcl_api.fetch_fights("t", "DONE")
        ok(len(seen_queries) == 2, "liste des combats : toujours relue en ligne (raid en cours, pause)")
        wcl_api._post = report_post
        before = len(list(Path(tmp).rglob("*.json")))
        with contextlib.redirect_stderr(io.StringIO()) as err:
            wcl_api.fetch_fight("t", "NULL", 1)
        ok(len(list(Path(tmp).rglob("*.json"))) == before and "illisible" in err.getvalue(),
           "endTime illisible : combat traite comme en cours (pas de cache), dit")
        yielded = list(wcl_api.iter_fights("t", [("DONE", 1)], lambda *a: "payload"))
        ok(len(yielded) == 1 and yielded[0][-1] == "payload", "iter_fights : combat et charge utile")

        def broken(*a):
            raise wcl_api.WCLError("panne")
        with contextlib.redirect_stderr(io.StringIO()) as err:
            ok(list(wcl_api.iter_fights("t", [("DONE", 1)], broken)) == []
               and "DONE:1 ignore (panne)" in err.getvalue(),
               "iter_fights : log en echec signale puis saute")
    finally:
        wcl_api._post = saved_post
        wcl_api.use_cache(None)
        wcl_api.use_site(wcl_api.DEFAULT_SITE)

# ----------------------------------------------------------------------------
print()
print("limite de debit")


class Response(io.BytesIO):
    pass


def http_error(code, retry_after=None):
    headers = email.message.Message()
    if retry_after is not None:
        headers["Retry-After"] = retry_after
    return urllib.error.HTTPError("https://x", code, "err", headers, None)


saved_urlopen, saved_sleep = wcl_api.urllib.request.urlopen, wcl_api._sleep
delays = []
wcl_api._sleep = delays.append
try:
    script = [http_error(429, "7"), http_error(503), Response(b'{"data": {"ok": 1}}')]

    def urlopen(request, timeout=None):
        item = script.pop(0)
        if isinstance(item, Exception):
            raise item
        return item

    wcl_api.urllib.request.urlopen = urlopen
    with contextlib.redirect_stderr(io.StringIO()):
        result = wcl_api.graphql("t", "query { x }", {})
    ok(result == {"ok": 1}, "429 puis 503 : retente jusqu'au succes")
    ok(delays == [7.0, 10.0], "Retry-After respecte, sinon attente croissante")

    delays.clear()
    script[:] = [http_error(429, "9999")] * wcl_api.MAX_ATTEMPTS
    try:
        with contextlib.redirect_stderr(io.StringIO()):
            wcl_api.graphql("t", "query { x }", {})
        ok(False, "429 persistant : WCLError")
    except wcl_api.WCLError as exc:
        ok("points" in str(exc) and len(delays) == wcl_api.MAX_ATTEMPTS - 1,
           "429 persistant : WCLError qui parle des points, essais plafonnes")
    ok(max(delays) == wcl_api.MAX_RETRY_DELAY, "Retry-After demesure : attente plafonnee")

    delays.clear()
    script[:] = [http_error(401)]
    try:
        wcl_api.graphql("t", "query { x }", {})
        ok(False, "401 : pas de retry")
    except wcl_api.WCLError:
        ok(not delays, "401 : erreur immediate, pas de retry")
finally:
    wcl_api.urllib.request.urlopen, wcl_api._sleep = saved_urlopen, saved_sleep

# ----------------------------------------------------------------------------
print()
print("points d'API")

with tempfile.TemporaryDirectory() as tmp:
    wcl_api.use_cache(tmp)
    saved_post = wcl_api._post
    wcl_api._post = lambda token, query, variables: {"data": {"rateLimitData": {
        "limitPerHour": 3600, "pointsSpentThisHour": 42.5, "pointsResetIn": 900}}}
    try:
        line = wcl_api.rate_limit_line("t")
        ok(line == "points API : 42.5 / 3600 cette heure (remise a zero dans 900 s)",
           "rateLimitData lu et formate")
        ok(not any(Path(tmp).rglob("*.json")), "compteur de points jamais mis en cache")
        wcl_api._post = lambda *a: {"data": {"rateLimitData": None}}
        ok(wcl_api.rate_limit_line("t") is None, "rateLimitData absent : pas de ligne")

        def broken(*a):
            raise wcl_api.WCLError("panne")
        wcl_api._post = broken
        ok(wcl_api.rate_limit_line("t") is None, "echec de la requete : pas de ligne, pas d'exception")
        wcl_api.use_cache(tmp, offline=True)
        ok(wcl_api.rate_limit_line("t") is None, "hors ligne : pas de requete")
    finally:
        wcl_api._post = saved_post
        wcl_api.use_cache(None)

# ----------------------------------------------------------------------------
print()
print("selection des logs")

items = list(range(100))
ok(wcl_api.spread_pick(items, 5) == [0, 25, 50, 74, 99], "spread : repartis, extremes compris")
ok(wcl_api.spread_pick(items[:3], 10) == [0, 1, 2], "spread : moins de logs que demande")
ok(wcl_api.spread_pick(items, 1) == [50] and wcl_api.spread_pick(items, 0) == [],
   "spread : un seul log = le milieu du classement, pas le record ; 0 = aucun")

saved_graphql = wcl_api.graphql
seen_vars = []
wcl_api.graphql = lambda token, query, variables, **k: seen_vars.append((variables, k)) or {
    "worldData": {"encounter": {"name": "E", "fightRankings": {"rankings": [
        {"report": {"code": "A", "fightID": 1}}, {"report": {"code": "A", "fightID": 1}},
        {"report": {"code": "B", "fightID": 2}}, {"report": None},
        {"report": {"code": "C", "fightID": 3}}]}}}}
try:
    name, picked = wcl_api.discover_reports("t", 1084, 2, 3, difficulty=4, size=40, pick="spread")
    ok(picked == [("A", 1), ("C", 3)], "doublons et rapports nuls ignores avant la repartition")
    variables, kwargs = seen_vars[-1]
    ok(variables == {"encounterId": 1084, "partition": 3, "difficulty": 4, "size": 40},
       "difficulte et taille transmises")
    ok(kwargs.get("cached") is False, "classement jamais relu depuis le cache en ligne")
    ok(wcl_api.discover_reports("t", 1084, 2, None)[1] == [("A", 1), ("B", 2)],
       "top : les premiers du classement")
    ok(wcl_api.discover_reports("t", 1084, 2, None, exclude={("A", 1)})[1] == [("B", 2), ("C", 3)],
       "exclude : un combat deja analyse n'est jamais repris")
finally:
    wcl_api.graphql = saved_graphql

# ----------------------------------------------------------------------------
print()
print("ingestion hors ligne, de bout en bout")

with tempfile.TemporaryDirectory() as tmp:
    wcl_api.use_site(SITE)
    wcl_api.use_cache(tmp)
    fill_cache()
    common = ["--offline", "--cache-dir", tmp, "--site", SITE]

    code, out, err = run(wcl_ingest.main, common + [
        "--report", "ABC:3", "--report", "DEF:1", "--npc-id", str(BOSS),
        "--flavor", "vanilla", "--raid", "Test_Raid", "--boss", "Test_Boss",
        "--no-phases", "--dry-run"])
    ok(code == 0, "wcl_ingest --offline : succes sans identifiants ni reseau")
    ok("evenements ecartes : 2 (source absente de masterData)" in err
       and "evenements ecartes : 2 (sans abilityGameID)" in err, "ecartes comptes par raison")
    ok("Flame Breath" in out, "nom du sort dans le resume")
    golden("ingest_dry_run.golden", out, "sortie de wcl_ingest identique a la reference")

    code, out, err = run(wcl_ingest.main, common + [
        "--encounter", "1084", "--npc-id", str(BOSS), "--min-reports", "3",
        "--flavor", "vanilla", "--raid", "Test_Raid", "--boss", "Test_Boss",
        "--no-phases", "--dry-run", "--pick", "top"])
    ok(code == 1 and "vus dans moins de 3 log(s)" in out,
       "--encounter hors ligne : classement relu ; sorts rares nommes")

    code, out, err = run(wcl_report.main, common + [
        "--report", "ABC:3", "--report", "DEF:1", "--npc-id", str(BOSS),
        "--jsonl", str(Path(tmp) / "events.jsonl")])
    ok(code == 0, "wcl_report --offline : succes")
    ok(err.count("phaseTransitions indisponible") == 1, "phaseTransitions absente : un seul avertissement")
    golden("report.md.golden", out, "rapport markdown identique a la reference")
    lines = (Path(tmp) / "events.jsonl").read_text(encoding="utf-8").splitlines()
    first_event = json.loads(lines[0])
    ok(len(lines) == 2 * 13 and {"log", "t", "phase", "spellId", "spell", "sourceNpc",
                                 "target", "amount"} <= set(first_event),
       "JSONL : un evenement par ligne, champs normalises")
    phased = [json.loads(line) for line in lines if json.loads(line)["log"] == "ABC:3"]
    ok(any(e["phase"] == 2 for e in phased) and all(
        e["phase"] is None for e in map(json.loads, lines) if e["log"] == "DEF:1"),
       "phase WCL posee la ou phaseTransitions existe, None ailleurs")

    code, out, err = run(wcl_report.main, common + [
        "--report", "ABC:3", "--report", "DEF:1", "--npc-id", str(BOSS), "--format", "csv"])
    header, *rows = out.splitlines()
    ok(code == 0 and header.startswith("spellId,spell,logs") and len(rows) == 3,
       "CSV : en-tete et une ligne par sort (melee compris)")
    code, out, err = run(wcl_report.main, common + [
        "--report", "ABC:3", "--report", "DEF:1", "--format", "json"])
    spells = {row["spellId"]: row for row in json.loads(out)["bosses"][0]["spells"]}
    ok(spells[FLAME]["castsPerLog"] == 4.0 and spells[FLAME]["interval"] == 25.0
       and spells[FLAME]["playersHitPerLog"] == 2.0 and spells[VOLLEY]["debuffsPerLog"] == 1.0,
       "JSON : cadence, joueurs touches et debuffs mesures")

    ok("evenements ecartes : 2 (source absente de masterData)" in err,
       "rapport : ecartes comptes par raison")

    code, out, err = run(wcl_report.main, common + [
        "--encounter", "1084", "--limit", "1", "--format", "json"])
    ok(code == 0 and list(json.loads(out)["bosses"][0]["fights"]) == ["DEF:1"],
       "--encounter sans --pick : spread par defaut, le milieu du classement")
    ok(wcl_report.csv_cell("=HYPERLINK(1)") == "'=HYPERLINK(1)" and wcl_report.csv_cell("Flame") == "Flame"
       and wcl_report.csv_cell(-3) == -3, "CSV : formule neutralisee, nombres intacts")
    code, out, err = run(wcl_report.main, common + [
        "--report", "ABC:3", "--out", str(Path(tmp) / "absent" / "x.md")])
    ok(code == 2 and "impossible d'ecrire" in err, "sortie impossible : code 2, message, pas de trace")
    code, out, err = run(wcl_ingest.main, common + ["--whoami"])
    ok(code == 2 and "--offline" in err, "--whoami --offline refuse")

    print()
    print("analyse de strat : combats, morts, placement")
    code, out, err = run(wcl_report.main, common + [
        "--report", "ABC:3", "--report", "DEF:1", "--npc-id", str(BOSS), "--format", "json",
        "--positions"])
    boss = json.loads(out)["bosses"][0] if code == 0 else {}
    summary = {row["log"]: row for row in boss.get("fightSummary", [])}
    ok(summary.get("ABC:3", {}).get("best") and not summary.get("DEF:1", {}).get("kill"),
       "meilleur kill marque, wipe reconnu")
    deaths = boss.get("deaths", [])
    ok(len(deaths) == 2 and all(d["player"] == "Bob" and d["spell"] == "Fireball Volley"
                                for d in deaths),
       "mort sans sort fatal : dernier coup recu (source -1 acceptee)")
    spells = {row["spellId"]: row for row in boss.get("spells", [])}
    flame = spells.get(FLAME, {})
    ok(flame.get("distBossHit") == 5.5 and flame.get("distBossOthers") == 30.0
       and flame.get("spread") == 1.0,
       "placement : touches a 5-6 du boss, autre joueur a 30, touches serres")
    ok(spells.get(VOLLEY, {}).get("deaths") == 2 and flame.get("hitsPerKill") == 2.0
       and flame.get("hitsPerWipe") == 2.0, "morts causees et coups par kill / wipe")
    ok(wcl_strat.position_at({("L", "A", None): ([1.0], [(0, 0)])}, "L", "A", 7.0) is None
       and wcl_strat.position_at({("L", "A", None): ([1.0], [(0, 0)])}, "L", "A", 5.0) == (0, 0),
       "position de plus de 5 s : inconnue ; plus recente : connue")

    actors = {1: {"gameID": 12129, "name": "Whelp", "type": "NPC"},
              2: {"gameID": 0, "name": "Alice", "type": "Player"},
              3: {"gameID": 416, "name": "Imp", "type": "Pet"}}
    abilities = {7: "Bite", 9: "Firebolt"}

    def norm(event):
        return wcl_report.normalize(event, "L", actors, abilities, 0.0, [])

    pet = norm({"type": "cast", "sourceID": 3, "abilityGameID": 9, "timestamp": 1000})
    ok(pet["sourceNpc"] is None and not wcl_strat.from_enemy(pet),
       "familier : ni ennemi ni sort du boss")
    whelps = [
        norm({"type": "cast", "sourceID": 1, "sourceInstance": 1, "abilityGameID": 7,
              "timestamp": 1000, "resourceActor": 1, "x": 0, "y": 0}),
        norm({"type": "cast", "sourceID": 1, "sourceInstance": 2, "abilityGameID": 7,
              "timestamp": 1000, "resourceActor": 1, "x": 5000, "y": 0}),
        norm({"type": "damage", "sourceID": 1, "sourceInstance": 1, "targetID": 2,
              "abilityGameID": 7, "amount": 10, "timestamp": 1200, "resourceActor": 2,
              "x": 100, "y": 0})]
    ok(wcl_strat.spell_placement(whelps)[7]["distBossHit"] == 1.0,
       "adds de meme nom : distance a SON lanceur (instance), pas a l'autre")
    no_actor = norm({"type": "damage", "sourceID": 1, "targetID": 2, "abilityGameID": 7,
                     "timestamp": 1000, "x": 300, "y": 400})
    ok(no_actor["posOf"] == "target" and no_actor["x"] == 3.0,
       "sans resourceActor : un degat porte la position de la cible")
    fatal = norm({"type": "death", "sourceID": -1, "targetID": 2, "killerID": 1,
                  "killingAbilityGameID": 9, "timestamp": 3000})
    hit = norm({"type": "damage", "sourceID": 3, "targetID": 2, "abilityGameID": 7,
                "amount": 5, "timestamp": 2500})
    actors[-1] = {"gameID": 0, "name": "Environment", "type": "NPC"}
    fall = norm({"type": "damage", "sourceID": -1, "targetID": 2, "abilityGameID": 3,
                 "amount": 900, "timestamp": 1500})
    ok(fall["sourceNpc"] is None and not wcl_strat.from_enemy(fall),
       "chute (Environment) : degat que le joueur s'inflige, pas un sort ennemi")
    ground = norm({"type": "damage", "sourceID": -1, "targetID": 2, "abilityGameID": 7,
                   "amount": 900, "timestamp": 1500})
    ok(wcl_strat.from_enemy(ground),
       "zone au sol attribuee a Environment : reste une mecanique ennemie")
    env_death = norm({"type": "death", "sourceID": -1, "targetID": 2, "killerID": 1,
                      "killingAbilityGameID": 9, "timestamp": 3000})
    ok(env_death["source"] == "Whelp", "mort de source -1 : tueur = killerID, pas Environment")
    lost = norm({"type": "death", "sourceID": -1, "targetID": 2, "killerID": 999,
                 "killerInstance": 3, "killingAbilityGameID": 9, "timestamp": 3000})
    ok(lost["source"] == "Environment" and lost["sourceInstance"] is None,
       "tueur inconnu : ni son instance accolee a Environment")
    death = wcl_strat.death_rows([hit, fatal])[0]
    ok(death["spell"] == "Firebolt" and death["source"] == "Whelp",
       "coup fatal du log : sort et tueur de ce coup, pas du dernier coup recu")
    ok(wcl_strat.spell_outcomes([], {}, []) == {} and wcl_strat.median_or_none([]) is None
       and wcl_strat.spell_placement([]) == {} and wcl_strat.death_rows([]) == [],
       "entrees vides : resultats vides, aucune division par zero")
    rows = wcl_strat.fight_rows([], {"W:1": {"kill": False, "duration": 90}}, [])
    ok(rows == [{"log": "W:1", "kill": False, "duration": 90, "deaths": 0, "damageTaken": 0,
                 "topKiller": None, "best": False}],
       "wipes seuls, sans mort : aucun meilleur kill, pas de tueur")
    only_wipe = wcl_strat.spell_outcomes([whelps[2]], {"L": {"kill": False}}, [])
    ok(only_wipe[7] == {"hitsPerKill": None, "hitsPerWipe": 1.0, "deaths": 0},
       "aucun kill : coups/kill vide, pas zero")
    # Roles et placement du raid, sur des evenements deja normalises.
    def ev(**kw):
        base = {"log": "P", "t": 0.0, "phase": None, "type": "damage", "spellId": 1,
                "spell": "Melee", "source": None, "sourceNpc": None, "sourceIsPlayer": False,
                "sourceInstance": None, "target": None, "targetNpc": None,
                "targetIsPlayer": False, "targetInstance": None, "amount": 100,
                "absorbed": None, "tick": False, "posOf": None, "x": None, "y": None,
                "facing": None, "hpPct": None}
        base.update(kw)
        return base

    def boss_hits(name, t):
        return ev(t=t, source="Boss", sourceNpc=50, target=name, targetIsPlayer=True)

    def at(name, t, x, y):
        return ev(t=t, type="cast", spellId=99, spell="X", source=name, sourceIsPlayer=True,
                  posOf="source", x=x, y=y)

    raid = []
    for second in range(0, 11):
        raid += [boss_hits("Tank", second),
                 ev(t=second, type="cast", spellId=5, spell="Swipe", source="Boss", sourceNpc=50,
                    posOf="source", x=0.0, y=0.0, facing=0.0),
                 at("Tank", second, 0.0, 5.0), at("Rogue", second, 0.0, -4.0),
                 at("Mage", second, 20.0, 0.0),
                 ev(t=second, type="cast", spellId=6, spell="Heal", source="Priest",
                    sourceIsPlayer=True, target="Tank", targetIsPlayer=True,
                    posOf="source", x=-20.0, y=0.0),
                 ev(t=second, type="cast", spellId=7, spell="Holy", source="Akama", sourceNpc=60,
                    posOf="source", x=50.0, y=50.0),
                 ev(t=second, type="cast", spellId=7, spell="Holy", source="Akama", sourceNpc=60,
                    posOf="source", x=50.0, y=50.0)]
    roles = wcl_strat.player_roles(raid)["P"]
    ok(roles == {"Tank": "tank", "Priest": "healer", "Rogue": "dps", "Mage": "dps"},
       "roles deduits : tank par la melee recue, soigneur par ses cibles")
    swarm = ["W%d" % i for i in range(8)]
    whelps = [ev(t=second, source="Whelp", sourceNpc=70, target=name, targetIsPlayer=True)
              for second in range(0, 9) for name in swarm]
    guard = [ev(t=second, source="Guard", sourceNpc=80, target="Priest", targetIsPlayer=True)
             for second in range(0, 6)]
    expected = {"Tank": "tank", "Priest": "healer", "Rogue": "dps", "Mage": "dps",
                **{name: "dps" for name in swarm}}
    ok(wcl_strat.player_roles(raid + whelps + guard)["P"]["Tank"] == "dps",
       "sans le boss du log, la melee des adds dilue le tank (cas corrige ci-dessous)")
    ok(wcl_strat.player_roles(raid + whelps + guard, {"P": {"name": "Boss"}})["P"] == expected,
       "tank : cible principale de la melee du boss, meme noye sous la melee des adds ; "
       "les victimes des adds gardent leur role")
    ok(wcl_strat.boss_of(raid, "P", "Rencontre") == ("Boss", None, True),
       "boss : l'ennemi qui frappe, jamais un allie ; suppose sans acteur au nom du combat")
    ok(wcl_strat.boss_of(raid, "P", "Boss") == ("Boss", None, False),
       "boss au nom du combat : repere certain")
    placed = wcl_strat.raid_placement(raid, "P", {"name": "Rencontre", "duration": 10}, roles)
    players = placed["players"]
    ok(placed["frame"] == "tank" and players["Tank"]["forward"] == 5.0,
       "repere du boss : l'avant pointe vers le tank principal")
    ok(players["Rogue"]["role"] == "melee" and players["Rogue"]["sector"] == {"back": 11},
       "DPS au contact derriere le boss : mele, secteur derriere")
    ok(players["Mage"]["role"] == "ranged" and players["Mage"]["sector"] == {"flank": 11}
       and players["Priest"]["role"] == "healer",
       "DPS a 20 m : distance, sur le flanc ; soigneur garde son role")
    ok(placed["groups"]["melee"]["back"] == 100 and placed["groups"]["tank"]["front"] == 100,
       "groupes : pourcentages par secteur")
    carte = placed["map"]
    row_of = lambda letter: next(i for i, line in enumerate(carte) if letter in line)
    col_of = lambda letter: carte[row_of(letter)].index(letter)
    ok(row_of("T") < row_of("B") < row_of("M"),
       "carte : tank au-dessus du boss (devant), mele en dessous (derriere)")
    # Tank au nord (0, 5), Mage a l'est (20, 0) : a droite du boss face au tank.
    ok(players["Mage"]["right"] > 0 and col_of("D") > col_of("B"),
       "carte : la droite du boss est a droite")
    no_tank = [dict(e, facing=math.pi / 2 if e["facing"] is not None else None) for e in raid
               if "Tank" not in (e["source"], e["target"]) and e["source"] != "Akama"]
    turned = wcl_strat.raid_placement(no_tank, "P", {"name": "Rencontre", "duration": 10},
                                      {"Rogue": "dps"})
    ok(turned["frame"] == "orientation" and turned["players"]["Rogue"]["sector"] == {"front": 11},
       "sans tank : l'avant vient de l'orientation (cos f, -sin f), f = pi/2 vers le sud")
    swap = sorted(raid + [boss_hits("Rogue", t) for t in (6, 7, 8, 9, 10)],
                  key=lambda e: e["t"])
    swapped = wcl_strat.raid_placement(swap, "P", {"name": "Rencontre", "duration": 10}, roles)
    ok(swapped["players"]["Rogue"]["sector"].get("front", 0) >= 4,
       "changement de tank : l'avant suit la derniere cible de la melee du boss")
    far = [dict(e, x=e["x"], y=60.0) if e["source"] == "Tank" and e["x"] is not None else e
           for e in raid]
    far_roles = dict(roles)
    far_placed = wcl_strat.raid_placement(far, "P", {"name": "Rencontre", "duration": 10}, far_roles)
    ok(far_placed["players"]["Mage"]["role"] == "ranged",
       "tank loin du boss : la portee de melee reste bornee (15 m)")
    blind = wcl_strat.player_roles([e for e in raid if e["type"] != "cast"] + [
        ev(spellId=5, spell="Swipe", source="Boss", sourceNpc=50, target="Rogue",
           targetIsPlayer=True)])["P"]
    ok(blind.get("Tank") == "tank" and set(blind.values()) == {"tank", "unknown"},
       "sans casts de joueurs : soigneur indistinct, role inconnu plutot que dps")
    ok(wcl_strat.raid_placement([], "P", {"name": "X", "duration": 5}, {}) == {},
       "sans positions : pas de placement")
    by_role = wcl_strat.roles_hit(raid, {"P": roles})
    ok(by_role[1] == {"tank": 11}, "coups par role : la melee du boss sur le tank")

    # Placement conseille : risque par zone, choix par role, consignes.
    ok(wcl_strat.zone_of(4, -4, 0) == ("0-8 m", "derriere")
       and wcl_strat.zone_of(20, 0, 20) == ("15-25 m", "droite")
       and wcl_strat.zone_of(20, 0, -20) == ("15-25 m", "gauche")
       and wcl_strat.zone_of(40, 40, 0) == ("35 m et +", "devant"),
       "zones : bande de distance et quart autour du boss")
    long_fight = []
    for second in range(0, 101):
        long_fight += [boss_hits("Tank", second),
                       ev(t=second, type="cast", spellId=5, spell="Swipe", source="Boss",
                          sourceNpc=50, posOf="source", x=0.0, y=0.0, facing=0.0),
                       at("Tank", second, 0.0, 5.0)]
        for i in range(3):
            long_fight += [at("Rogue%d" % i, second, 0.0, -4.0),
                           at("Mage%d" % i, second, 20.0, 0.0)]
            if i < 2:   # 2 chasseurs a gauche, 3 mages a droite : la droite est habituelle
                long_fight.append(at("Hunt%d" % i, second, -20.0, 0.0))
            # Les mages, a droite, prennent un sort de zone chaque seconde.
            long_fight.append(ev(t=second, spellId=70, spell="Fire", source="Boss", sourceNpc=50,
                                 target="Mage%d" % i, targetIsPlayer=True, amount=100,
                                 posOf="target", x=20.0, y=0.0))
    fight_info = {"L1": {"name": "Rencontre", "duration": 100, "kill": True}}
    long_fight = [dict(e, log="L1") for e in long_fight]
    zones = wcl_strat.zone_risk(long_fight, fight_info)
    ok(round(wcl_strat.risk_of(zones[("15-25 m", "droite")])) == 100
       and wcl_strat.risk_of(zones[("15-25 m", "gauche")]) == 0,
       "risque : degats recus par seconde passee dans la zone")
    ok(wcl_strat.risk_of(zones[("0-8 m", "devant")]) == 0,
       "la melee du boss sur son tank ne compte pas dans le risque")
    long_roles = {name: ("tank" if name == "Tank" else "dps")
                  for name in ["Tank", "Hunt0", "Hunt1"]
                  + ["%s%d" % (n, i) for n in ("Rogue", "Mage") for i in range(3)]}
    placed_long = wcl_strat.raid_placement(long_fight, "L1", fight_info["L1"], long_roles)
    advice = wcl_strat.placement_advice(long_fight, fight_info, placed_long, [])
    ranged = advice["roles"]["ranged"]
    ok(ranged["zone"] == ("15-25 m", "gauche") and ranged["risk"] == 0,
       "distance : la zone mesuree la moins chere")
    ok(ranged["current"] == ("15-25 m", "droite") and ranged["currentRisk"] == 100,
       "distance : place habituelle et son risque rapportes")
    ok(advice["roles"]["melee"]["zone"] == ("0-8 m", "derriere"),
       "mele : reste a sa portee, derriere le boss")
    ok(advice["roles"]["tank"]["zone"] == ("0-8 m", "devant"), "tank : devant, au contact")
    ignored = wcl_strat.zone_risk(long_fight, fight_info, ignored={70})
    ok(wcl_strat.risk_of(ignored[("15-25 m", "droite")]) == 0,
       "sort a cible lointaine ignore : hors du risque de zone")

    def scenario(fire=100, hunters=2, hunter_secs=101, rogue_hit=0):
        out = []
        for second in range(0, 101):
            out += [boss_hits("Tank", second),
                    ev(t=second, type="cast", spellId=5, spell="Swipe", source="Boss",
                       sourceNpc=50, posOf="source", x=0.0, y=0.0, facing=0.0),
                    at("Tank", second, 0.0, 5.0)]
            for i in range(3):
                out += [at("Rogue%d" % i, second, 0.0, -4.0), at("Mage%d" % i, second, 20.0, 0.0),
                        ev(t=second, spellId=70, spell="Fire", source="Boss", sourceNpc=50,
                           target="Mage%d" % i, targetIsPlayer=True, amount=fire,
                           posOf="target", x=20.0, y=0.0)]
                if rogue_hit:
                    out.append(ev(t=second, spellId=71, spell="Tail", source="Boss", sourceNpc=50,
                                  target="Rogue%d" % i, targetIsPlayer=True, amount=rogue_hit,
                                  posOf="target", x=0.0, y=-4.0))
            for i in range(hunters):
                if second < hunter_secs:
                    out.append(at("Hunt%d" % i, second, -20.0, 0.0))
        names = ["Tank"] + ["Rogue%d" % i for i in range(3)] + ["Mage%d" % i for i in range(3)] \
            + ["Hunt%d" % i for i in range(hunters)]
        out = [dict(e, log="L1") for e in out]
        roles_s = {n: "tank" if n == "Tank" else "dps" for n in names}
        placed_s = wcl_strat.raid_placement(out, "L1", fight_info["L1"], roles_s)
        return out, placed_s

    events_s, placed_s = scenario(fire=5)
    kept = wcl_strat.placement_advice(events_s, fight_info, placed_s, [])["roles"]["ranged"]
    ok(kept["zone"] == ("15-25 m", "droite"),
       "gain dans le bruit (5/s contre 0/s) : la place habituelle est gardee")
    events_s, placed_s = scenario(rogue_hit=50)
    melee_advice = wcl_strat.placement_advice(events_s, fight_info, placed_s, [])["roles"]["melee"]
    ok(melee_advice["zone"] == ("0-8 m", "derriere"),
       "mele : jamais devant le boss, meme si devant est moins cher")
    events_s, placed_s = scenario(hunters=1, hunter_secs=50)
    short = wcl_strat.placement_advice(events_s, fight_info, placed_s, [])["roles"]["ranged"]
    ok(short["zone"] == ("15-25 m", "droite"),
       "zone mesuree moins de 60 s-joueur : jamais conseillee")
    events_s, placed_s = scenario()
    far_row = {"spellId": 70, "spell": "Fire", "distBossHit": 20.0, "distBossOthers": 5.0,
               "placementSamples": 30, "playersHitPerLog": 3}
    far_advice = wcl_strat.placement_advice(events_s, fight_info, placed_s, [far_row])
    ok(any("vise les joueurs eloignes" in note["text"] and note["spellId"] == 70
           for note in far_advice["notes"])
       and far_advice["roles"]["ranged"]["zone"] == ("15-25 m", "droite"),
       "sort a cible lointaine : consigne de rotation, hors du risque de zone")
    lucky = wcl_strat.prudent_risk({"damage": 0, "exposure": 61}, 15.0)
    steady = wcl_strat.prudent_risk({"damage": 45000, "exposure": 3000}, 15.0)
    ok(12 < lucky < 15 and round(steady) == 15,
       "risque prudent : une minute a 0/s reste proche du taux moyen")

    def hit(t, name, spell_id, amount, x):
        return ev(t=t, spellId=spell_id, spell="S%d" % spell_id, source="Boss", sourceNpc=50,
                  target=name, targetIsPlayer=True, amount=amount, posOf="target", x=x, y=0.0)

    splash = []
    for t0 in (10, 20, 30):
        splash += [hit(t0, "A", 80, 500, 0.0), hit(t0, "B", 80, 500, 3.0),
                   hit(t0 + 2, "A", 81, 1000, 0.0), hit(t0 + 2, "C", 81, 1000, 5.0)]
    splash += [hit(40, "A", 80, 1000, 0.0), hit(50, "A", 80, 1000, 0.0)]
    # Le reste du raid, pour qu'un sort a deux cibles ne soit pas « tout le raid ».
    splash += [hit(60 + i * 2, "R%d" % i, 99, 10, 50.0 + i * 10) for i in range(6)]
    # Rebond degressif : coup plus faible a plusieurs, mais total qui grossit.
    for t0 in (110, 120, 130):
        splash += [hit(t0, "A", 82, 1000, 0.0), hit(t0, "B", 82, 700, 6.0),
                   hit(t0, "C", 82, 490, 12.0)]
    splash += [hit(140, "A", 82, 1000, 0.0), hit(150, "A", 82, 1000, 0.0)]
    rows = {row["spellId"]: row for row in wcl_strat.splash_rows(splash)}
    ok(82 in rows and not rows[82]["shared"],
       "rebond degressif : pas un degat partage (le total du cast grossit)")
    ok(rows[80]["shared"] and not rows[81]["shared"] and rows[81]["spacing"] == 7,
       "degat partage reconnu (coup plus faible a plusieurs) ; eclaboussure : ecart a tenir")

    # Zone autour de la cible : centre = touche le plus central, rayon mesure.
    around = []
    for t0 in (10, 20, 30, 40):
        around += [hit(t0, "A", 83, 900, 0.0), hit(t0, "B", 83, 900, 9.0)]
    around += [hit(5, "R%d" % i, 99, 10, 100.0 + i * 30) for i in range(6)]
    radius = wcl_strat.target_radius(around, {83})
    ok(radius.get(83, {}).get("radius") == 9.0 and radius[83]["spacing"] == 11
       and radius[83]["extraPerCast"] == 1,
       "rayon autour de la cible : distance au touche central, ecart = rayon + 2 m")
    wide = [hit(t0, "A", 84, 900, 0.0) for t0 in (10, 20, 30)] \
        + [hit(t0, "B", 84, 900, 30.0) for t0 in (10, 20, 30)] + around
    ok(84 not in wcl_strat.target_radius(wide, {84}),
       "touches a 30 m : pas un rayon autour d'une cible")
    # Phases deduites : un sort a recharge vu a sa premiere echeance reste au
    # pull ; un sort qui n'apparait que tard ouvre une phase a la vie du boss.
    plan_rows = [
        {"spell": "Frappe", "onsetHp": 99.0, "onsetT": 2.0, "interval": 10.0, "firstCast": 2.0},
        {"spell": "Souffle", "onsetHp": 85.0, "onsetT": 25.0, "interval": 24.0, "firstCast": 25.0},
        {"spell": "Boule", "onsetHp": 65.0, "onsetT": 80.0, "interval": 3.0, "firstCast": 80.0},
        {"spell": "Flamme", "onsetHp": 61.0, "onsetT": 95.0, "interval": None, "firstCast": 95.0},
        {"spell": "Sol", "onsetHp": 40.0, "onsetT": 150.0, "interval": None, "firstCast": None},
        {"spell": "Fin", "onsetHp": 30.0, "onsetT": 200.0, "interval": None, "firstCast": 200.0},
    ]
    phases = [(start, [row["spell"] for row in rows])
              for start, rows in wcl_strat.phase_groups(plan_rows)]
    ok(phases == [(None, ["Frappe", "Souffle"]), (65.0, ["Boule", "Flamme", "Sol"]),
                  (30.0, ["Fin"])],
       "phases : debut tardif d'un sort caste seulement, seuils a moins de 8 % fusionnes")
    zero = [{"spell": "A", "onsetHp": None, "onsetT": None, "firstCast": None},
            {"spell": "B", "onsetHp": 50.0, "onsetT": 90.0, "interval": None, "firstCast": 90.0},
            {"spell": "Z", "onsetHp": 0.0, "onsetT": 200.0, "interval": None, "firstCast": 200.0}]
    ok([(start, [row["spell"] for row in rows]) for start, rows in wcl_strat.phase_groups(zero)]
       == [(None, ["A"]), (50.0, ["B"]), (0.0, ["Z"])],
       "phase a 0 % : rangee en dernier, jamais fusionnee a une phase plus haute")
    life = [ev(t=t, source="Ash", sourceNpc=50, target="Rogue", targetIsPlayer=True,
               posOf="source", x=0.0, y=0.0, hpPct=hp, spellId=1)
            for t, hp in ((0, 100.0), (50, 70.0), (100, 40.0))]
    life.append(ev(t=60, type="cast", spellId=77, spell="Boule", source="Ash", sourceNpc=50,
                   posOf="source", x=0.0, y=0.0, hpPct=None))
    life.append(ev(t=101, type="cast", spellId=77, spell="Boule", source="Ash", sourceNpc=50))
    onsets = wcl_strat.spell_onsets(life, {"P": {"name": "Ash", "duration": 100}})
    ok(onsets[77] == {"onsetHp": 70.0, "endHp": None, "onsetT": 60.0},
       "vie du boss au premier usage ; sort utilise jusqu'a la fin : pas d'arret")
    stopped = wcl_strat.spell_onsets(life, {"P": {"name": "Ash", "duration": 200}})
    ok(stopped[77]["endHp"] == 40.0, "plus rien 99 s apres le dernier usage : arret a 40 %")
    ok(wcl_strat.spell_onsets(life, {"P": {"name": "Autre", "duration": 100}}) == {},
       "repere suppose (aucun acteur au nom du combat) : pas de phase deduite")
    wipe = [dict(event, log="W") for event in life if event["t"] <= 60]
    wipe.append(dict(life[-2], log="W", t=40))
    mixed = wcl_strat.spell_onsets(life + wipe, {"P": {"name": "Ash", "duration": 100,
                                                       "kill": True},
                                                 "W": {"name": "Ash", "duration": 200}})
    ok(mixed[77]["endHp"] is None,
       "arret vu dans un wipe seulement : le kill fait foi, pas d'arret")
    single = [event for event in life if event["t"] != 101]
    ok(wcl_strat.spell_onsets(single, {"P": {"name": "Ash", "duration": 200}})[77]["endHp"]
       is None, "sort utilise une fois : pas d'arret annonce")
    effects = [
        {"spell": "A", "onsetHp": 99.0, "onsetT": 1.0, "interval": 5.0, "firstCast": 1.0},
        {"spell": "P2", "onsetHp": 65.0, "onsetT": 80.0, "interval": 3.0, "firstCast": 80.0},
        {"spell": "Add", "onsetHp": 64.0, "onsetT": 82.0, "firstCast": None},
        {"spell": "Tot", "onsetHp": 95.0, "onsetT": 10.0, "firstCast": None},
    ]
    ok([(start, [row["spell"] for row in rows])
        for start, rows in wcl_strat.phase_groups(effects)]
       == [(None, ["A", "Tot"]), (65.0, ["P2", "Add"])],
       "effet sans cast vu tard : range dans la phase ou il apparait, sans en ouvrir")
    above = effects + [{"spell": "Tot2", "onsetHp": 70.0, "onsetT": 60.0, "firstCast": None}]
    ok([row["spell"] for row in wcl_strat.phase_groups(above)[0][1]] == ["A", "Tot", "Tot2"],
       "effet apparu au-dessus du seuil d'une phase : pas encore dans cette phase")
    family = [
        {"spell": "Aura: Feu", "onsetHp": 90.0, "onsetT": 15.0, "interval": None, "firstCast": 15.0},
        {"spell": "Aura: Givre", "onsetHp": 70.0, "onsetT": 40.0, "interval": None,
         "firstCast": 40.0},
        {"spell": "Aura: Ombre", "onsetHp": 50.0, "onsetT": 60.0, "interval": None,
         "firstCast": 60.0},
        {"spell": "Prison", "onsetHp": 30.0, "onsetT": 200.0, "interval": None, "firstCast": 200.0},
    ]
    ok([(start, [row["spell"] for row in rows])
        for start, rows in wcl_strat.phase_groups(family)]
       == [(None, ["Aura: Feu", "Aura: Givre", "Aura: Ombre"]), (30.0, ["Prison"])],
       "rotation d'une meme famille de sorts : pas de phase ; sort unique tardif : une phase")
    # Recharge sur les casts seuls : l'incantation (1,5 s) ne devient pas l'ecart.
    slow = list(life[:3])
    for t0 in (10, 130, 250):
        slow += [ev(t=t0, type="begincast", spellId=78, spell="Ame", source="Ash", sourceNpc=50),
                 ev(t=t0 + 1.5, type="cast", spellId=78, spell="Ame", source="Ash", sourceNpc=50),
                 ev(t=t0 + 1.5, spellId=78, spell="Ame", source="Ash", sourceNpc=50,
                    target="Tank", targetIsPlayer=True)]
    slow.sort(key=lambda event: event["t"])
    ok(wcl_strat.spell_onsets(slow, {"P": {"name": "Ash", "duration": 300}})[78]["endHp"] is None,
       "sort lent coupe par la mort du boss : recharge de 120 s, pas d'arret annonce")
    trail = [hit(t0 * 2, "P%d" % t0, 85, 100, 0.0) for t0 in range(10)] \
        + [hit(50, "P%d" % i, 86, 100, 0.0) for i in range(10)]
    shares = wcl_strat.hit_share(trail)
    ok(shares[85] == 0.1 and shares[86] == 1.0,
       "part du raid par cast : trainee joueur par joueur contre aura simultanee")
    plan = wcl_report.plan_lines(
        [{"spellId": 77, "spell": "Boule", "damagePerLog": 3000, "hitsPerLog": 2.0,
          "playersHitPerLog": 2.0, "firstCast": 60.0, "interval": 3.0, "deaths": 1,
          "badges": ["mortel"], "onsetHp": 70.0, "endHp": 40.0, "onsetT": 60.0}],
        {"fights": [{"kill": True}], "deaths": [{"spell": "Boule", "spellId": 77}],
         "advice": {"roles": {}, "notes": [{"spellId": 77, "text": "Boule : s'ecarter de 7 m."}]}},
        "##")
    text = "\n".join(plan)
    ok("A partir de ~70 % de vie du boss (vers 60 s)" in text
       and "**Boule** [mortel] : 1500 par coup" in text and "s'arrete vers 40 %" in text
       and "Parade : s'ecarter de 7 m." in text and "a completer a la main" in text,
       "strat : phase, badge, chiffres, parade, et ce qui reste hors logs")

    bundle = Path(tmp) / "raid"
    bundle = Path(tmp) / "raid"
    code, out, err = run(wcl_report.main, common + ["--report", "ABC", "--positions",
                                                    "--bundle", str(bundle)])
    ok(code == 0 and {p.name for p in bundle.iterdir()} == {"rapport.md", "rapport.json",
                                                             "evenements.jsonl"},
       "--bundle : rapport.md, rapport.json, evenements.jsonl")

    print()
    print("rapport entier : --report CODE")
    ok(wcl_api.parse_report_arg("ABC") == ("ABC", None), "CODE seul : tous les combats")
    for bad in ("ABC:", "ABC:x", ":3"):
        try:
            wcl_api.parse_report_arg(bad)
            ok(False, "format refuse : %r" % bad)
        except wcl_api.WCLError:
            ok(True, "format refuse : %r" % bad)
    code, out, err = run(wcl_report.main, common + ["--report", "ABC", "--format", "json"])
    bosses = json.loads(out)["bosses"] if code == 0 else []
    ok([b["title"] for b in bosses] == ["Onyxia", "Ragnaros"]
       and [list(b["fights"]) for b in bosses] == [["ABC:3"], ["ABC:5"]],
       "raid entier : une section par boss, trash exclu")
    code, out, err = run(wcl_report.main, common + ["--report", "ABC"])
    ok("# Rapport du raid — 2 boss" in out and "## Ragnaros" in out, "markdown : titre de raid, section par boss")
    code, out, err = run(wcl_report.main, common + ["--report", "ABC", "--format", "csv"])
    ok(out.splitlines()[0].endswith(",boss") and any(l.endswith(",Ragnaros") for l in out.splitlines()),
       "CSV : colonne boss")
    code, out, err = run(wcl_report.main, common + ["--report", "ABC", "--kills-only", "--format", "json"])
    ok([list(b["fights"]) for b in json.loads(out)["bosses"]] == [["ABC:3"]], "--kills-only : wipes exclus")
    code, out, err = run(wcl_report.main, common + ["--report", "ABC", "--encounter", "672",
                                                    "--format", "json"])
    ok([b["title"] for b in json.loads(out)["bosses"]] == ["Ragnaros"], "--encounter filtre le rapport")
    code, out, err = run(wcl_report.main, common + ["--report", "ABC", "--encounter", "999"])
    ok(code == 2 and "aucun combat de boss" in err and "wcl_ingest.py --list-fights" in err,
       "rencontre absente du rapport : refus explicite")
    code, out, err = run(wcl_report.main, common + ["--report", "ABC", "--report", "ABC:3",
                                                    "--report", "ABC", "--format", "json"])
    flame = {r["spellId"]: r for r in json.loads(out)["bosses"][0]["spells"]}[FLAME]
    ok(flame["castsPerLog"] == 4.0 and flame["damagePerLog"] == 5500,
       "meme combat passe deux fois : compte une seule fois")
    code, out, err = run(wcl_report.main, common + ["--report", "ZZZ", "--report", "ABC",
                                                    "--format", "json"])
    ok(code == 0 and "ZZZ ignore" in err and len(json.loads(out)["bosses"]) == 2,
       "un rapport en echec : signale, les autres continuent")
    code, out, err = run(wcl_report.main, common + ["--report", "ZZZ"])
    ok(code == 2 and "aucun combat retenu" in err, "tous les rapports en echec : refus")
    code, out, err = run(wcl_ingest.main, common + [
        "--report", "ABC", "--npc-id", str(BOSS), "--flavor", "vanilla", "--raid", "R",
        "--boss", "B", "--no-phases", "--dry-run"])
    ok(code == 2 and "--encounter" in err, "wcl_ingest : rapport entier sans --encounter refuse")
    code, out, err = run(wcl_ingest.main, common + [
        "--report", "ABC", "--encounter", "1084", "--npc-id", str(BOSS), "--min-reports", "1",
        "--flavor", "vanilla", "--raid", "R", "--boss", "B", "--no-phases", "--dry-run"])
    ok(code == 0 and "analyse de 1 log(s)" in out and "Rencontre WCL : Onyxia" in out,
       "wcl_ingest : --report CODE --encounter = ce boss, nomme")

    def no_connect(args):
        raise AssertionError("connexion")
    saved_connect = wcl_ingest.connect
    wcl_ingest.connect = no_connect
    try:
        code, out, err = run(wcl_ingest.main, ["--report", "ABC:x", "--npc-id", "1", "--flavor",
                                               "vanilla", "--raid", "R", "--boss", "B", "--dry-run"])
    finally:
        wcl_ingest.connect = saved_connect
    ok(code == 2 and "CODE:FIGHT" in err, "format invalide refuse avant toute connexion")
    code, out, err = run(wcl_alerts.main, common + [
        "--report", "ABC", "--flavor", "vanilla", "--raid", "R", "--mode", "zones", "--dry-run",
        "--min-reports", "1"])
    ok(code == 0 and "analyse de 2 log(s)" in out, "wcl_alerts : rapport entier, tous les boss")

    code, out, err = run(wcl_report.main, common + ["--report", "ZZZ:9"])
    ok(code == 1 and "--offline" in err, "log absent du cache : echec du log, cause nommee")

    code, out, err = run(wcl_alerts.main, common + [
        "--report", "ABC:3", "--flavor", "vanilla", "--raid", "R", "--mode", "zones",
        "--dry-run", "--min-reports", "1", "-v"])
    ok(code == 0 and "17086" in out, "wcl_alerts --offline : succes, sorts lus depuis le cache")
    wcl_api.use_cache(None)
    wcl_api.use_site(wcl_api.DEFAULT_SITE)

# ----------------------------------------------------------------------------
print()
print("validateur de data")

errors, warnings = validate_data.validate(sorted(validate_data.DATA_ROOT.rglob("*.lua")))
ok(not errors, "data du depot : aucune erreur (%s)" % "; ".join(errors[:3]))

with tempfile.TemporaryDirectory() as tmp:
    bad = Path(tmp) / "Bad.lua"
    bad.write_text("""local _, ns = ...
ns.BossTimerData[1] = {
    name = "X", couleur = 1,
    phases = { { name = "A" }, { name = "B", trigger = "HEALTH", threshold = 65 } },
    timers = {
        { trigger = "PULL", spellId = 5 },
        { trigger = "PULL", time = 10, spellId = 6, phase = 3, repeatInterval = 0 },
        { trigger = "CAST" },
        { trigger = "PHASE", time = 4 },
        { trigger = "BOUM" },
        { trigger = "PULL", time = 10, spellId = 6, phase = 3, repeatInterval = 0 },
    },
}
ns.BossTimerData[1] = { timers = { { trigger = "PULL", time = 1 } } }
ns.BossTimerEncounter[77] = 2
""", encoding="utf-8")
    errors, warnings = validate_data.validate([bad])
    text = "\n".join(errors)
    for needle, label in (("PULL sans `time`", "PULL sans time"),
                          ("threshold", "seuil hors de 0..1"),
                          ("phase 3 inexistante", "phase inexistante"),
                          ("repeatInterval", "repeatInterval nul"),
                          ("CAST sans `spellId`", "CAST sans spellId"),
                          ("PHASE sans `phase`", "PHASE sans phase"),
                          ("'BOUM'", "trigger inconnu"),
                          ("deja defini", "npcId en double"),
                          ("npcId 2, non defini", "encounter vers un npcId absent")):
        ok(needle in text, "erreur detectee : %s" % label)
    ok(any("couleur" in w for w in warnings) and any("double" in w for w in warnings),
       "avertissements : champ inconnu, timer en double")
    code, out, err = run(validate_data.main, [str(bad)])
    ok(code == 1, "code de sortie 1 sur erreur")
    saved_root = validate_data.DATA_ROOT
    validate_data.DATA_ROOT = Path(tmp) / "vide"
    try:
        code, out, err = run(validate_data.main, [])
    finally:
        validate_data.DATA_ROOT = saved_root
    ok(code == 1 and "aucune data" in err, "aucune data trouvee : echec, pas un faux vert")

# --positions-lite : positions demandees, casts des joueurs jamais telecharges.
saved = (wcl_report.fetch_events, wcl_report.iter_fights)
requested = []
wcl_report.fetch_events = lambda token, code, fight, start, end, data_type, hostility="Enemies", **k: \
    requested.append((data_type, hostility, k.get("include_resources", False))) or []
wcl_report.iter_fights = lambda token, reports, fetch: iter(fetch("c", 1, 0, 1000) and [])
try:
    wcl_report.collect("t", [("c", 1)], False, True, player_casts=False)
    ok(("Casts", "Friendlies", True) not in requested and ("Casts", "Enemies", True) in requested,
       "positions-lite : positions sur les casts ennemis, aucun cast joueur")
    requested.clear()
    wcl_report.collect("t", [("c", 1)], False, True)
    ok(("Casts", "Friendlies", True) in requested, "positions : casts joueurs demandes")
finally:
    wcl_report.fetch_events, wcl_report.iter_fights = saved

print()
print(f"{passed} ok, {failed} echec(s)")
sys.exit(1 if failed else 0)
