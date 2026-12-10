#!/usr/bin/env python3
"""Rapport d'analyse d'un boss depuis WarcraftLogs : ce qu'il fait, sort par sort.

Lecture seule : rien n'est ecrit dans l'addon. Pour chaque sort ennemi vu dans
les logs, le rapport donne combien de fois il part, quand (premier cast,
cadence), ce qu'il fait aux joueurs (degats, nombre de joueurs touches,
debuffs) et dans quelles phases WarcraftLogs l'a vu.

Quatre requetes par log : casts ennemis, degats subis, debuffs et morts des
joueurs (cinq avec --positions : casts des joueurs). Elles passent par le cache disque (`.wcl-cache/`) : un second rapport sur les
memes logs, ou `--offline`, ne coute aucun point d'API.

`--jsonl` ecrit aussi les evenements normalises, une ligne par evenement :
la matiere brute pour un script ou une analyse a la main.

Exemples :

    # 10 kills d'Onyxia repartis sur le classement, rapport markdown
    tools/wcl-ingest/wcl_report.py --site classic.warcraftlogs.com \\
        --encounter 1084 --npc-id 10184 --limit 10

    # un raid entier (tous les boss du rapport), une section par boss
    tools/wcl-ingest/wcl_report.py --site classic.warcraftlogs.com \\
        --report aBcDeFgH --kills-only --out raid.md --jsonl raid.jsonl

    # memes logs, sans reseau, en CSV + evenements bruts
    tools/wcl-ingest/wcl_report.py --site classic.warcraftlogs.com \\
        --encounter 1084 --npc-id 10184 --offline --format csv \\
        --out onyxia.csv --jsonl onyxia.jsonl
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import statistics
import sys
import urllib.error
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from wcl_api import (  # noqa: E402
    DEFAULT_REDIRECT_PORT,
    DEFAULT_SITE,
    WCLError,
    add_source_arguments,
    clean_text,
    connect,
    fetch_events,
    fetch_phase_transitions,
    iter_fights,
    matches_npc,
    parse_report_arg,
    rate_limit_line,
    resolve_reports,
)
import wcl_api  # noqa: E402
import wcl_strat  # noqa: E402

# Meme borne que wcl_ingest.deltas : sous la seconde, deux coups d'un meme
# cast ; au-dela de dix minutes, deux phases sans rapport.
MIN_GAP, MAX_GAP = 1.0, 600.0


# ----------------------------------------------------------------------------
# Normalisation
# ----------------------------------------------------------------------------

def phase_at(transitions, t: float):
    """Id de la phase WCL en cours a `t` (secondes depuis le pull), ou None."""
    current = None
    for phase_id, start in transitions:
        if start <= t:
            current = phase_id
    return current


POSITION_OWNERS = {"cast": "source", "begincast": "source", "damage": "target",
                   "heal": "target", "applydebuff": "target", "applybuff": "target"}


def position_owner(event_type):
    return POSITION_OWNERS.get(event_type)


# "Environment" (acteur -1, NPC de gameID 0) porte des mecaniques de boss
# (Unquenchable Flames d'Azgalor, Blaze d'Illidan) mais aussi des degats que
# le joueur s'inflige : ceux-la ne sont pas des sorts ennemis.
# ponytail: liste fixe, a completer quand un rapport en montre un autre.
SELF_INFLICTED = {
    3,       # Falling
    32409,   # Shadow Word: Death, contrecoup sur le pretre
}


def npc_id_of(actor: dict, spell_id=None):
    """npcId d'un PNJ (0 pour Environment), ou None : joueur, familier, ou
    degat qu'un joueur s'inflige."""
    if actor.get("type") != "NPC" or spell_id in SELF_INFLICTED:
        return None
    return actor.get("gameID")


def normalize(event: dict, log: str, actors: dict, abilities: dict, pull: float,
              transitions) -> dict:
    """Un evenement WCL sous une forme stable, sans identifiant propre au rapport.

    Les ids d'acteur (`sourceID`) ne valent que dans leur rapport : ils sont
    traduits en npcId (`gameID`) et en nom. Le temps est en secondes depuis le
    pull."""
    # Une mort a pour source -1 (l'acteur "Environment") : son tueur est
    # `killerID`, qui passe donc en premier.
    killer = actors.get(event.get("killerID"))
    source = killer or actors.get(event.get("sourceID")) or {}
    target = actors.get(event.get("targetID")) or {}
    t = round((float(event["timestamp"]) - pull) / 1000.0, 3)
    # Une mort porte le sort fatal a part ; sinon abilityGameID.
    spell = event.get("killingAbilityGameID") or event.get("abilityGameID")
    # Ressources (`includeResources`) : position et vie de UN acteur, la source
    # (resourceActor 1) ou la cible (2).
    pos_of = {1: "source", 2: "target"}.get(event.get("resourceActor"))
    if pos_of is None and event.get("x") is not None:
        # Sans resourceActor : un cast porte la position du lanceur, un degat
        # celle de la cible (meme regle que wcl_phases).
        pos_of = position_owner(event.get("type"))
    has_pos = pos_of is not None and event.get("x") is not None and event.get("y") is not None
    max_hp = event.get("maxHitPoints")
    return {
        "log": log,
        "t": t,
        "phase": phase_at(transitions, t),
        "type": event.get("type"),
        "spellId": spell,
        "spell": clean_text(abilities.get(spell) or "") or None,
        "source": clean_text(source.get("name") or "") or None,
        # Un familier (`Pet`) est du cote des joueurs : ni joueur, ni ennemi.
        "sourceNpc": npc_id_of(source, spell),
        "sourceIsPlayer": source.get("type") == "Player",
        # Plusieurs adds d'un meme nom : l'instance les distingue.
        "sourceInstance": event.get("killerInstance") if killer else event.get("sourceInstance"),
        "target": clean_text(target.get("name") or "") or None,
        "targetNpc": npc_id_of(target),
        "targetIsPlayer": target.get("type") == "Player",
        "targetInstance": event.get("targetInstance"),
        "amount": event.get("amount"),
        "absorbed": event.get("absorbed"),
        "tick": bool(event.get("tick")),
        "posOf": pos_of if has_pos else None,
        "x": round(event["x"] / 100.0, 2) if has_pos else None,
        "y": round(event["y"] / 100.0, 2) if has_pos else None,
        # Orientation de l'acteur, en centiemes de radian chez WCL.
        "facing": (round(event["facing"] / 100.0, 3)
                   if has_pos and isinstance(event.get("facing"), (int, float)) else None),
        "hpPct": (round(100.0 * event.get("hitPoints", 0) / max_hp, 1)
                  if pos_of and isinstance(max_hp, (int, float)) and max_hp > 0 else None),
        # PV max absolus de l'acteur `posOf` (le boss, sur ses casts).
        "maxHp": (max_hp if pos_of and isinstance(max_hp, (int, float)) and max_hp > 0
                  else None),
    }


def collect(token, reports, verbose: bool, positions: bool = False, player_casts: bool = True):
    """Retourne ([evenements normalises], {log: infos du combat}, [logs en echec],
    {raison: evenements ecartes}).

    `positions` : ressources demandees (position, vie) sur les casts ennemis et
    les degats subis, plus les casts des joueurs, seule source reguliere de la
    position de ceux qui ne sont pas touches. Plus de pages, donc de points.
    `player_casts=False` : positions sans les casts des joueurs, les deux tiers
    des evenements ; les roles hors tanks restent alors inconnus."""
    events, fights, failed = [], {}, []
    dropped = defaultdict(int)

    def all_events(code, fight_id, start, end):
        raw = (fetch_events(token, code, fight_id, start, end, "Casts", "Enemies",
                            include_resources=positions)
               + fetch_events(token, code, fight_id, start, end, "DamageTaken", "Friendlies",
                              include_resources=positions)
               + fetch_events(token, code, fight_id, start, end, "Debuffs", "Friendlies")
               + fetch_events(token, code, fight_id, start, end, "Deaths", "Friendlies"))
        if positions and player_casts:
            raw += fetch_events(token, code, fight_id, start, end, "Casts", "Friendlies",
                                include_resources=True)
        return raw

    read = set()
    for code, fight_id, fight, actors, abilities, raw in iter_fights(token, reports, all_events):
        log = "%s:%d" % (code, fight_id)
        read.add((code, fight_id))
        start, end = float(fight["startTime"]), float(fight["endTime"])
        transitions = [(phase_id, (stamp - start) / 1000.0)
                       for phase_id, stamp in fetch_phase_transitions(token, code, fight_id)[0]]
        fights[log] = {"name": clean_text(fight.get("name") or "?"),
                       "encounterID": fight.get("encounterID"),
                       "kill": bool(fight.get("kill")),
                       "duration": round((end - start) / 1000.0, 1),
                       "players": len(fight.get("friendlyPlayers") or []),
                       "phases": len(transitions)}
        normalized = []
        for event in raw:
            # Ecartes et comptes : un chiffre du rapport ne doit pas cacher un trou.
            if event.get("timestamp") is None:
                dropped["sans timestamp"] += 1
            elif event.get("type") == "death":
                # La source d'une mort est souvent absente (-1) : seule la
                # cible, le mort, doit etre connue.
                if event.get("targetID") in actors:
                    normalized.append(normalize(event, log, actors, abilities, start, transitions))
                else:
                    dropped["mort d'un acteur absent de masterData"] += 1
            elif event.get("sourceID") not in actors:
                dropped["source absente de masterData"] += 1
            elif event.get("abilityGameID") is None:
                dropped["sans abilityGameID"] += 1
            else:
                row = normalize(event, log, actors, abilities, start, transitions)
                if event.get("x") is not None and row["posOf"] is None:
                    dropped["position sans acteur (%s)" % clean_text(event.get("type"))] += 1
                normalized.append(row)
        normalized.sort(key=lambda row: row["t"])
        events.extend(normalized)
        if verbose:
            print("  + %s — %s, %d evenement(s)" % (log, fights[log]["name"], len(normalized)))
    failed.extend("%s:%d" % item for item in reports if item not in read)
    return events, fights, failed, dict(dropped)


# ----------------------------------------------------------------------------
# Agregation
# ----------------------------------------------------------------------------

def from_boss(event: dict, npc_id) -> bool:
    if event["sourceIsPlayer"] or event["sourceNpc"] is None:
        return False
    return matches_npc({"gameID": event["sourceNpc"]}, npc_id)


def spell_rows(events, logs: int, npc_id=None):
    """Une ligne par sort ennemi : cadence, effet sur les joueurs, phases."""
    per = defaultdict(lambda: {
        "spell": None, "logs": set(), "casts": defaultdict(list), "begun": defaultdict(list),
        "damage": 0, "hits": 0, "ticks": 0, "targets": defaultdict(set),
        "debuffs": 0, "phases": set(),
    })
    for event in events:
        if not from_boss(event, npc_id) or event["spellId"] is None:
            continue
        row = per[event["spellId"]]
        row["spell"] = row["spell"] or event["spell"]
        kind, log = event["type"], event["log"]
        if kind == "cast":
            row["casts"][log].append(event["t"])
        elif kind == "begincast":
            row["begun"][log].append(event["t"])
        elif kind == "damage" and event["targetIsPlayer"]:
            row["damage"] += event["amount"] or 0
            row["hits"] += 1
            row["ticks"] += 1 if event["tick"] else 0
            row["targets"][log].add(event["target"])
        elif kind == "applydebuff" and event["targetIsPlayer"]:
            row["debuffs"] += 1
        else:
            continue
        row["logs"].add(log)
        if event["phase"] is not None:
            row["phases"].add(event["phase"])

    out = []
    for spell_id, row in per.items():
        # Comme wcl_ingest : begincast ne remplace cast que pour un log ou le
        # sort n'a jamais abouti (incantation toujours interrompue).
        casts = {log: sorted(times) for log, times in row["casts"].items()}
        for log, times in row["begun"].items():
            casts.setdefault(log, sorted(times))
        firsts = [times[0] for times in casts.values()]
        gaps = [b - a for times in casts.values() for a, b in zip(times, times[1:])
                if MIN_GAP < b - a < MAX_GAP]
        seen = len(row["logs"])
        out.append({
            "spellId": spell_id,
            "spell": row["spell"],
            "logs": seen,
            "castsPerLog": round(sum(len(t) for t in casts.values()) / logs, 1) if logs else 0,
            "firstCast": round(statistics.median(firsts), 1) if firsts else None,
            "firstMin": round(min(firsts), 1) if firsts else None,
            "firstMax": round(max(firsts), 1) if firsts else None,
            "interval": round(statistics.median(gaps), 1) if gaps else None,
            "intervalStdev": round(statistics.pstdev(gaps), 1) if len(gaps) > 1 else None,
            "damagePerLog": round(row["damage"] / logs) if logs else 0,
            "hitsPerLog": round(row["hits"] / logs, 1) if logs else 0,
            "tickShare": round(row["ticks"] / row["hits"], 2) if row["hits"] else None,
            "playersHitPerLog": (round(sum(len(t) for t in row["targets"].values())
                                       / len(row["targets"]), 1) if row["targets"] else 0),
            "debuffsPerLog": round(row["debuffs"] / logs, 1) if logs else 0,
            "phases": sorted(row["phases"]),
        })
    # Les sorts castes d'abord, dans l'ordre ou ils arrivent ; puis ceux qui
    # ne se voient que par leurs effets (zones, auras), par degats.
    out.sort(key=lambda r: (r["firstCast"] is None, r["firstCast"] or 0, -r["damagePerLog"]))
    return out


# ----------------------------------------------------------------------------
# Rendus
# ----------------------------------------------------------------------------

COLUMNS = [
    ("spellId", "spellId"), ("spell", "sort"), ("logs", "logs"),
    ("castsPerLog", "casts/log"), ("firstCast", "1er cast med"), ("firstMin", "min"),
    ("firstMax", "max"), ("interval", "intervalle med"), ("intervalStdev", "σ intervalle"),
    ("damagePerLog", "degats/log"), ("hitsPerLog", "coups/log"), ("tickShare", "part ticks"),
    ("playersHitPerLog", "joueurs touches/log"), ("debuffsPerLog", "debuffs/log"),
    ("phases", "phases WCL"),
    ("deaths", "morts causees"), ("hitsPerKill", "coups/kill"), ("hitsPerWipe", "coups/wipe"),
    ("distBossHit", "dist. boss touches"), ("distBossOthers", "dist. boss autres"),
    ("spread", "ecart entre touches"), ("placementSamples", "mesures placement"),
    ("rolesHit", "touches par role"),
]

ROLE_LABELS = {"tank": "tanks", "healer": "soigneurs", "melee": "DPS mele",
               "ranged": "DPS distance"}


def enrich(rows, events, fights: dict, npc_id=None, placement_ok: bool = True):
    """Ajoute aux lignes de sorts l'analyse de strat ; rend (combats, morts,
    placement du raid sur le meilleur kill, sinon le plus long combat).

    `placement_ok=False` (--positions-lite) : ni distances, ni placement, ni
    conseil de zone. Sans casts des joueurs, leurs positions ne tiennent que
    quelques secondes apres un coup recu : les chiffres seraient faux."""
    deaths = wcl_strat.death_rows(events)
    roles = wcl_strat.player_roles(events, fights)
    hit_by_role = wcl_strat.roles_hit(events, roles, npc_id)
    outcomes = wcl_strat.spell_outcomes(events, fights, deaths, npc_id)
    placement = wcl_strat.spell_placement(events, npc_id) if placement_ok else {}
    onsets = wcl_strat.spell_onsets(events, fights, npc_id)
    shares = wcl_strat.hit_share(events, npc_id)
    for row in rows:
        row.update(outcomes.get(row["spellId"]) or {"deaths": 0, "hitsPerKill": None,
                                                    "hitsPerWipe": None})
        row.update(placement.get(row["spellId"]) or {"distBossHit": None, "distBossOthers": None,
                                                     "spread": None, "placementSamples": 0})
        counts = hit_by_role.get(row["spellId"]) or {}
        row["rolesHit"] = " ".join("%s:%d" % (role, counts[role])
                                   for role in ("tank", "healer", "dps", "unknown")
                                   if counts.get(role)) or None
        row.update(onsets.get(row["spellId"]) or {"onsetHp": None, "endHp": None, "onsetT": None})
        row["badges"] = badges(row, counts, shares.get(row["spellId"]))
    fight_summary = wcl_strat.fight_rows(events, fights, deaths, npc_id)
    best = [row["log"] for row in fight_summary if row["best"]]
    log = best[0] if best else max(fights, key=lambda key: fights[key]["duration"])
    if not placement_ok:
        return fight_summary, deaths, {}, {}
    raid = wcl_strat.raid_placement(events, log, fights[log], roles.get(log, {}))
    advice = wcl_strat.placement_advice(events, fights, raid, rows, npc_id)
    return fight_summary, deaths, raid, advice


TANK_BADGE_SHARE = 0.7   # part des coups sur les tanks
AVOIDABLE_RATIO = 1.5    # coups/wipe au-dessus de coups/kill


def badges(row, counts, share) -> list:
    """Etiquettes de guide : tank, raid (part du raid touchee par cast),
    evitable, mortel."""
    out = []
    total = sum(counts.values())
    if total and counts.get("tank", 0) >= TANK_BADGE_SHARE * total:
        out.append("tank")
    if share is not None and share >= wcl_strat.RAID_WIDE_SHARE:
        out.append("raid")
    if row.get("hitsPerWipe") is not None and row.get("hitsPerKill") is not None \
            and row["hitsPerWipe"] > AVOIDABLE_RATIO * max(row["hitsPerKill"], 1):
        out.append("evitable")
    if row.get("deaths"):
        out.append("mortel")
    return out


def cell(value) -> str:
    if value is None:
        return "-"
    if isinstance(value, list):
        return ",".join(str(v) for v in value) or "-"
    return clean_text(value).replace("|", "/")


def by_boss(fights: dict):
    """Combats regroupes par rencontre, dans l'ordre du rapport : un rapport de
    raid entier donne une section par boss, jamais un melange de leurs sorts."""
    groups = {}
    for log, fight in fights.items():
        key = fight.get("encounterID") or fight["name"]
        groups.setdefault(key, {})[log] = fight
    return list(groups.values())


def strat_lines(extra, level: str) -> list:
    if not extra:
        return []
    lines = ["", "%s# Combats" % level, "",
             "| log | issue | duree s | morts | degats subis | tueur principal |",
             "|---|---|---|---|---|---|"]
    for row in extra["fights"]:
        issue = ("kill (meilleur)" if row["best"] else "kill") if row["kill"] else "wipe"
        lines.append("| %s | %s | %s | %d | %d | %s |" % (
            row["log"], issue, row["duration"], row["deaths"], row["damageTaken"],
            cell(row["topKiller"])))
    if extra["deaths"]:
        lines += ["", "%s# Morts" % level, "",
                  "| log | t s | phase | joueur | sort | source |", "|---|---|---|---|---|---|"]
        for death in extra["deaths"]:
            lines.append("| %s | %s | %s | %s | %s | %s |" % (
                death["log"], death["t"], cell(death["phase"]), cell(death["player"]),
                cell(death["spell"] or death["spellId"]), cell(death["source"])))
    raid = extra.get("placement")
    if raid:
        lines += ["", "%s# Placement du raid (%s, repere : %s%s, avant donne par %s)"
                  % (level, raid["log"], cell(raid["boss"]),
                     " (suppose : aucun acteur au nom du combat)" if raid.get("bossGuess") else "",
                     "le tank principal" if raid["frame"] == "tank" else "l'orientation du boss"),
                  "",
                  "| role | joueurs | dist. boss med | devant % | flanc % | derriere % | mesures |",
                  "|---|---|---|---|---|---|---|"]
        for role, group in raid["groups"].items():
            lines.append("| %s | %d | %s | %d | %d | %d | %d |" % (
                ROLE_LABELS[role], group["players"], group["dist"], group["front"],
                group["flank"], group["back"], group["samples"]))
        lines += ["", "```"] + raid["map"] + ["```"]
    lines += advice_lines(extra.get("advice"), level)
    return lines


def zone_label(zone) -> str:
    return "%s, %s" % (zone[1], zone[0]) if zone else "-"


def advice_lines(advice, level: str) -> list:
    """Placement conseille : risque par zone, zone retenue par role, consignes."""
    if not advice:
        return []
    lines = ["", "%s# Placement conseille (tous les combats de ce boss)" % level, "",
             "Degats ennemis recus par seconde passee dans la zone (secondes-joueur "
             "mesurees), sur les moments ou la position du boss est connue (5 s apres "
             "chacun de ses evenements) : un classement des zones, pas un taux du combat. "
             "Melee du boss sur son tank et sorts a cible lointaine exclus.", "",
             "| distance | " + " | ".join(wcl_strat.ZONE_SECTORS) + " |",
             "|---|" + "---|" * len(wcl_strat.ZONE_SECTORS)]
    for _, _, band in wcl_strat.ZONE_BANDS:
        cells = []
        for sector in wcl_strat.ZONE_SECTORS:
            zone = advice["zones"].get("%s|%s" % (band, sector))
            if not zone or not zone["exposure"]:
                cells.append("-")
            else:
                cells.append("%s/s (%d s)%s" % (zone["risk"], zone["exposure"],
                                                 ", " + cell(zone["top"]) if zone["top"] else ""))
        lines.append("| %s | %s |" % (band, " | ".join(cells)))
    lines.append("")
    for role in ("tank", "melee", "ranged", "healer"):
        advice_row = advice["roles"].get(role)
        if not advice_row:
            continue
        label = ROLE_LABELS[role]
        if role == "tank":
            lines.append("- %s : %s (%s)" % (label, zone_label(advice_row["zone"]), advice_row["why"]))
        elif advice_row.get("zone") is None:
            lines.append("- %s : rien a conseiller (%s)" % (label, advice_row["why"]))
        else:
            line = "- %s : %s, %s degats/s mesures (%d s)" % (
                label, zone_label(advice_row["zone"]), advice_row["risk"], advice_row["exposure"])
            if advice_row.get("current") and advice_row["current"] != advice_row["zone"]:
                line += " ; place habituelle : %s%s" % (
                    zone_label(advice_row["current"]),
                    ", %s/s" % advice_row["currentRisk"] if "currentRisk" in advice_row else "")
                if advice_row.get("why"):
                    line += " (%s)" % advice_row["why"]
            lines.append(line)
    if advice["notes"]:
        lines += [""] + ["- %s" % cell(note["text"]) for note in advice["notes"]]
    return lines


PLAN_MIN_SHARE = 0.01   # sort repris dans la strat : 1 % des degats ennemis au moins
ROLE_ORDER = ("tank", "melee", "ranged", "healer")


def plan_lines(rows, extra, level: str) -> list:
    """Strat au format des guides (Icy Veins, Wowhead) : resume, par role,
    sorts par phase avec badge, chiffres et parade. Les phases viennent de la
    vie du boss a l'apparition de chaque sort ; ce qu'un log ne dit pas est
    laisse « a completer »."""
    if not extra or not rows:
        return []
    fights, deaths = extra["fights"], extra["deaths"]
    advice = extra.get("advice") or {}
    parade = defaultdict(list)
    for note in advice.get("notes") or ():
        parade[note["spellId"]].append(note["text"].split(" : ", 1)[-1].rstrip("."))
    total = sum(row["damagePerLog"] for row in rows)
    # Mecaniques sans degat (Shear, Fear) gardees : debuff pose ou coups a 0.
    kept = [row for row in rows
            if row["damagePerLog"] >= PLAN_MIN_SHARE * total or row.get("deaths")
            or parade.get(row["spellId"]) or row.get("debuffsPerLog")
            or (row["hitsPerLog"] and not row["damagePerLog"])]
    names = defaultdict(set)
    for row in rows:
        names[row["spell"]].add(row["spellId"])

    def label(spell, spell_id):
        # Deux sorts du meme nom (mele du boss et d'un add) : l'id les separe.
        if spell is None:
            return str(spell_id) if spell_id is not None else "?"
        return "%s (%s)" % (spell, spell_id) if len(names[spell]) > 1 else spell

    kills = sum(1 for row in fights if row["kill"])
    killers = defaultdict(int)
    for death in deaths:
        killers[label(death["spell"], death.get("spellId"))] += 1
    top_damage = max(rows, key=lambda r: r["damagePerLog"])
    top_damage = dict(top_damage, spell=label(top_damage["spell"], top_damage["spellId"]))
    lines = ["%s# Strat (deduite des logs)" % level, "",
             "- combats : %d (%d kill(s), %d wipe(s))" % (len(fights), kills, len(fights) - kills),
             "- tue le plus : %s" % (", ".join("%s (%d)" % kv for kv in sorted(
                 killers.items(), key=lambda kv: -kv[1])[:3]) if killers else "aucune mort"),
             "- degats subis surtout : %s (%s/combat)" % (cell(top_damage["spell"]),
                                                          top_damage["damagePerLog"]),
             "- a completer a la main (hors logs) : resistances, objets et PNJ d'evenement, "
             "reperes de la salle, butin", ""]
    roles = advice.get("roles") or {}
    for role in ROLE_ORDER:
        badge = {"tank": "tank", "healer": "raid"}.get(role)
        hits = list(dict.fromkeys(label(row["spell"], row["spellId"]) for row in kept
                                  if badge in row["badges"]))
        line = "- %s : " % ROLE_LABELS[role]
        zone = (roles.get(role) or {}).get("zone")
        line += "se placer %s" % zone_label(zone) if zone else "placement non mesure"
        if hits:
            line += " ; %s : %s" % ("sorts sur eux" if role == "tank" else "degats de raid",
                                    ", ".join(cell(h) for h in hits))
        lines.append(line)
    groups = wcl_strat.phase_groups(kept)
    if any(start is not None for start, _ in groups):
        lines += ["", "Phases deduites du premier usage tardif d'un sort et de la vie du boss "
                  "a cet instant : un sort rare ou en rotation peut ouvrir une fausse phase, "
                  "a confirmer."]
    elif not any(row.get("onsetHp") is not None for row in kept):
        lines += ["", "Phases non deduites : vie du boss inconnue (relancer avec --positions) "
                  "ou repere suppose (conseil, add)."]
    for start, group in groups:
        if start is None:
            title = "Des le pull"
        else:
            times = [row["onsetT"] for row in group if row.get("onsetT") is not None]
            title = "A partir de ~%.0f %% de vie du boss%s" % (
                start, " (vers %.0f s)" % min(times) if times else "")
        lines += ["", "%s## %s" % (level, title), ""]
        for row in group:
            tags = "".join(" [%s]" % tag for tag in row["badges"])
            per_hit = row["damagePerLog"] / row["hitsPerLog"] if row["hitsPerLog"] else 0
            facts = ["%.0f par coup" % per_hit if per_hit else "sans degat"]
            if row["playersHitPerLog"]:
                facts.append("%s joueur(s) touche(s) par combat ou il frappe"
                             % row["playersHitPerLog"])
            if row.get("debuffsPerLog"):
                facts.append("%s debuff(s)/combat" % row["debuffsPerLog"])
            if row["firstCast"] is not None:
                facts.append("1er cast %s s" % row["firstCast"])
            elif row.get("onsetT") is not None:
                facts.append("1er coup %s s" % row["onsetT"])
            if row["interval"] is not None:
                facts.append("puis toutes les %s s" % row["interval"])
            if row.get("endHp") is not None:
                facts.append("s'arrete vers %.0f %%" % row["endHp"])
            if row.get("deaths"):
                facts.append("%d mort(s)" % row["deaths"])
            line = "- **%s**%s : %s." % (cell(label(row["spell"], row["spellId"])), tags,
                                         ", ".join(facts))
            if parade.get(row["spellId"]):
                line += " Parade : %s." % " ; ".join(parade[row["spellId"]])
            lines.append(line)
    return lines + [""]


def boss_lines(title: str, rows, fights, level: str, extra=None) -> list:
    durations = [f["duration"] for f in fights.values()]
    lines = ["%s %s" % (level, clean_text(title)), "",
             "- logs analyses : %d" % len(fights),
             "- duree mediane : %s s" % (statistics.median(durations) if durations else "-"),
             "- logs avec phaseTransitions : %d/%d"
             % (sum(1 for f in fights.values() if f["phases"]), len(fights)), ""]
    lines += plan_lines(rows, extra, level)
    lines.append("| " + " | ".join(label for _, label in COLUMNS) + " |")
    lines.append("|" + "---|" * len(COLUMNS))
    for row in rows:
        lines.append("| " + " | ".join(cell(row[key]) for key, _ in COLUMNS) + " |")
    lines += strat_lines(extra, level)
    lines += ["", "Logs :", ""]
    for log, fight in fights.items():
        lines.append("- %s : %s, %s s, %d joueurs" % (log, fight["name"], fight["duration"],
                                                    fight["players"]))
    return lines


POSITIONS_LITE_NOTE = (
    "positions-lite : placement non mesure (sans les casts des joueurs, une position "
    "ne vit que 5 s apres un coup recu : distances et zones seraient faussees)")


def render_markdown(sections, failed, min_logs: int, dropped=None, lite: bool = False) -> str:
    """`sections` : [(titre, lignes de sorts, combats, analyse)], une par boss."""
    head = ["- site : %s" % wcl_api.ACTIVE_SITE]
    if lite:
        head.append("- " + POSITIONS_LITE_NOTE)
    if failed:
        head.append("- logs en echec : %d (%s)" % (len(failed), ", ".join(failed)))
    head.append("- sorts listes : vus dans au moins %d log(s)" % min_logs)
    for reason, count in sorted((dropped or {}).items()):
        head.append("- evenements ecartes : %d (%s)" % (count, reason))
    if len(sections) == 1:
        title, rows, fights, extra = sections[0]
        body = boss_lines("Rapport — " + title, rows, fights, "#", extra)
        lines = body[:2] + head + body[2:]
    else:
        lines = ["# Rapport du raid — %d boss" % len(sections), ""] + head
        for title, rows, fights, extra in sections:
            lines += [""] + boss_lines(title, rows, fights, "##", extra)
    return "\n".join(lines) + "\n"


def csv_cell(value):
    """Valeur CSV ; un texte venu de WCL qui commence comme une formule de
    tableur est neutralise (CWE-1236)."""
    if value is None:
        return ""
    if isinstance(value, list):
        return ";".join(map(str, value))
    if isinstance(value, str) and value[:1] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + value
    return value


def render_csv(sections) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow([key for key, _ in COLUMNS] + ["boss"])
    for title, rows, _, _ in sections:
        for row in rows:
            writer.writerow([csv_cell(row[key]) for key, _ in COLUMNS] + [csv_cell(title)])
    return buffer.getvalue()


def render_json(sections, failed, dropped=None, lite: bool = False) -> str:
    return json.dumps({"site": wcl_api.ACTIVE_SITE, "failed": failed, "dropped": dropped or {},
                       "positionsLite": lite,
                       "bosses": [{"title": title, "fights": fights, "spells": rows,
                                   "fightSummary": extra["fights"], "deaths": extra["deaths"],
                                   "placement": extra.get("placement") or {},
                                   "advice": extra.get("advice") or {}}
                                  for title, rows, fights, extra in sections]},
                      indent=2, ensure_ascii=False) + "\n"


# ----------------------------------------------------------------------------
# CLI
# ----------------------------------------------------------------------------

def parse_args(argv=None):
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--report", action="append", default=[], metavar="CODE[:FIGHT]",
                        help="log a analyser, repetable. CODE seul : tous les combats de "
                             "boss du rapport (un raid entier), une section par boss ; "
                             "avec --encounter, seulement ce boss")
    parser.add_argument("--encounter", type=int, help="encounterID WCL : decouverte automatique des logs ; avec --report CODE, "
                             "filtre ce rapport sur ce boss (un CODE:FIGHT explicite n'est pas filtre)")
    parser.add_argument("--partition", type=int, help="partition WCL (une par version/saison)")
    parser.add_argument("--limit", type=int, default=10, help="nombre de logs (defaut 10)")
    parser.add_argument("--npc-id", type=int,
                        help="ne garde que les sorts de ce npcId (sinon : tous les ennemis)")
    parser.add_argument("--min-logs", type=int, default=1,
                        help="ne liste que les sorts vus dans au moins N logs (defaut 1)")
    parser.add_argument("--format", choices=["md", "csv", "json"], default="md")
    parser.add_argument("--out", help="fichier de sortie (defaut : sortie standard)")
    parser.add_argument("--jsonl", help="ecrit aussi les evenements normalises dans ce fichier")
    parser.add_argument("--bundle", metavar="DOSSIER",
                        help="ecrit en une fois rapport.md, rapport.json et evenements.jsonl "
                             "dans ce dossier : la matiere complete d'une analyse de strat")
    where = parser.add_mutually_exclusive_group()
    where.add_argument("--positions", action="store_true",
                        help="demande les positions (et la vie) : placement des joueurs par "
                             "sort. Ajoute les casts des joueurs : plus de pages, plus de points")
    where.add_argument("--positions-lite", action="store_true",
                        help="positions et vie, sans les casts des joueurs (deux tiers des "
                             "evenements) : bien moins de points, placement par role perdu")
    parser.add_argument("--max-points", type=float, metavar="N",
                        help="ne lance rien si N points API ou plus sont deja depenses "
                             "cette heure (code de sortie 3)")
    parser.add_argument("--site", default=DEFAULT_SITE,
                        help="site WarcraftLogs qui heberge les rapports (defaut %s). "
                             "Un rapport Classic se lit sur le domaine de son URL." % DEFAULT_SITE)
    parser.add_argument("--user-auth", action="store_true",
                        help="endpoint /user (rapports archives, compte abonne)")
    parser.add_argument("--auth-port", type=int, default=DEFAULT_REDIRECT_PORT)
    parser.add_argument("-v", "--verbose", action="store_true")
    add_source_arguments(parser)
    return parser.parse_args(argv)


def main(argv=None) -> int:
    args = parse_args(argv)
    try:
        for item in args.report:
            parse_report_arg(item)   # format verifie avant toute connexion
        for item in args.exclude:
            if parse_report_arg(item)[1] is None:
                raise WCLError("--exclude %s : numero de combat manquant (CODE:FIGHT)"
                               % clean_text(item))
        token = connect(args)
        if args.max_points is not None:
            info = wcl_api.rate_limit_info(token)
            if info is None:
                print("points API illisibles : --max-points non verifie", file=sys.stderr)
            elif float(info.get("pointsSpentThisHour") or 0) >= args.max_points:
                print("budget atteint : %s / %s points cette heure (plafond %s), remise a "
                      "zero dans %s s" % (info.get("pointsSpentThisHour"), info.get("limitPerHour"),
                                         args.max_points, info.get("pointsResetIn")), file=sys.stderr)
                return 3
        title, reports = resolve_reports(token, args)
    except WCLError as exc:
        print(exc, file=sys.stderr)
        return 2
    if not reports and args.encounter:
        print("aucun nouveau log : le classement n'a pas d'autre kill que les %d exclus"
              % len(args.exclude or []), file=sys.stderr)
        return 4
    if not reports:
        print("aucun log a analyser : passe --report CODE[:FIGHT] ou --encounter <id>.",
              file=sys.stderr)
        return 2

    print("analyse de %d log(s)..." % len(reports), file=sys.stderr)
    events, fights, failed, dropped = collect(token, reports, args.verbose,
                                              args.positions or args.positions_lite,
                                              player_casts=not args.positions_lite)
    line = rate_limit_line(token)
    if line:
        print(line, file=sys.stderr)
    if not fights:
        print("aucun log exploitable : voir les causes ci-dessus.", file=sys.stderr)
        return 1

    for reason, count in sorted(dropped.items()):
        print("evenements ecartes : %d (%s)" % (count, reason), file=sys.stderr)
    if args.bundle:
        try:
            Path(args.bundle).mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            print("impossible de creer %s : %s" % (args.bundle, exc), file=sys.stderr)
            return 2
        args.jsonl = args.jsonl or str(Path(args.bundle) / "evenements.jsonl")
    if args.jsonl:
        try:
            with open(args.jsonl, "w", encoding="utf-8") as handle:
                for event in events:
                    handle.write(json.dumps(event, ensure_ascii=False) + "\n")
        except OSError as exc:
            print("impossible d'ecrire %s : %s" % (args.jsonl, exc), file=sys.stderr)
            return 2
        print("evenements : %d ligne(s) dans %s" % (len(events), args.jsonl), file=sys.stderr)

    groups = by_boss(fights)
    sections = []
    for group in groups:
        group_events = [event for event in events if event["log"] in group]
        rows = [row for row in spell_rows(group_events, len(group), args.npc_id)
                if row["logs"] >= args.min_logs]
        extra_fights, deaths, raid, advice = enrich(rows, group_events, group, args.npc_id,
                                                      placement_ok=not args.positions_lite)
        # Le nom de la rencontre (classement) ne vaut que pour un seul boss.
        name = title if title and len(groups) == 1 else next(iter(group.values()))["name"]
        sections.append((name, rows, group, {"fights": extra_fights, "deaths": deaths,
                                             "placement": raid, "advice": advice}))
    if args.bundle:
        outputs = {"rapport.md": render_markdown(sections, failed, args.min_logs, dropped,
                                                   args.positions_lite),
                   "rapport.json": render_json(sections, failed, dropped, args.positions_lite)}
        for name, content in outputs.items():
            path = Path(args.bundle) / name
            try:
                path.write_text(content, encoding="utf-8")
            except OSError as exc:
                print("impossible d'ecrire %s : %s" % (path, exc), file=sys.stderr)
                return 2
        print("dossier d'analyse : %s (rapport.md, rapport.json, evenements.jsonl)"
              % args.bundle, file=sys.stderr)
        return 0
    if args.format == "csv":
        text = render_csv(sections)
    elif args.format == "json":
        text = render_json(sections, failed, dropped, args.positions_lite)
    else:
        text = render_markdown(sections, failed, args.min_logs, dropped, args.positions_lite)

    if args.out:
        try:
            Path(args.out).write_text(text, encoding="utf-8")
        except OSError as exc:
            print("impossible d'ecrire %s : %s" % (args.out, exc), file=sys.stderr)
            return 2
        print("ecrit : %s" % args.out, file=sys.stderr)
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
