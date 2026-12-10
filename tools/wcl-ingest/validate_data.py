#!/usr/bin/env python3
"""Controle de la data des boss (`Modules/BossTimer/Data`), sans jeu ni reseau.

Ce que `loadfile` ne voit pas : un fichier syntaxiquement juste peut porter un
timer `PULL` sans `time`, une phase qui n'existe pas, ou le meme npcId dans
deux fichiers d'un flavor — l'addon ne garderait que le dernier charge.

Erreurs (code de sortie 1) : ce que l'addon ne peut pas executer correctement.
Avertissements : ce qui est suspect sans etre faux (champ inconnu, timer en
double). `--strict` les traite comme des erreurs.

    tools/wcl-ingest/validate_data.py              # toute la data du depot
    tools/wcl-ingest/validate_data.py chemin.lua   # un ou plusieurs fichiers
"""

from __future__ import annotations

import argparse
import re
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "wa-extract"))

import lua_table  # noqa: E402
from wcl_ingest import FIELD_ORDER, PHASE_FIELD_ORDER, REPO_ROOT, lua_array  # noqa: E402

DATA_ROOT = REPO_ROOT / "Modules" / "BossTimer" / "Data"

TIMER_TRIGGERS = ("PULL", "PHASE", "CAST", "HEALTH", "AURA", "EMOTE", "DEATH")
PHASE_TRIGGERS = ("HEALTH", "CAST", "AURA", "EMOTE", "DEATH", "PULL", "PHASE")
HEADER_FIELDS = {"name", "kind", "encounterId", "instanceId", "npcIds", "flavors", "zone",
                 "inactivity", "wipeGrace", "idleTimeout", "phases", "timers", "provisional"}
TIMER_FIELDS = set(FIELD_ORDER) | {"lua"}
PHASE_FIELDS = set(PHASE_FIELD_ORDER) | {"lua"}

BOSS_RE = re.compile(r"ns\.BossTimerData\s*\[\s*(\d+)\s*\]\s*=\s*")
ENCOUNTER_RE = re.compile(r"ns\.BossTimerEncounter\s*\[\s*(\d+)\s*\]\s*=\s*(\d+)")


def number(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def check_trigger_fields(where: str, entry: dict, errors: list) -> None:
    """Champs exiges par le declencheur, communs aux timers et aux phases."""
    trigger = entry.get("trigger")
    if trigger in ("PULL", "PHASE"):
        if not number(entry.get("time")) or entry["time"] < 0:
            errors.append("%s : %s sans `time` positif" % (where, trigger))
    elif trigger in ("CAST", "AURA") and not number(entry.get("spellId")):
        errors.append("%s : %s sans `spellId`" % (where, trigger))
    elif trigger == "HEALTH":
        threshold = entry.get("threshold")
        if not number(threshold) or not 0 < threshold < 1:
            errors.append("%s : HEALTH sans `threshold` entre 0 et 1" % where)
    elif trigger == "EMOTE" and not entry.get("pattern"):
        errors.append("%s : EMOTE sans `pattern`" % where)
    elif trigger == "DEATH" and not number(entry.get("npcId")):
        errors.append("%s : DEATH sans `npcId`" % where)


def check_boss(label: str, boss, errors: list, warnings: list) -> None:
    if not isinstance(boss, dict):
        errors.append("%s : la definition n'est pas une table" % label)
        return
    for key in sorted(set(boss) - HEADER_FIELDS, key=str):
        warnings.append("%s : champ d'en-tete inconnu `%s`" % (label, key))

    phases = lua_array(boss.get("phases") or {})
    for index, phase in enumerate(phases, 1):
        where = "%s phase %d" % (label, index)
        if not isinstance(phase, dict):
            errors.append("%s : pas une table" % where)
            continue
        trigger = phase.get("trigger")
        if index == 1 and trigger:
            warnings.append("%s : la phase 1 est celle de l'engage, son trigger est ignore" % where)
        if index > 1:
            if trigger not in PHASE_TRIGGERS:
                errors.append("%s : trigger %r inconnu ou absent" % (where, trigger))
            check_trigger_fields(where, phase, errors)
        for key in sorted(set(phase) - PHASE_FIELDS, key=str):
            warnings.append("%s : champ inconnu `%s`" % (where, key))
    thresholds = [p.get("threshold") for p in phases
                  if isinstance(p, dict) and p.get("trigger") == "HEALTH" and number(p.get("threshold"))]
    if thresholds != sorted(thresholds, reverse=True):
        warnings.append("%s : seuils HEALTH des phases non decroissants" % label)

    timers = boss.get("timers")
    if not isinstance(timers, dict) or not lua_array(timers):
        errors.append("%s : `timers` absent ou vide" % label)
        return
    seen = defaultdict(int)
    for index, timer in enumerate(lua_array(timers), 1):
        where = "%s timer %d (spell %s)" % (label, index, timer.get("spellId")
                                             if isinstance(timer, dict) else "?")
        if not isinstance(timer, dict):
            errors.append("%s : pas une table" % where)
            continue
        trigger = timer.get("trigger")
        if trigger not in TIMER_TRIGGERS:
            errors.append("%s : trigger %r inconnu ou absent" % (where, trigger))
            continue
        check_trigger_fields(where, timer, errors)
        interval = timer.get("repeatInterval")
        if interval is not None and (not number(interval) or interval <= 0):
            errors.append("%s : `repeatInterval` doit etre > 0" % where)
        cast_time = timer.get("castTime")
        if cast_time is not None and (not number(cast_time) or cast_time <= 0):
            errors.append("%s : `castTime` doit etre > 0" % where)
        restricted = [timer["phase"]] if number(timer.get("phase")) else []
        restricted += [p for p in lua_array(timer.get("phases") or {}) if number(p)]
        for phase in restricted:
            if not 1 <= phase <= max(1, len(phases)):
                errors.append("%s : phase %s inexistante (%d phase(s) definie(s))"
                              % (where, phase, max(1, len(phases))))
        if trigger == "PHASE" and not restricted:
            errors.append("%s : PHASE sans `phase`" % where)
        for key in sorted(set(timer) - TIMER_FIELDS, key=str):
            warnings.append("%s : champ inconnu `%s`" % (where, key))
        signature = (trigger, timer.get("spellId"), timer.get("phase"), timer.get("event"),
                     timer.get("on"), bool(timer.get("castStart")), timer.get("pattern"))
        seen[signature] += 1
        if seen[signature] == 2:
            warnings.append("%s : timer en double (meme trigger, sort et phase)" % where)


def check_file(path: Path, errors: list, warnings: list, defined: dict, encounters: list) -> None:
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        errors.append("%s : illisible (%s)" % (path, exc))
        return
    flavor = path.relative_to(DATA_ROOT).parts[0] if path.is_relative_to(DATA_ROOT) else "?"
    matches = list(BOSS_RE.finditer(text))
    if not matches:
        warnings.append("%s : aucune ns.BossTimerData[...]" % path)
    for match in matches:
        npc_id = int(match.group(1))
        label = "%s [%d]" % (path.name, npc_id)
        parser = lua_table.Parser(text)
        parser.pos = match.end()
        try:
            boss = parser.parse_value()
        except Exception as exc:  # noqa: BLE001 - tout echec du parseur = illisible
            errors.append("%s : table illisible (%s)" % (label, exc))
            continue
        if (flavor, npc_id) in defined:
            errors.append("%s : npcId deja defini dans %s (flavor %s), un seul sera charge"
                          % (label, defined[(flavor, npc_id)], flavor))
        defined[(flavor, npc_id)] = path.name
        check_boss(label, boss, errors, warnings)
    for encounter, npc_id in ENCOUNTER_RE.findall(text):
        encounters.append((flavor, int(encounter), int(npc_id), path.name))


def validate(paths) -> tuple:
    errors, warnings, defined, encounters = [], [], {}, []
    for path in paths:
        check_file(path, errors, warnings, defined, encounters)
    for flavor, encounter, npc_id, name in encounters:
        if (flavor, npc_id) not in defined:
            errors.append("%s : BossTimerEncounter[%d] pointe sur npcId %d, non defini"
                          % (name, encounter, npc_id))
    return errors, warnings


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("paths", nargs="*", help="fichiers (defaut : toute la data du depot)")
    parser.add_argument("--strict", action="store_true", help="avertissements = erreurs")
    args = parser.parse_args(argv)

    paths = [Path(p).resolve() for p in args.paths] or sorted(DATA_ROOT.rglob("*.lua"))
    if not paths:
        # Rien trouve n'est pas une data valide : la CI doit le voir.
        print("aucune data trouvee sous %s" % DATA_ROOT, file=sys.stderr)
        return 1
    errors, warnings = validate(paths)
    for line in errors:
        print("ERREUR  %s" % line)
    for line in warnings:
        print("attention %s" % line)
    print("%d fichier(s), %d erreur(s), %d avertissement(s)"
          % (len(paths), len(errors), len(warnings)))
    return 1 if errors or (args.strict and warnings) else 0


if __name__ == "__main__":
    sys.exit(main())
