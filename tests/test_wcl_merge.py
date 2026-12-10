#!/usr/bin/env python3
"""Tests de la fusion a la regeneration, sans reseau.

Ce qui merite d'etre teste ici, c'est la NON-DESTRUCTION. Un fichier de data
n'est pas qu'un releve : les phases, les seuils de vie, les libelles s'ecrivent
a la main et ne se mesurent pas. Si une regeneration les efface, editer un
fichier devient jetable et un boss a phases n'est plus jamais regenerable —
c'est-a-dire que l'ingestion en masse s'arrete au premier boss non trivial.

Le scenario rejoue un passage d'ingestion sur l'Onyxia du depot :
  * le tableau `phases`         -> conserve tel quel (mecanique, pas mesure) ;
  * un timer PULL               -> time / repeatInterval reecrits ;
  * un timer PHASE du meme sort -> garde son `time`, ne recoit que la cadence ;
  * un timer CAST / AURA        -> conserve, sans `time` parasite ;
  * un sort inedit              -> ajoute a la fin.
"""

import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools" / "wcl-ingest"))
sys.path.insert(0, str(ROOT / "tools" / "wa-extract"))

import lua_table  # noqa: E402
import wcl_api  # noqa: E402
import wcl_ingest as wi  # noqa: E402

passed = failed = 0


def ok(condition, label):
    global passed, failed
    if condition:
        passed += 1
        print(f"  ok   {label}")
    else:
        failed += 1
        print(f"  FAIL {label}")


def equal(actual, expected, label):
    ok(actual == expected, f"{label} (attendu {expected!r}, obtenu {actual!r})")


def suite(name):
    print(f"\n== {name}")


# Onyxia Classic (phases manuelles) : la data du depot porte les mesures Forever.
ONYXIA = ROOT / "tests" / "fixtures" / "Onyxia_classic.lua"
NPC_ID = 10184


def row(spell_id, time, interval=None, variable=False, samples=6):
    return {
        "spellId": spell_id, "time": time, "timeStdev": 0.5,
        "repeatInterval": interval, "intervalStdev": 0.5,
        "samples": samples, "variable": variable,
    }


def args_for(**overrides):
    argv = ["--npc-id", str(NPC_ID), "--flavor", "vanilla", "--kind", "raid",
            "--raid", "Onyxias_Lair", "--boss", "Onyxia", "--encounter", "1084"]
    for key, value in overrides.items():
        argv += ["--" + key.replace("_", "-"), str(value)]
    return wi.parse_args(argv)


# ----------------------------------------------------------------------------
suite("Relecture d'un fichier existant")

existing = wi.read_existing(ONYXIA, NPC_ID)
ok(existing is not None, "le fichier de data du depot est relu")
phases = wi.lua_array(existing["phases"])
equal(len(phases), 3, "le tableau `phases` est relu")
equal(phases[1]["threshold"], 0.65, "le trigger d'une phase est relu")
old_timers = wi.lua_array(existing["timers"])
equal(len(old_timers), 5, "les 5 timers sont relus dans l'ordre")
equal(old_timers[0]["trigger"], "PULL", "le premier timer est relu")

equal(wi.read_existing(ROOT / "n-existe-pas.lua", NPC_ID), None,
      "fichier absent : rien a fusionner")
equal(wi.read_existing(ONYXIA, 999999), None,
      "npcId absent du fichier : rien a fusionner")

# Un fichier illisible ne doit surtout pas etre traite comme vide : c'est le
# chemin par lequel on ecraserait des phases ecrites a la main.
broken = ROOT / "tests" / "_tmp_broken.lua"
broken.write_text("ns.BossTimerData[%d] = { timers = { { trigger = " % NPC_ID, encoding="utf-8")
try:
    wi.read_existing(broken, NPC_ID)
    ok(False, "un fichier tronque doit lever, pas retourner None")
except lua_table.LuaSyntaxError:
    ok(True, "fichier illisible : erreur remontee, pas d'ecrasement silencieux")
finally:
    broken.unlink()


# ----------------------------------------------------------------------------
suite("Fusion")

rows = [
    row(17086, 10.4, interval=22.0),            # Flame Breath, remesure
    row(21000, 5.0, variable=True),             # sort inedit
]
merged = wi.merge_timers(old_timers, rows)

equal(len(merged), 6, "5 timers existants + 1 sort inedit")
equal([t.get("spellId") for t, _ in merged][:5],
      [t.get("spellId") for t in old_timers],
      "l'ordre du fichier existant est conserve")
equal(merged[5][0]["spellId"], 21000, "le sort inedit arrive a la fin")

# Flame Breath porte DEUX timers : un PULL en phase 1, un PHASE en phase 3. La
# mesure est un delta depuis le pull, donc elle n'a le droit d'atterrir que dans
# le premier. Sans cette distinction, la mesure de la P1 ecraserait la P3.
flame = [t for t, _ in merged if t.get("spellId") == 17086]
equal(len(flame), 2, "les deux timers du meme sort sont retrouves")
pull = next(t for t in flame if t["trigger"] == "PULL")
phase = next(t for t in flame if t["trigger"] == "PHASE")

equal(pull["time"], 10.4, "timer PULL : `time` est remesure")
equal(pull["repeatInterval"], 22.0, "timer PULL : la cadence est remesuree")
ok("provisional" not in pull, "timer PULL mesure : il n'est plus provisoire")
ok("variable" not in pull, "`variable` retombe quand la mesure est stable")
equal(pull["warnBefore"], 3, "`warnBefore` survit a la regeneration")
equal(pull["name"], "Flame Breath", "le libelle survit a la regeneration")

equal(phase["time"], 10, "timer PHASE : son `time` ecrit a la main est intact")
equal(phase["repeatInterval"], 22.0, "timer PHASE : la cadence, elle, est mesurable")
equal(phase["provisional"], True, "timer PHASE : toujours provisoire, rien ne l'a mesure")
equal(phase["phase"], 3, "sa phase survit")

volley = next(t for t, _ in merged if t.get("spellId") == 18435)
equal(volley["trigger"], "CAST", "un trigger CAST survit")
equal(volley["phase"], 2, "sa phase survit")
ok("time" not in volley, "et il ne recoit pas de `time` parasite")

deep = next(t for t, _ in merged if t.get("trigger") == "AURA")
equal(deep["on"], "player", "`on` survit a la regeneration")
equal(deep["testTime"], 34, "`testTime` survit a la regeneration")

cast_deep = next(t for t, _ in merged
                 if t.get("spellId") == 18431 and t.get("trigger") == "CAST")
equal(cast_deep["announce"], "DEEP BREATH", "`announce` survit a la regeneration")
equal(cast_deep["flash"], True, "`flash` survit a la regeneration")
equal(cast_deep["castStart"], True, "`castStart` survit a la regeneration")

# Le meme sort, mais bascule en CAST : le delai depuis le pull devient du bruit
# et doit disparaitre plutot que de rester en place, perime.
switched = dict(old_timers[0])
switched["trigger"] = "CAST"
merged_switched = wi.merge_timer(switched, rows[0])
ok("time" not in merged_switched, "trigger CAST : le `time` mesure est ecarte")
equal(merged_switched["repeatInterval"], 22.0, "mais l'intervalle reste utile")

# Une mesure qui ne trouve pas d'intervalle ne doit pas effacer le dernier connu.
kept = wi.merge_timer(dict(old_timers[0]), row(17086, 9.0))
equal(kept["repeatInterval"], 25, "sans mesure d'intervalle, la valeur connue reste")

variable = wi.merge_timer(dict(old_timers[0]), row(17086, 9.0, variable=True))
equal(variable["variable"], True, "`variable` remonte quand la mesure se disperse")


# ----------------------------------------------------------------------------
suite("Emission")

args = args_for()
header = wi.merge_header(args, existing)
equal(len(wi.lua_array(header["phases"])), 3,
      "le tableau `phases` traverse l'en-tete intact")
equal(header["zone"], "Onyxia's Lair", "`zone` survit")
equal(header["instanceId"], 249, "un champ d'en-tete inconnu du script survit")
equal(header["kind"], "raid", "`kind` vient de la CLI")
ok("timers" not in header, "l'en-tete ne contient pas les timers")

lua = wi.render_lua(args, header, merged, "Onyxia", 7)
ok('{ name = "Vol", trigger = "HEALTH", threshold = 0.65' in lua,
   "une phase est emise sur une ligne, champs dans l'ordre")
ok(re.search(r'announce\s+= "DEEP BREATH",', lua), "`announce` est bien emis")
ok("conserve : spell 18435 absent des logs" in lua, "un sort non revu est signale")

# Idempotence : regenerer deux fois de suite avec les memes mesures doit donner
# exactement le meme fichier, sinon chaque passage produit un faux diff et on
# cesse de relire les vrais.
tmp = ROOT / "tests" / "_tmp_render.lua"
tmp.write_text(lua, encoding="utf-8")
try:
    reread = wi.read_existing(tmp, NPC_ID)
    again = wi.render_lua(args, wi.merge_header(args, reread),
                          wi.merge_timers(wi.lua_array(reread["timers"]), rows), "Onyxia", 7)
    ok(again == lua, "la regeneration est idempotente")

    lua_bin = shutil.which("lua5.1") or shutil.which("lua")
    if lua_bin:
        # Chemin en crochets longs et en slashes : sous Windows un chemin brut
        # ("tests\_tmp_render.lua") passerait pour une suite d'echappements Lua
        # et le test echouerait sur un fichier introuvable, pas sur sa syntaxe.
        result = subprocess.run(
            [lua_bin, "-e", "assert(loadfile([[%s]]))" % tmp.as_posix()],
            capture_output=True, text=True)
        ok(result.returncode == 0,
           "le fichier emis est du Lua valide" + (
               "" if result.returncode == 0 else " — " + result.stderr.strip().splitlines()[0]))
    else:
        print("  --   interpreteur Lua absent : validite syntaxique non verifiee")
finally:
    tmp.unlink()


# ----------------------------------------------------------------------------
suite("Mesures : seuls PULL / PHASE / CAST portent une cadence")

for trigger in ("AURA", "HEALTH", "EMOTE", "DEATH"):
    merged_other = wi.merge_timer({"trigger": trigger, "spellId": 5, "variable": True},
                                  row(5, 9.0, interval=20.0))
    ok("repeatInterval" not in merged_other and merged_other.get("variable") is True,
       "trigger %s : ni repeatInterval ni variable reecrits" % trigger)
cast_timer = wi.merge_timer({"trigger": "CAST", "spellId": 5}, row(5, 9.0, interval=20.0))
equal(cast_timer.get("repeatInterval"), 20.0, "trigger CAST : la cadence est ecrite")

# ----------------------------------------------------------------------------
suite("En-tete : l'existant gagne sur les defauts de la CLI")

existing_header = {"name": "Onyxia (edite)", "kind": "dungeon", "flavors": {"vanilla": True}}
no_kind = wi.parse_args(["--npc-id", "1", "--flavor", "vanilla", "--raid", "R", "--boss", "Onyxia"])
merged_header = wi.merge_header(no_kind, existing_header)
equal(merged_header["kind"], "dungeon", "--kind absent : le kind existant est garde")
equal(merged_header["name"], "Onyxia (edite)", "le nom affiche existant est garde")
equal(wi.merge_header(no_kind, None)["kind"], "raid", "fichier neuf sans --kind : raid")
explicit = wi.parse_args(["--npc-id", "1", "--flavor", "vanilla", "--raid", "R", "--boss", "X",
                          "--kind", "world"])
equal(wi.merge_header(explicit, existing_header)["kind"], "world", "--kind explicite l'emporte")

# ----------------------------------------------------------------------------
suite("Emission Lua : chaines, cles, nombres")

equal(wi.lua_value("a\nb\rc\0d\x1fe\"\\"), '"a\\nb\\rc\\000d\\031e\\"\\\\"',
      "saut de ligne, CR, NUL et controles echappes")
equal(wi.lua_value({"end": 1, "ok_1": 2, "a-b": 3, "1x": 4}),
      '{ ["1x"] = 4, ["a-b"] = 3, ["end"] = 1, ok_1 = 2 }',
      "cle non identifiant ou mot reserve : forme [\"cle\"]")
equal(wi.lua_number(1e-07), "1e-07", "petit flottant : repr, valide en Lua")
try:
    wi.lua_number(float("inf"))
    ok(False, "inf doit etre refuse")
except ValueError:
    ok(True, "inf / nan refuses plutot qu'emis")
if shutil.which("lua5.1") or shutil.which("lua"):
    probe = ROOT / "tests" / "_tmp_str.lua"
    probe.write_text("return " + wi.lua_value({"s": "x\ny\0z", "end": 1}), encoding="utf-8")
    try:
        result = subprocess.run([shutil.which("lua5.1") or shutil.which("lua"), "-e",
                                 "local t = assert(loadfile([[%s]]))(); assert(t.s == 'x\\ny\\0z' and t['end'] == 1)"
                                 % probe.as_posix()], capture_output=True, text=True)
        ok(result.returncode == 0, "la table emise se recharge a l'identique en Lua")
    finally:
        probe.unlink()

# ----------------------------------------------------------------------------
suite("Cadence : begincast et cast d'un meme sort ne se melangent pas")

def fake_collect(events):
    real = (wcl_api.fetch_fight, wi.fetch_casts)
    wcl_api.fetch_fight = lambda token, code, fight_id: (
        {"startTime": 0, "endTime": 100000, "name": "T"},
        {1: {"gameID": NPC_ID, "type": "NPC", "name": "Boss"}}, {})
    wi.fetch_casts = lambda *a, **k: events
    try:
        return wi.collect("t", [("c", 1)], NPC_ID, False, want_phases=False)[0]
    finally:
        wcl_api.fetch_fight, wi.fetch_casts = real

events = []
for start in (10, 40, 70):  # cadence 30 s, incantation 2.5 s
    events.append({"type": "begincast", "sourceID": 1, "abilityGameID": 7, "timestamp": start * 1000})
    events.append({"type": "cast", "sourceID": 1, "abilityGameID": 7, "timestamp": start * 1000 + 2500})
stats = fake_collect(events)
equal(stats[7]["intervals"], [30.0, 30.0], "intervalles = cadence des casts, pas [2.5, 27.5, ...]")
equal(stats[7]["firsts"], [12.5], "premier temps = premier cast")
only_begin = fake_collect([{"type": "begincast", "sourceID": 1, "abilityGameID": 8, "timestamp": 5000}])
equal(only_begin[8]["firsts"], [5.0], "incantation jamais finie : begincast sert de repli")
# Sort souvent interrompu : la 1re incantation coupee (10 s) est la vraie
# echeance ; le cast qui aboutit a 42,5 s ne doit pas la remplacer d'un log a
# l'autre (mesure Kathris/Council : sigma 67-107 s au lieu de 0,4-0,6 s). Elle
# est recalee de la duree d'incantation mediane (2,5 s) : toutes les heures
# retenues sont des FINS d'incantation, comme les casts aboutis.
interrupted_first = fake_collect([
    {"type": "begincast", "sourceID": 1, "abilityGameID": 9, "timestamp": 10000},
    {"type": "begincast", "sourceID": 1, "abilityGameID": 9, "timestamp": 40000},
    {"type": "cast", "sourceID": 1, "abilityGameID": 9, "timestamp": 42500},
    {"type": "begincast", "sourceID": 1, "abilityGameID": 9, "timestamp": 70000}])  # combat fini
equal(interrupted_first[9]["firsts"], [12.5], "1re incantation coupee : begincast + duree = 1re occurrence")
equal(interrupted_first[9]["intervals"], [30.0], "cadence de fins d'incantation ; begincast final (fin de combat) ignore")
equal(interrupted_first[9]["castTimes"], [2.5], "duree d'incantation : seule la paire begincast/cast")
# Relances apres kick avant le 1er succes : une seule occurrence coupee.
retries = fake_collect([
    {"type": "begincast", "sourceID": 1, "abilityGameID": 9, "timestamp": 10000},
    {"type": "begincast", "sourceID": 1, "abilityGameID": 9, "timestamp": 14000},
    {"type": "begincast", "sourceID": 1, "abilityGameID": 9, "timestamp": 18000},
    {"type": "cast", "sourceID": 1, "abilityGameID": 9, "timestamp": 20500}])
equal(retries[9]["firsts"], [12.5], "relances apres kick : seule la 1re incantation coupee compte")
equal(retries[9]["intervals"], [8.0], "intervalle 12,5 -> 20,5, sans les relances")
# Incantation de 15 s (Wild Form) : begincast + cast du meme lanceur = une seule
# incantation, pas une interrompue suivie d'un cast instantane.
long_cast = fake_collect([
    {"type": "begincast", "sourceID": 1, "abilityGameID": 10, "timestamp": 20000},
    {"type": "cast", "sourceID": 1, "abilityGameID": 10, "timestamp": 35000},
    {"type": "begincast", "sourceID": 1, "abilityGameID": 10, "timestamp": 60000},
    {"type": "cast", "sourceID": 1, "abilityGameID": 10, "timestamp": 75000}])
equal(long_cast[10]["castTimes"], [15.0, 15.0], "incantation de 15 s appariee")
equal(long_cast[10]["firsts"], [35.0], "pas d'occurrence fantome sur le begincast")
equal(long_cast[10]["intervals"], [40.0], "cadence = 40 s, pas 15 s")
equal(wi.cast_durations([10.0], [40.0]), [], "begincast et cast a plus de MAX_CAST_TIME : pas la meme incantation")

# ----------------------------------------------------------------------------
suite("castStart : le timer vise le debut de l'incantation")

equal(stats[7]["castTimes"], [2.5, 2.5, 2.5], "duree d'incantation mesuree begincast -> cast")
equal(wi.cast_durations([10.0, 40.0], [12.5, 30.0, 42.0]), [2.5, 2.0],
      "cast sans begincast proche : non apparie")
row = wi.summarise({7: dict(stats[7], firsts=[12.5, 12.5])}, min_reports=2)[0]
equal(row["castTime"], 2.5, "mediane de la duree d'incantation dans la ligne")
equal(wi.merge_timer({"trigger": "PULL", "spellId": 7, "castStart": True}, row)["time"], 10.0,
      "timer castStart : time = premier begincast")
cut = fake_collect([
    {"type": "begincast", "sourceID": 1, "abilityGameID": 9, "timestamp": 10000},   # coupee
    {"type": "begincast", "sourceID": 1, "abilityGameID": 9, "timestamp": 40000},
    {"type": "cast", "sourceID": 1, "abilityGameID": 9, "timestamp": 42500}])
cut_row = wi.summarise({9: dict(cut[9], firsts=cut[9]["firsts"] * 2,
                                beginFirsts=cut[9]["beginFirsts"] * 2)}, min_reports=2)[0]
equal(wi.merge_timer({"trigger": "PULL", "spellId": 9, "castStart": True}, cut_row)["time"], 10.0,
      "premiere incantation coupee : castStart vise le premier begincast, pas le cast suivant")
no_begin = dict(row, beginTime=None)
equal(wi.merge_timer({"trigger": "PULL", "spellId": 7, "castStart": True}, no_begin)["time"], 10.0,
      "sans begincast mesure en assez de logs : cast - duree d'incantation")
phase_row = dict(row, phases={2: {"time": 8.0, "timeStdev": 0.0, "repeatInterval": None,
                                  "intervalStdev": 0.0, "samples": 2}})
equal(wi.merge_timer({"trigger": "PHASE", "phase": 2, "spellId": 7, "castStart": True},
                     phase_row)["time"], 5.5,
      "timer PHASE castStart : mesure de phase - duree d'incantation")
lines = wi.render_timer({"trigger": "PULL", "spellId": 7, "castStart": True, "time": 10.0}, row, False)
ok(any("castStart : debut d'incantation, 2.5s" in line for line in lines),
   "commentaire emis : decalage castStart")
equal(wi.merge_timer({"trigger": "PULL", "spellId": 7}, row)["time"], 12.5,
      "timer sans castStart : time = cast")
equal(wi.merge_timer({"trigger": "PULL", "spellId": 7, "castStart": True},
                     dict(row, castTime=None))["time"], 12.5,
      "duree inconnue : pas de decalage invente")

# ----------------------------------------------------------------------------
suite("Fichier de sortie existant sans ce boss : refus sans --replace")

foreign = ROOT / "tests" / "_tmp_foreign.lua"
foreign.write_text("ns.BossTimerData[1] = { timers = {} }\n", encoding="utf-8")
try:
    equal(wi.read_existing(foreign, NPC_ID), None, "npcId absent : read_existing rend None")
    ok(wi.has_foreign_content(foreign), "... mais le fichier est signale comme contenu a ne pas ecraser")
    code = wi.main(["--npc-id", str(NPC_ID), "--flavor", "vanilla", "--raid", "R", "--boss", "B",
                    "--report", "a:1", "--out", str(foreign)])
    equal(code, 2, "ecriture refusee sans --replace")
    ok("BossTimerData[1]" in foreign.read_text(encoding="utf-8"), "... et le fichier est intact")
finally:
    foreign.unlink()
ok(not wi.has_foreign_content(ROOT / "n-existe-pas.lua"), "fichier absent : rien a proteger")

# ----------------------------------------------------------------------------
suite("Chemin de sortie par defaut ancre sur le depot")

default_out = wi.resolve_out(wi.parse_args(["--npc-id", "1", "--flavor", "vanilla", "--raid", "R", "--boss", "B"]))
equal(default_out, ROOT / "Modules/BossTimer/Data/vanilla/R/B.lua", "independant du repertoire courant")

# ----------------------------------------------------------------------------
suite("Valeurs WCL : pas d'injection dans un commentaire Lua, pas d'echappement terminal")

import wcl_api  # noqa: E402

hostile = wi.render_lua(args, header, merged, "Boss\nos.execute('x')\x1b[2J", 7)
ok(not any(line.startswith("os.execute") for line in hostile.splitlines()),
   "encounter_name : un saut de ligne n'ouvre pas de code Lua")
equal(wcl_api.clean_text("a\x1b[31m\nb\x9bc\x7f"), "a[31mbc", "clean_text retire les caracteres de controle")

# ----------------------------------------------------------------------------
suite("Cadences non publiables : rafale, trou de phase, sort des le pull")

def cadence_row(spell_id, time, interval):
    # `row` est reutilise plus haut comme variable : helper local.
    return {"spellId": spell_id, "time": time, "timeStdev": 0.5, "repeatInterval": interval,
            "intervalStdev": 0.5, "samples": 6, "variable": False}


burst = cadence_row(1, 55.0, 1.5)                  # rafale : 1re occurrence seule
gap = dict(cadence_row(2, 20.0, 10.0), intervalStdev=40.0)   # trou entre phases
pulse = cadence_row(3, 0.0, 2.0)                   # continu des le pull : ecarte
clock = cadence_row(4, 12.0, 20.0)                 # vraie horloge : intacte
kept, dropped, cut = wi.apply_cadence_rules([burst, gap, pulse, clock])
equal([r["spellId"] for r in kept], [1, 2, 4], "le sort continu des le pull est ecarte")
equal([r["spellId"] for r in dropped], [3], "... et rendu comme ecarte")
equal((burst["repeatInterval"], gap["repeatInterval"], clock["repeatInterval"]),
      (None, None, 20.0), "rafale et trou de phase perdent leur cadence, l'horloge la garde")
written = {"trigger": "PULL", "time": 50.0, "spellId": 1, "repeatInterval": 2.0}
equal(wi.merge_timer(written, burst).get("repeatInterval"), None,
      "une cadence deja ecrite est retiree a la regeneration")

# ----------------------------------------------------------------------------
suite("castTime : ecrit seulement si la mesure identifie le sort")

def cast_row(pairs, median, stdev):
    return dict(cadence_row(9, 30.0, 40.0), castTime=median, castPairs=pairs, castStdev=stdev)

base = {"trigger": "PULL", "time": 30.0, "spellId": 9, "announce": True}
good = wi.merge_timer(base, cast_row(6, 1.46, 0.1))
equal(good.get("castTime"), 1.5, "mesure sure : castTime a 1 decimale")
equal(good.get("announce"), True, "... et le champ manuel survit")
for label, bad in (("moins de 5 paires", cast_row(4, 1.5, 0.1)),
                   ("dispersion trop large", cast_row(8, 1.5, 0.4)),
                   ("sort quasi instantane", cast_row(8, 0.5, 0.05)),
                   ("aucune mesure", cast_row(0, None, 0.0))):
    ok("castTime" not in wi.merge_timer(base, bad), "pas de castTime : " + label)
equal(wi.merge_timer(dict(base, castTime=2.0), cast_row(4, 1.5, 0.1)).get("castTime"), None,
      "un castTime devenu douteux est retire")
ok(wi.render_lua.__name__ and wi.FIELD_ORDER.index("castTime") == wi.FIELD_ORDER.index("castStart") + 1,
   "castTime est emis juste apres castStart")
equal(wi.new_timer(cast_row(6, 2.0, 0.1)).get("castTime"), 2.0, "timer neuf : castTime inclus")

print(f"\n{passed} ok, {failed} echec(s)")
sys.exit(0 if failed == 0 else 1)
