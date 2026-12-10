#!/usr/bin/env python3
"""Tests de la fenetre temporelle des requetes `events`, sans reseau.

Pourquoi ce test existe : la requete envoyait `startTime` sans `endTime`. WCL
accepte, ne signale rien, et rend ZERO evenement. Cote appelant, c'est
indiscernable d'un combat ou personne n'a caste — le message d'erreur accusait
donc le npcId, et l'ingestion n'a jamais rien produit. Un echec muet qui designe
une fausse cause coute bien plus cher qu'une erreur franche.

On verifie donc que les deux bornes partent, sur tous les chemins, et que la
pagination ne perd pas la borne de fin en cours de route.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools" / "wcl-ingest"))
sys.path.insert(0, str(ROOT / "tools" / "wa-extract"))

import wcl_api  # noqa: E402
import wcl_ingest  # noqa: E402

passed = failed = 0


def ok(condition, label):
    global passed, failed
    if condition:
        passed += 1
        print(f"  ok   {label}")
    else:
        failed += 1
        print(f"  FAIL {label}")


print("la requete declare les deux bornes")

ok("$start: Float" in wcl_api.EVENTS_QUERY, "startTime declare")
ok("$end: Float" in wcl_api.EVENTS_QUERY, "endTime declare")
ok("startTime: $start" in wcl_api.EVENTS_QUERY, "startTime transmis")
ok("endTime: $end" in wcl_api.EVENTS_QUERY, "endTime transmis")

print()
print("les deux bornes arrivent jusqu'a l'API")

calls = []


def fake_graphql(token, query, variables):
    calls.append(dict(variables))
    # Deux pages, pour verifier que la borne de fin survit a la pagination.
    if len(calls) == 1:
        return {"reportData": {"report": {"events": {"data": [{"n": 1}],
                                                     "nextPageTimestamp": 500.0}}}}
    return {"reportData": {"report": {"events": {"data": [{"n": 2}],
                                                 "nextPageTimestamp": None}}}}


saved = wcl_api.graphql
wcl_api.graphql = fake_graphql
try:
    events = wcl_api.fetch_events("tok", "CODE", 1, 100.0, 900.0, "Casts", "Enemies")
    ok(len(events) == 2, "les pages sont concatenees")
    ok(all(call["end"] == 900.0 for call in calls),
       "endTime identique sur toutes les pages (la pagination ne deplace que le debut)")
    ok([call["start"] for call in calls] == [100.0, 500.0],
       "startTime avance au curseur de page")

    calls.clear()
    wcl_ingest.fetch_casts("tok", "CODE", 1, 10.0, 20.0)
    ok(calls and calls[0]["start"] == 10.0 and calls[0]["end"] == 20.0,
       "fetch_casts transmet les deux bornes")

    calls.clear()
    wcl_ingest.fetch_boss_damage("tok", "CODE", 1, 10.0, 20.0, [])
    ok(calls and calls[0]["start"] == 10.0 and calls[0]["end"] == 20.0,
       "fetch_boss_damage transmet les deux bornes")
finally:
    wcl_api.graphql = saved

print()
print("courbe de vie : ressources demandees, cible seulement")

ok("includeResources: %(resources)s" in wcl_api.EVENTS_QUERY, "includeResources dans la requete")
queries = []


def capture_graphql(token, query, variables):
    queries.append(query)
    return {"reportData": {"report": {"events": {"data": [], "nextPageTimestamp": None}}}}


wcl_api.graphql = capture_graphql
try:
    wcl_ingest.fetch_boss_damage("tok", "CODE", 1, 10.0, 20.0, [7])
    ok(queries and "includeResources: true" in queries[0], "degats du boss : ressources demandees")
    queries.clear()
    wcl_ingest.fetch_casts("tok", "CODE", 1, 10.0, 20.0)
    # Meme requete que wcl_report : l'ingestion relit son cache sans payer.
    ok(queries and "includeResources: true" in queries[0], "casts : requete partagee avec wcl_report")
finally:
    wcl_api.graphql = saved

import wcl_phases  # noqa: E402

actors = {7: {"gameID": 10184}}
events = [
    {"timestamp": 1000, "targetID": 7, "resourceActor": 1, "hitPoints": 10, "maxHitPoints": 100},
    {"timestamp": 2000, "targetID": 7, "resourceActor": 2, "hitPoints": 80, "maxHitPoints": 100},
    {"timestamp": 3000, "targetID": 7, "hitPoints": 70, "maxHitPoints": 100},
]
curve = wcl_phases.health_curve(events, actors, 10184, 0)
ok(curve == [(2.0, 0.8), (3.0, 0.7)], "ressources de la source (un joueur) ignorees")

print()
print("reponses mal formees : WCLError, jamais KeyError ni TypeError")


def raises(fn, label):
    try:
        fn()
    except wcl_api.WCLError:
        ok(True, label)
        return
    except Exception as exc:  # noqa: BLE001 - c'est justement ce qu'on verifie
        ok(False, "%s (leve %s)" % (label, type(exc).__name__))
        return
    ok(False, label)


wcl_api.graphql = lambda *a, **k: {"reportData": {"report": None}}
try:
    raises(lambda: wcl_api.fetch_fight("tok", "CODE", 1), "fetch_fight : rapport absent du site")
    raises(lambda: wcl_api.fetch_events("tok", "CODE", 1, 0.0, 1.0, "Casts"),
           "fetch_events : rapport absent du site")
    wcl_api.graphql = lambda *a, **k: {"reportData": None}
    ok(wcl_api.fetch_phase_transitions("tok", "CODE", 1) == ([], {}),
       "fetch_phase_transitions : reportData null sans exception")
finally:
    wcl_api.graphql = saved

raises(lambda: wcl_api._require_token({}), "reponse OAuth sans access_token")
ok(wcl_api._require_token({"access_token": "x"}) == "x", "jeton present : rendu")

print()
print("rendu Lua et chemins")

ok(wcl_ingest.ordered_keys({1: "a", "x": 1, 2: "b"}, []) == [1, 2, "x"],
   "cles mixtes int/str triees sans TypeError")


class Args:
    out = None
    flavor = "vanilla"
    raid = "Blasted Lands"
    boss = "Lord Kazzak"


ok(wcl_ingest.resolve_out(Args()).name == "Lord_Kazzak.lua"
   and wcl_ingest.resolve_out(Args()).parent.name == "Blasted_Lands",
   "espaces -> _ : le fichier livre est fusionne, pas double")

import tempfile  # noqa: E402

import wcl_alerts  # noqa: E402

with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp) / "Raid.lua"
    path.write_text("-- titre\nlocal _, ns = ...\nns.InterruptableData[1] = true -- a\n",
                    encoding="utf-8")
    ok(wcl_alerts.read_existing(path, "InterruptableData") == {1: "a"}, "fichier genere relu")
    path.write_text("local _, ns = ...\nns.InterruptableData[1] = true\n"
                    "local d = ns.InterruptableData; d[2] = true\n", encoding="utf-8")
    raises(lambda: wcl_alerts.read_existing(path, "InterruptableData"),
           "ligne ecrite a la main non reconnue : reecriture refusee")

print()
print("mauvais site et reponses vides")

import contextlib  # noqa: E402
import io  # noqa: E402

wcl_api.graphql = lambda *a, **k: {"reportData": {"report": None}}
saved_connect = wcl_ingest.connect
wcl_ingest.connect = lambda args: "tok"
try:
    err = io.StringIO()
    with contextlib.redirect_stderr(err), contextlib.redirect_stdout(io.StringIO()):
        code = wcl_ingest.main(["--list-fights", "ABC"])
    ok(code == 2 and "--site" in err.getvalue(), "--list-fights sur le mauvais site : oriente vers --site")
    wcl_api.graphql = lambda *a, **k: {"worldData": None}
    raises(lambda: wcl_api.discover_reports("tok", 1084, 5, None), "worldData nul : WCLError")
finally:
    wcl_ingest.connect = saved_connect
    wcl_api.graphql = saved

attempts = []


def failing_filtered(token, query, variables):
    attempts.append(variables.get("filter"))
    if variables.get("filter"):
        raise wcl_api.WCLError("filtre refuse")
    return {"reportData": {"report": {"events": {"data": [], "nextPageTimestamp": None}}}}


wcl_api.graphql = failing_filtered
try:
    with contextlib.redirect_stderr(io.StringIO()):
        wcl_ingest.fetch_boss_damage("tok", "CODE", 1, 0.0, 1.0, [7])
    ok(attempts == ["target.id = 7", None], "filtre en echec : repli non filtre, signale")
    attempts.clear()

    def always_fail(token, query, variables):
        attempts.append(variables.get("filter"))
        raise wcl_api.WCLError("panne")
    wcl_api.graphql = always_fail
    raises(lambda: wcl_ingest.fetch_boss_damage("tok", "CODE", 1, 0.0, 1.0, []),
           "sans filtre : l'erreur remonte")
    ok(attempts == [None], "sans filtre : un seul essai, pas de repli identique")
finally:
    wcl_api.graphql = saved


class AlertArgs:
    out = None
    flavor = "vanilla"
    raid = "Blasted Lands"


ok(wcl_alerts.output_path("interrupts", AlertArgs()).name == "Blasted_Lands.lua",
   "alertes : espaces -> _ dans le nom de raid")

with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp) / "Raid.lua"
    path.write_text("n'importe quoi\n", encoding="utf-8")
    called = []
    saved_connect_alerts = wcl_alerts.connect
    wcl_alerts.connect = lambda args: called.append(1) or "tok"
    try:
        with contextlib.redirect_stderr(io.StringIO()):
            code = wcl_alerts.main(["--flavor", "vanilla", "--raid", "R", "--mode", "interrupts",
                                    "--out", str(path), "--report", "ABC:1"])
    finally:
        wcl_alerts.connect = saved_connect_alerts
    ok(code == 2 and not called, "fichier non fusionnable : refus avant toute requete")
    path.write_bytes(b"\xff\xfe\x00bad")
    raises(lambda: wcl_alerts.read_existing(path, "InterruptableData"),
           "fichier mal encode : WCLError, pas de trace")

print()
print(f"{passed} ok, {failed} echec(s)")
sys.exit(1 if failed else 0)
