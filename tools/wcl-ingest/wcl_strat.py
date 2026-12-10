"""Analyse de strat sur des evenements normalises (`wcl_report.normalize`).

Fonctions pures, sans reseau : elles lisent la liste d'evenements d'un boss et
rendent de quoi juger une strat :

  * combats : kill ou wipe, duree, morts, degats subis — et le meilleur kill ;
  * morts : qui, quand, tue par quel sort (coup fatal, ou dernier coup recu) ;
  * sorts : coups par kill et par wipe (un sort qui touche bien plus en wipe
    est un sort a eviter), morts causees ;
  * placement (si les positions ont ete demandees) : distance au boss des
    joueurs touches et des autres au meme instant, ecart entre joueurs touches
    par un meme cast. Touches pres et autres loin : un sort a portee, s'en
    eloigner. Touches serres : un sort qui rebondit ou se partage, s'ecarter.

Positions : WarcraftLogs donne `x`/`y` en centiemes d'unite de carte ; elles
sont ramenees ici en unites (environ des metres/yards, non verifie par carte).
"""

from __future__ import annotations

import bisect
import math
import statistics
from collections import defaultdict

# Un dernier coup recu plus de 10 s avant la mort n'explique pas la mort.
DEATH_WINDOW = 10.0
# Une position plus vieille que 5 s ne dit plus ou est l'acteur.
POSITION_MAX_AGE = 5.0
# Coups d'un meme sort a moins d'une seconde : le meme cast.
HIT_GROUP_WINDOW = 1.0


def from_enemy(event: dict, npc_id=None) -> bool:
    if event["sourceIsPlayer"] or event["sourceNpc"] is None:
        return False
    return npc_id is None or event["sourceNpc"] == npc_id


def player_hit(event: dict) -> bool:
    return event["type"] == "damage" and event["targetIsPlayer"]


# ----------------------------------------------------------------------------
# Combats et morts
# ----------------------------------------------------------------------------

def death_rows(events) -> list:
    """Morts de joueurs : coup fatal donne par le log, sinon dernier coup recu."""
    last_hit = {}
    out = []
    for event in events:   # tries par log puis par temps
        key = (event["log"], event["target"])
        if player_hit(event):
            last_hit[key] = event
        elif event["type"] == "death" and event["targetIsPlayer"]:
            hit = last_hit.get(key)
            if hit is not None and event["t"] - hit["t"] > DEATH_WINDOW:
                hit = None
            if event["spellId"]:
                # Coup fatal donne par le log : sort et tueur viennent de lui,
                # jamais melanges a un autre coup.
                spell_id, spell, source = event["spellId"], event["spell"], event["source"]
            else:
                hit = hit or {}
                spell_id, spell, source = hit.get("spellId"), hit.get("spell"), hit.get("source")
            out.append({"log": event["log"], "t": event["t"], "phase": event["phase"],
                        "player": event["target"], "spellId": spell_id, "spell": spell,
                        "source": source})
    return out


def fight_rows(events, fights: dict, deaths, npc_id=None) -> list:
    """Un combat par ligne, et `best` sur le meilleur kill (le plus court, puis
    le moins de morts)."""
    taken = defaultdict(int)
    for event in events:
        if player_hit(event) and from_enemy(event, npc_id):
            taken[event["log"]] += event["amount"] or 0
    died = defaultdict(list)
    for death in deaths:
        died[death["log"]].append(death)
    rows = []
    for log, fight in fights.items():
        killers = defaultdict(int)
        for death in died[log]:
            killers[death["spell"] or "?"] += 1
        top = max(killers.items(), key=lambda kv: kv[1])[0] if killers else None
        rows.append({"log": log, "kill": bool(fight.get("kill")), "duration": fight["duration"],
                     "deaths": len(died[log]), "damageTaken": taken[log],
                     "topKiller": top, "best": False})
    kills = [row for row in rows if row["kill"]]
    if kills:
        min(kills, key=lambda r: (r["duration"], r["deaths"]))["best"] = True
    return rows


# ----------------------------------------------------------------------------
# Sorts : kill contre wipe
# ----------------------------------------------------------------------------

def spell_outcomes(events, fights: dict, deaths, npc_id=None) -> dict:
    """{spellId: {hitsPerKill, hitsPerWipe, deaths}} pour les sorts ennemis."""
    kills = {log for log, f in fights.items() if f.get("kill")}
    wipes = set(fights) - kills
    hits = defaultdict(lambda: {"kill": 0, "wipe": 0})
    for event in events:
        if player_hit(event) and from_enemy(event, npc_id) and event["spellId"] is not None:
            hits[event["spellId"]]["kill" if event["log"] in kills else "wipe"] += 1
    killed = defaultdict(int)
    for death in deaths:
        if death["spellId"] is not None:
            killed[death["spellId"]] += 1
    out = {}
    for spell_id in set(hits) | set(killed):
        h = hits[spell_id]
        out[spell_id] = {
            "hitsPerKill": round(h["kill"] / len(kills), 1) if kills else None,
            "hitsPerWipe": round(h["wipe"] / len(wipes), 1) if wipes else None,
            "deaths": killed[spell_id],
        }
    return out


# ----------------------------------------------------------------------------
# Placement
# ----------------------------------------------------------------------------

def position_tracks(events) -> dict:
    """{(log, acteur, instance): ([t...], [(x, y)...])} depuis les evenements qui
    portent une position (`posOf` dit de quel acteur elle est). L'instance
    separe les adds d'un meme nom ; elle vaut None pour un joueur."""
    tracks = defaultdict(lambda: ([], []))
    for event in events:
        if event.get("x") is None or event.get("posOf") not in ("source", "target"):
            continue
        side = event["posOf"]
        name = event[side]
        if name is None:
            continue
        instance = None if event[side + "IsPlayer"] else event.get(side + "Instance")
        times, points = tracks[(event["log"], name, instance)]
        times.append(event["t"])
        points.append((event["x"], event["y"]))
    return tracks


def position_at(tracks, log: str, name, t: float, instance=None):
    """Derniere position connue a `t`, ou None si trop vieille."""
    track = tracks.get((log, name, instance))
    if not track:
        return None
    times, points = track
    index = bisect.bisect_right(times, t) - 1
    if index < 0 or t - times[index] > POSITION_MAX_AGE:
        return None
    return points[index]


def median_or_none(values):
    return round(statistics.median(values), 1) if values else None


def spell_placement(events, npc_id=None) -> dict:
    """{spellId: {distBossHit, distBossOthers, spread, placementSamples}}."""
    tracks = position_tracks(events)
    if not tracks:
        return {}
    players = defaultdict(set)
    for event in events:
        for side in ("source", "target"):
            if event[side + "IsPlayer"] and event[side]:
                players[event["log"]].add(event[side])

    # (log, sort, lanceur, instance, debut du groupe) -> coups : deux lanceurs
    # du meme sort au meme instant restent deux casts.
    groups = defaultdict(list)
    open_group = {}
    for event in events:
        if not (player_hit(event) and from_enemy(event, npc_id)) or event["spellId"] is None:
            continue
        key = (event["log"], event["spellId"], event["source"], event.get("sourceInstance"))
        start = open_group.get(key)
        if start is None or event["t"] - start > HIT_GROUP_WINDOW:
            start = open_group[key] = event["t"]
        groups[key + (start,)].append(event)

    acc = defaultdict(lambda: {"hit": [], "others": [], "spread": []})
    for (log, spell_id, caster, instance, start), hits in groups.items():
        boss = position_at(tracks, log, caster, start, instance)
        # Chaque touche a sa position a l'instant de SON coup ; le boss et les
        # autres joueurs, au debut du cast.
        hit_names, hit_points = set(), []
        for hit in hits:
            if hit["target"] in hit_names:
                continue
            hit_names.add(hit["target"])
            point = position_at(tracks, log, hit["target"], hit["t"])
            if point:
                hit_points.append(point)
        row = acc[spell_id]
        if len(hit_points) > 1:
            pairs = [math.dist(a, b) for i, a in enumerate(hit_points) for b in hit_points[i + 1:]]
            row["spread"].append(statistics.mean(pairs))
        if boss is None:
            continue
        row["hit"] += [math.dist(p, boss) for p in hit_points]
        for name in players[log] - hit_names:
            point = position_at(tracks, log, name, start)
            if point:
                row["others"].append(math.dist(point, boss))

    return {spell_id: {"distBossHit": median_or_none(row["hit"]),
                       "distBossOthers": median_or_none(row["others"]),
                       "spread": median_or_none(row["spread"]),
                       "placementSamples": len(row["hit"]) + len(row["spread"])}
            for spell_id, row in acc.items()}


# ----------------------------------------------------------------------------
# Roles et placement du raid
# ----------------------------------------------------------------------------
# WCL n'est interroge que pour les evenements : les roles sont deduits de ce
# qu'ils montrent. Tank : prend une bonne part des coups de melee ennemis.
# Soigneur : la plupart de ses sorts visent un autre joueur. Le reste est du
# DPS, mele ou distance selon sa distance au boss.

MELEE_SPELL = 1          # abilityGameID de la melee chez WCL
TANK_SHARE = 0.15        # part des coups de melee ennemis recus
TANK_MIN_HITS = 5
# Cible principale de la melee du boss : tank, meme quand les adds
# (dragonnets d'Onyxia) diluent sa part du total sous TANK_SHARE.
TANK_BOSS_SHARE = 0.5
HEALER_SHARE = 0.5       # part des casts sur un autre joueur
HEALER_MIN_CASTS = 10
SAMPLE_STEP = 1.0        # une mesure de placement par seconde
MELEE_REACH_MAX = 15.0
FRONT_ANGLE, BACK_ANGLE = 60.0, 120.0
MAP_COLS, MAP_ROWS = 31, 15
ROLE_LETTERS = {"tank": "T", "healer": "H", "melee": "M", "ranged": "D"}


def player_roles(events, fights=None) -> dict:
    """{log: {joueur: "tank" | "healer" | "dps" | "unknown"}} pour chaque log.
    `fights` ({log: {"name": ...}}) donne le boss de chaque log : sa cible
    principale de melee est tank quelle que soit la melee des adds."""
    melee = defaultdict(lambda: defaultdict(int))
    boss_melee = defaultdict(lambda: defaultdict(int))
    bosses = {}
    for log, fight in (fights or {}).items():
        found = boss_of(events, log, fight.get("name"))
        if found:
            bosses[log] = found[0]
    casts = defaultdict(lambda: defaultdict(lambda: [0, 0]))   # [sur un joueur, total]
    players = defaultdict(set)
    for event in events:
        log = event["log"]
        for side in ("source", "target"):
            if event[side + "IsPlayer"] and event[side]:
                players[log].add(event[side])
        if player_hit(event) and from_enemy(event) and event["spellId"] == MELEE_SPELL:
            melee[log][event["target"]] += 1
            if event["source"] == bosses.get(log):
                boss_melee[log][event["target"]] += 1
        elif event["type"] == "cast" and event["sourceIsPlayer"] and event["source"]:
            row = casts[log][event["source"]]
            row[1] += 1
            if event["targetIsPlayer"] and event["target"] not in (None, event["source"]):
                row[0] += 1
    out = {}
    for log, names in players.items():
        total = sum(melee[log].values())
        # Sans les casts des joueurs (rapport sans --positions), un soigneur ne
        # se distingue pas d'un DPS : role inconnu plutot que faux.
        other = "dps" if casts[log] else "unknown"
        boss_total = sum(boss_melee[log].values())
        boss_tanks = {name for name, hits in boss_melee[log].items()
                      if hits >= TANK_MIN_HITS and hits / boss_total > TANK_BOSS_SHARE}
        roles = {}
        for name in names:
            hits = melee[log].get(name, 0)
            on_player, count = casts[log].get(name, (0, 0))
            if name in boss_tanks or total and hits >= TANK_MIN_HITS and hits / total >= TANK_SHARE:
                roles[name] = "tank"
            elif count >= HEALER_MIN_CASTS and on_player / count >= HEALER_SHARE:
                roles[name] = "healer"
            else:
                roles[name] = other
        out[log] = roles
    return out


def boss_of(events, log: str, fight_name: str):
    """(nom, instance, suppose) de l'acteur ennemi qui fait la rencontre : celui qui
    porte son nom, sinon l'ennemi le plus souvent positionne. Ennemi = PNJ qui
    a frappe un joueur : un allie (Akama) ou un controleur invisible (« The
    Illidari Council ») n'en est pas un."""
    hostile = {event["source"] for event in events
               if event["log"] == log and player_hit(event) and from_enemy(event)}
    seen = defaultdict(int)
    for event in events:
        if event["log"] != log or event.get("x") is None:
            continue
        side = event.get("posOf")
        if side not in ("source", "target") or event[side + "Npc"] is None \
                or (hostile and event[side] not in hostile):
            continue
        seen[(event[side], event.get(side + "Instance"))] += 1
    if not seen:
        return None
    named = [key for key in seen if key[0] == fight_name]
    best = max(named or seen, key=lambda key: seen[key])
    # Sans acteur au nom du combat (conseil, boss sans cast), le repere est
    # suppose : un add peut le remplacer.
    return best + (not named,)


def facing_track(events, log: str, name, instance):
    """([t...], [orientation...]) de l'acteur, depuis ses evenements positionnes."""
    times, values = [], []
    for event in events:
        if event["log"] != log or event.get("facing") is None:
            continue
        side = event.get("posOf")
        if side in ("source", "target") and event[side] == name \
                and event.get(side + "Instance") == instance:
            times.append(event["t"])
            values.append(event["facing"])
    return times, values


def value_at(track, t: float):
    times, values = track
    index = bisect.bisect_right(times, t) - 1
    if index < 0 or t - times[index] > POSITION_MAX_AGE:
        return None
    return values[index]


def boss_frame(boss, tank, facing):
    """Vecteur unitaire « devant le boss » : vers le tank principal, sinon son
    orientation. WCL : x, y de carte ; avant = (cos f, -sin f), verifie sur un
    vrai rapport (tank a 0-4 degres de l'avant)."""
    if tank is not None:
        dx, dy = tank[0] - boss[0], tank[1] - boss[1]
        norm = math.hypot(dx, dy)
        if norm > 1.0:
            return dx / norm, dy / norm
    if facing is not None:
        return math.cos(facing), -math.sin(facing)
    return None


def boss_frames(log_events, log: str, fight: dict):
    """Repere du boss sur un combat : (boss, tank principal, pistes, frame_at).
    `frame_at(t)` rend (position du boss, vecteur avant, "tank" | "orientation")
    ou None. None tout court sans boss positionne."""
    boss = boss_of(log_events, log, fight.get("name"))
    tracks = position_tracks(log_events)
    if boss is None or (log, boss[0], boss[1]) not in tracks:
        return None
    facings = facing_track(log_events, log, boss[0], boss[1])
    # Tank courant : derniere cible de la melee du boss (changement de tank).
    melee_taken = defaultdict(int)
    tank_track = ([], [])
    for event in log_events:
        if player_hit(event) and event["source"] == boss[0] and event["spellId"] == MELEE_SPELL:
            melee_taken[event["target"]] += 1
            tank_track[0].append(event["t"])
            tank_track[1].append(event["target"])
    main_tank = max(melee_taken, key=melee_taken.get) if melee_taken else None

    def frame_at(t):
        boss_pos = position_at(tracks, log, boss[0], t, boss[1])
        if boss_pos is None:
            return None
        tank = value_at(tank_track, t)
        tank_pos = position_at(tracks, log, tank, t) if tank else None
        front = boss_frame(boss_pos, tank_pos, value_at(facings, t))
        if front is None:
            return None
        by_tank = tank_pos is not None and math.dist(tank_pos, boss_pos) > 1.0
        return boss_pos, front, "tank" if by_tank else "orientation"

    return boss, main_tank, tracks, frame_at


def relative(point, boss_pos, front):
    """(distance, avant, droite) d'un point dans le repere du boss."""
    dx, dy = point[0] - boss_pos[0], point[1] - boss_pos[1]
    return (math.hypot(dx, dy), dx * front[0] + dy * front[1], dx * front[1] - dy * front[0])


def sector_of(dist, fwd, right) -> str:
    angle = math.degrees(math.atan2(abs(right), fwd)) if dist > 0.5 else 0.0
    return "front" if angle < FRONT_ANGLE else "back" if angle > BACK_ANGLE else "flank"


def raid_placement(events, log: str, fight: dict, roles: dict) -> dict:
    """Placement du raid sur un combat : par joueur et par role, distance au
    boss, secteur (devant, flanc, derriere) et position mediane dans le repere
    du boss (avant vers le haut). {} sans positions."""
    log_events = [event for event in events if event["log"] == log]
    frames = boss_frames(log_events, log, fight)
    if frames is None:
        return {}
    boss, main_tank, tracks, frame_at = frames

    samples = defaultdict(lambda: {"dist": [], "fwd": [], "right": [], "sector": defaultdict(int)})
    frame_from = defaultdict(int)
    t, end = 0.0, float(fight.get("duration") or 0)
    while t <= end:
        frame = frame_at(t)
        if frame is not None:
            boss_pos, front, source = frame
            frame_from[source] += 1
            for name in roles:
                point = position_at(tracks, log, name, t)
                if point is None:
                    continue
                dist, fwd, right = relative(point, boss_pos, front)
                row = samples[name]
                row["dist"].append(dist)
                row["fwd"].append(fwd)
                row["right"].append(right)
                row["sector"][sector_of(dist, fwd, right)] += 1
        t += SAMPLE_STEP
    if not samples:
        return {}

    # Portee de melee : celle du tank principal + 5 m, entre 10 et 15 m. Un
    # tank d'adds loin du boss ne doit pas faire passer la distance en melee.
    tank_dist = (statistics.median(samples[main_tank]["dist"])
                 if main_tank in samples else 0.0)
    melee_reach = min(max(10.0, tank_dist + 5.0), MELEE_REACH_MAX)
    players = {}
    for name, row in samples.items():
        dist = statistics.median(row["dist"])
        role = roles[name]
        if role in ("dps", "unknown"):
            role = "melee" if dist <= melee_reach else "ranged"
        players[name] = {"role": role, "dist": round(dist, 1),
                         "forward": round(statistics.median(row["fwd"]), 1),
                         "right": round(statistics.median(row["right"]), 1),
                         "samples": len(row["dist"]), "sector": dict(row["sector"])}
    groups = {}
    for role in ("tank", "healer", "melee", "ranged"):
        members = [name for name, p in players.items() if p["role"] == role]
        if not members:
            continue
        sectors = defaultdict(int)
        for name in members:
            for sector, count in samples[name]["sector"].items():
                sectors[sector] += count
        total = sum(sectors.values()) or 1
        groups[role] = {
            "players": len(members),
            "dist": round(statistics.median(players[n]["dist"] for n in members), 1),
            "front": round(100.0 * sectors["front"] / total),
            "flank": round(100.0 * sectors["flank"] / total),
            "back": round(100.0 * sectors["back"] / total),
            "samples": sum(players[n]["samples"] for n in members),
        }
    return {"log": log, "boss": boss[0], "bossGuess": boss[2], "mainTank": main_tank,
            "frame": max(frame_from, key=frame_from.get),
            "players": players, "groups": groups, "map": placement_map(players)}


def placement_map(players: dict) -> list:
    """Carte texte : boss `B` au centre, son avant vers le haut ; une lettre
    par joueur a sa position mediane (T tank, H soin, M mele, D distance,
    `*` plusieurs roles sur la meme case)."""
    if not players:
        return []
    reach = max(max(abs(p["forward"]), abs(p["right"])) for p in players.values())
    scale = max(reach, 5.0)
    half_c, half_r = MAP_COLS // 2, MAP_ROWS // 2
    grid = [[" "] * MAP_COLS for _ in range(MAP_ROWS)]
    for p in players.values():
        col = half_c + int(round(p["right"] / scale * half_c))
        row = half_r - int(round(p["forward"] / scale * half_r))
        col, row = min(max(col, 0), MAP_COLS - 1), min(max(row, 0), MAP_ROWS - 1)
        letter = ROLE_LETTERS[p["role"]]
        grid[row][col] = letter if grid[row][col] in (" ", letter) else "*"
    grid[half_r][half_c] = "B"
    lines = ["".join(row).rstrip() for row in grid]
    lines.append("(haut = devant le boss ; bord = %.0f m)" % scale)
    return lines


def roles_hit(events, roles: dict, npc_id=None) -> dict:
    """{spellId: {role: coups}} : qui prend chaque sort ennemi."""
    out = defaultdict(lambda: defaultdict(int))
    for event in events:
        if player_hit(event) and from_enemy(event, npc_id) and event["spellId"] is not None:
            role = roles.get(event["log"], {}).get(event["target"], "dps")
            out[event["spellId"]][role] += 1
    return out


# ----------------------------------------------------------------------------
# Placement conseille
# ----------------------------------------------------------------------------
# Sur tous les combats d'un boss (kills et wipes), chaque seconde passee par un
# joueur dans une zone autour du boss est comptee, et chaque degat ennemi recu
# y est range. Le risque d'une zone = degats recus par seconde passee dedans.
# Le conseil choisit, pour chaque role, la zone mesuree la moins chere : il ne
# peut rien dire d'une zone ou personne ne s'est tenu.

ZONE_BANDS = ((0, 8, "0-8 m"), (8, 15, "8-15 m"), (15, 25, "15-25 m"),
              (25, 35, "25-35 m"), (35, None, "35 m et +"))
ZONE_SECTORS = ("devant", "gauche", "droite", "derriere")
MIN_EXPOSURE = 60.0      # secondes-joueur minimum pour juger une zone
PRIOR_EXPOSURE = 300.0   # poids de l'a priori dans le risque prudent
ROLE_BANDS = {"melee": ("0-8 m", "8-15 m"),        # gros boss : mele a 10-15 m
              "ranged": ("15-25 m", "25-35 m", "35 m et +"),
              "healer": ("15-25 m", "25-35 m")}      # soins a 40 m du tank
SPLASH_MIN_GROUPS = 3
SHARED_RATIO = 0.75     # degat par coup qui baisse quand les touches sont plus nombreux
SPLASH_MAX_REACH = 12.0  # au-dela, des touches voisins sont du hasard (cibles aleatoires)
KEEP_MARGIN = 0.2        # place habituelle gardee si a moins de 20 % du meilleur
KEEP_SLACK = 10          # ... ou a moins de 10 degats/s
RAID_WIDE_SHARE = 0.6


def zone_of(dist, fwd, right):
    band = next(label for low, high, label in ZONE_BANDS if high is None or dist < high)
    angle = math.degrees(math.atan2(abs(right), fwd)) if dist > 0.5 else 0.0
    if angle < 45:
        sector = "devant"
    elif angle > 135:
        sector = "derriere"
    else:
        sector = "droite" if right > 0 else "gauche"
    return band, sector


def zone_risk(events, fights: dict, npc_id=None, ignored=()) -> dict:
    """{(bande, secteur): {exposure, damage, spells{nom: degats}}} sur tous les
    combats. N'y entrent pas : la melee du boss sur son tank, et les sorts de
    `ignored` (cible choisie par rang de distance : la zone n'y change rien,
    c'est la rotation qui compte)."""
    zones = defaultdict(lambda: {"exposure": 0.0, "damage": 0, "spells": defaultdict(int)})
    for log, fight in fights.items():
        log_events = [event for event in events if event["log"] == log]
        frames = boss_frames(log_events, log, fight)
        if frames is None:
            continue
        boss, _, tracks, frame_at = frames
        players = {event[side] for event in log_events for side in ("source", "target")
                   if event[side + "IsPlayer"] and event[side]}
        t, end = 0.0, float(fight.get("duration") or 0)
        while t <= end:
            frame = frame_at(t)
            if frame is not None:
                for name in players:
                    point = position_at(tracks, log, name, t)
                    if point is not None:
                        zones[zone_of(*relative(point, frame[0], frame[1]))]["exposure"] += SAMPLE_STEP
            t += SAMPLE_STEP
        for event in log_events:
            if not (player_hit(event) and from_enemy(event, npc_id)) or not event["amount"]:
                continue
            if (event["spellId"] == MELEE_SPELL and event["source"] == boss[0]) \
                    or event["spellId"] in ignored:
                continue
            frame = frame_at(event["t"])
            point = position_at(tracks, log, event["target"], event["t"])
            if frame is None or point is None:
                continue
            zone = zones[zone_of(*relative(point, frame[0], frame[1]))]
            zone["damage"] += event["amount"]
            zone["spells"][event["spell"] or str(event["spellId"])] += event["amount"]
    return zones


def risk_of(zone) -> float:
    return zone["damage"] / zone["exposure"] if zone["exposure"] else float("inf")


def prudent_risk(zone, prior: float) -> float:
    """Risque tire vers `prior` (taux moyen des zones candidates) tant que la
    zone est peu mesuree : une minute a 0/s ne bat pas une heure a 15/s."""
    return (zone["damage"] + prior * PRIOR_EXPOSURE) / (zone["exposure"] + PRIOR_EXPOSURE)


def splash_rows(events, npc_id=None, ignored=()) -> list:
    """Sorts qui touchent plusieurs joueurs proches les uns des autres (rebond,
    eclaboussure, zone) sans toucher tout le raid : distance a laquelle un
    autre joueur a encore ete touche (90e centile), d'ou l'ecart a tenir."""
    tracks = position_tracks(events)
    players = defaultdict(set)
    for event in events:
        if event["targetIsPlayer"] and event["target"]:
            players[event["log"]].add(event["target"])
    groups = defaultdict(list)
    open_group = {}
    for event in events:
        # Coups directs seulement : les ticks d'un DoT ne forment pas un cast.
        if not (player_hit(event) and from_enemy(event, npc_id)) or event["tick"] \
                or event["spellId"] in (None, MELEE_SPELL) or event["spellId"] in ignored:
            continue
        key = (event["log"], event["spellId"], event["source"], event.get("sourceInstance"))
        start = open_group.get(key)
        if start is None or event["t"] - start > HIT_GROUP_WINDOW:
            start = open_group[key] = event["t"]
        groups[key + (start,)].append(event)
    per_spell = defaultdict(lambda: {"spell": None, "near": [], "groups": 0, "share": [],
                                     "sizes": []})
    for (log, spell_id, _, _, _), hits in groups.items():
        points = {}
        for hit in hits:
            point = position_at(tracks, log, hit["target"], hit["t"])
            if point is not None:
                points[hit["target"]] = point
        row = per_spell[spell_id]
        row["spell"] = row["spell"] or hits[0]["spell"]
        row["share"].append(len({hit["target"] for hit in hits}) / max(1, len(players[log])))
        # Cibles distinctes : deux coups sur la meme cible ne font pas un groupe.
        per_target = defaultdict(int)
        for hit in hits:
            per_target[hit["target"]] += hit["amount"] or 0
        row["sizes"].append((len(per_target), sum(per_target.values()) / len(per_target)))
        if len(points) < 2:
            continue
        row["groups"] += 1
        names = list(points)
        for name in names:
            row["near"].append(min(math.dist(points[name], points[other])
                                   for other in names if other != name))
    out = []
    for spell_id, row in per_spell.items():
        if row["groups"] < SPLASH_MIN_GROUPS or statistics.median(row["share"]) >= RAID_WIDE_SHARE:
            continue
        near = sorted(row["near"])
        reach = near[min(len(near) - 1, int(0.9 * len(near)))]
        if reach > SPLASH_MAX_REACH:
            continue
        # Degat partage : chaque coup est plus faible quand plus de joueurs
        # sont touches. Il faut alors se grouper, pas s'ecarter.
        fewest = min(size for size, _ in row["sizes"])
        most = max(size for size, _ in row["sizes"])
        shared = False
        if most > fewest:
            low = statistics.mean(avg for size, avg in row["sizes"] if size == fewest)
            high = statistics.mean(avg for size, avg in row["sizes"] if size == most)
            # Partage : le coup baisse ET le total du cast reste le meme. Un
            # rebond degressif baisse aussi par coup, mais son total grossit.
            total_ratio = (most * high) / (fewest * low) if low > 0 else 0
            shared = low > 0 and high / low <= SHARED_RATIO and 0.8 <= total_ratio <= 1.25
        out.append({"spellId": spell_id, "spell": row["spell"], "groups": row["groups"],
                    "reach": round(reach, 1), "spacing": math.ceil(reach + 2), "shared": shared})
    return sorted(out, key=lambda r: -r["groups"])


TARGET_MAX_RADIUS = 20.0  # m : plus large, ce n'est plus une zone autour d'une cible


def target_radius(events, spell_ids, npc_id=None) -> dict:
    """{spellId: {radius, casts, extraPerCast, spacing}} pour les sorts de
    `spell_ids` qui touchent aussi les voisins de leur cible (Air Burst).
    WCL ne donne pas la cible des casts ennemis : le centre d'un cast est le
    touche le plus central (distance maximale aux autres la plus faible), le
    rayon le 90e centile de la distance a ce centre. Sorts qui touchent
    presque tout le raid exclus."""
    tracks = position_tracks(events)
    players = defaultdict(set)
    groups = defaultdict(list)
    open_group = {}
    for event in events:
        if event["targetIsPlayer"] and event["target"]:
            players[event["log"]].add(event["target"])
        if not (player_hit(event) and from_enemy(event, npc_id)) or event["tick"] \
                or event["spellId"] not in spell_ids:
            continue
        key = (event["log"], event["spellId"], event["source"], event.get("sourceInstance"))
        start = open_group.get(key)
        if start is None or event["t"] - start > HIT_GROUP_WINDOW:
            start = open_group[key] = event["t"]
        groups[key + (start,)].append(event)
    per = defaultdict(lambda: {"spell": None, "casts": 0, "dist": [], "extra": [], "share": []})
    for (log, spell_id, _, _, _), hits in groups.items():
        points = {}
        for hit in hits:
            point = position_at(tracks, log, hit["target"], hit["t"])
            if point is not None:
                points.setdefault(hit["target"], point)
        row = per[spell_id]
        row["spell"] = row["spell"] or hits[0]["spell"]
        row["casts"] += 1
        targets = {hit["target"] for hit in hits}
        row["extra"].append(len(targets) - 1)
        row["share"].append(len(targets) / max(1, len(players[log])))
        if len(points) < 2:
            continue
        center = min(points.values(), key=lambda c: max(math.dist(c, p) for p in points.values()))
        row["dist"] += [math.dist(center, p) for p in points.values() if p is not center]
    out = {}
    for spell_id, row in per.items():
        if row["casts"] < SPLASH_MIN_GROUPS or len(row["dist"]) < SPLASH_MIN_GROUPS \
                or statistics.median(row["share"]) >= RAID_WIDE_SHARE:
            continue
        dist = sorted(row["dist"])
        radius = dist[min(len(dist) - 1, int(0.9 * len(dist)))]
        if radius > TARGET_MAX_RADIUS:
            continue    # touches epars : zone de raid ou cibles multiples, pas un rayon
        if statistics.median(row["extra"]) == 0:
            continue    # la plupart des casts ne touchent que leur cible
        out[spell_id] = {"spellId": spell_id, "spell": row["spell"], "casts": row["casts"],
                         "radius": round(radius, 1),
                         "extraPerCast": round(statistics.median(row["extra"]), 1),
                         "spacing": math.ceil(radius + 2)}
    return out


def placement_advice(events, fights: dict, placement: dict, spells, npc_id=None) -> dict:
    """Placement conseille par role, depuis le risque mesure par zone, et
    consignes par sort (ecart a tenir, cible lointaine, portee du boss)."""
    # Sorts qui visent les joueurs les plus eloignes : consigne de rotation,
    # hors du calcul de zone et des ecarts.
    far = {row["spellId"] for row in spells or ()
           if row.get("distBossHit") and row.get("distBossOthers")
           and (row.get("placementSamples") or 0) >= 10
           and row["distBossHit"] > 1.5 * row["distBossOthers"]}
    zones = zone_risk(events, fights, npc_id, far)
    if not zones:
        return {}
    usual = defaultdict(lambda: defaultdict(int))     # role -> zone -> joueurs
    for player in (placement or {}).get("players", {}).values():
        usual[player["role"]][zone_of(player["dist"], player["forward"], player["right"])] += 1
    roles = {"tank": {"zone": ("0-8 m", "devant"), "why": "le boss face au tank, dos au raid"}}
    for role, bands in ROLE_BANDS.items():
        current = max(usual[role], key=usual[role].get) if usual.get(role) else None
        if role == "melee":
            # La mele tape a la portee que la taille du boss impose : sa bande
            # habituelle, jamais une bande plus loin.
            bands = (current[0],) if current else ("0-8 m",)
        measured = [(key, zone) for key, zone in zones.items()
                    if key[0] in bands and zone["exposure"] >= MIN_EXPOSURE
                    and key[1] != "devant"]     # devant : souffles, cleaves, au tank seul
        if not measured:
            roles[role] = {"zone": None, "why": "aucune zone mesuree assez longtemps"}
            continue
        prior = (sum(zone["damage"] for _, zone in measured)
                 / sum(zone["exposure"] for _, zone in measured))
        # A risque egal, la zone la plus mesuree : la plus sure des deux.
        key, zone = min(measured, key=lambda kv: (round(prudent_risk(kv[1], prior)),
                                                  -kv[1]["exposure"]))
        best = prudent_risk(zone, prior)
        current_zone = zones.get(current) if current else None
        why = None
        if current and current[1] == "devant":
            why = "place habituelle devant le boss : souffles et cleaves y frappent"
        elif current_zone and current_zone["exposure"] >= MIN_EXPOSURE and current[0] in bands:
            current_risk = prudent_risk(current_zone, prior)
            # Pas de deplacement pour un gain dans le bruit de la mesure.
            if current_risk <= best * (1 + KEEP_MARGIN) or current_risk - best <= KEEP_SLACK:
                key, zone = current, current_zone
        advice = {"zone": key, "risk": round(risk_of(zone)), "exposure": round(zone["exposure"])}
        if why:
            advice["why"] = why
        if current:
            advice["current"] = current
            if current_zone and current_zone["exposure"]:
                advice["currentRisk"] = round(risk_of(current_zone))
        roles[role] = advice

    casters = defaultdict(lambda: defaultdict(int))
    for event in events:
        if player_hit(event) and from_enemy(event, npc_id) and event["spellId"] is not None:
            casters[event["spellId"]][event["source"]] += 1
    boss_name = (placement or {}).get("boss")

    def by_whom(spell_id):
        counts = casters.get(spell_id)
        if not counts:
            return ""
        caster = max(counts, key=counts.get)
        return "" if caster == boss_name else " (lance par %s)" % caster

    near_boss, notes = set(), []

    def note(spell_id, text):
        notes.append({"spellId": spell_id, "text": text})

    for row in spells or ():
        hit, others = row.get("distBossHit"), row.get("distBossOthers")
        if not hit or not others or (row.get("placementSamples") or 0) < 10:
            continue
        if hit > 1.5 * others:
            note(row["spellId"], "%s%s : vise les joueurs eloignes de son lanceur (touches a "
                 "%.0f m, les autres a %.0f m) : groupe dedie au fond ou rotation."
                 % (row["spell"], by_whom(row["spellId"]), hit, others))
        elif hit < 0.5 * others and row.get("spellId") != MELEE_SPELL \
                and row.get("spell") != "Melee" and (row.get("playersHitPerLog") or 0) >= 3:
            near_boss.add(row["spellId"])
            note(row["spellId"], "%s%s : touche pres de son lanceur (touches a %.0f m, les "
                 "autres a %.0f m) : seuls ses tanks et la mele au contact, le reste au-dela de "
                 "%.0f m." % (row["spell"], by_whom(row["spellId"]), hit, others,
                              math.ceil(hit * 2)))
    # Sort a cible lointaine qui touche aussi les voisins de sa cible : la
    # cible sort du groupe (les eclaboussures ne le mesurent pas, il en est exclu).
    for row in target_radius(events, far, npc_id).values():
        note(row["spellId"], "%s%s : touche aussi les joueurs a %.0f m de sa cible (%d casts, "
             "%.0f autre(s) touche(s) par cast) : la cible s'eloigne du groupe, ecart de %d m."
             % (row["spell"], by_whom(row["spellId"]), row["radius"], row["casts"],
                row["extraPerCast"], row["spacing"]))
    for row in splash_rows(events, npc_id, far | near_boss):
        if row["shared"]:
            note(row["spellId"], "%s : degat partage (chaque coup baisse quand plus de joueurs "
                 "sont touches, %d casts) : se grouper a %.0f m ou moins."
                 % (row["spell"], row["groups"], max(row["reach"], 3)))
        elif row["reach"] >= 2.0:
            # Touches colles (< 2 m) a nombre fixe : joueurs empiles expres
            # (soak, partage), rien a conclure.
            note(row["spellId"], "%s : touche ensemble des joueurs a %.0f m l'un de l'autre "
                 "(%d casts) : s'ecarter d'au moins %d m."
                 % (row["spell"], row["reach"], row["groups"], row["spacing"]))
    table = {"%s|%s" % key: {"risk": None if not zone["exposure"] else round(risk_of(zone)),
                             "exposure": round(zone["exposure"]),
                             "top": max(zone["spells"], key=zone["spells"].get) if zone["spells"] else None}
             for key, zone in zones.items()}
    return {"roles": roles, "notes": notes, "zones": table}


# ----------------------------------------------------------------------------
# Phases deduites de la vie du boss
# ----------------------------------------------------------------------------
# Les sites sans phaseTransitions (fresh) ne decoupent rien. Un sort qui
# n'apparait qu'a partir d'un seuil de vie du boss signale une phase : on note,
# pour chaque sort, la vie du boss a son premier et a son dernier usage.

PHASE_HP_STEP = 8.0     # % de vie : deux debuts plus proches = meme phase
PULL_HP = 97.0          # debut au-dessus : sort des le pull
PHASE_MIN_T = 30.0      # s : un sort vu avant n'ouvre pas de phase
PHASE_LATE_RATIO = 1.5  # premier usage au-dela de 1,5 recharge : debut tardif


def boss_health(events, log: str, boss) -> tuple:
    """([t...], [% de vie...]) du boss, depuis ses evenements qui portent sa vie."""
    times, values = [], []
    for event in events:
        if event["log"] != log or event.get("hpPct") is None:
            continue
        side = event.get("posOf")
        if side in ("source", "target") and event[side] == boss[0] \
                and event.get(side + "Instance") == boss[1]:
            times.append(event["t"])
            values.append(event["hpPct"])
    return times, values


def health_at(track, t: float):
    """Derniere vie connue du boss. Elle vient de ses evenements positionnes
    (`--positions`) : sans eux, rien. Pas de limite d'age : un boss qui ne
    lance rien (en l'air, intouchable) garde la meme vie."""
    times, values = track
    index = bisect.bisect_right(times, t) - 1
    return values[index] if index >= 0 else (values[0] if values else None)


def spell_onsets(events, fights: dict, npc_id=None) -> dict:
    """{spellId: {onsetHp, endHp, onsetT}} : vie du boss au premier usage de
    chaque sort, et vie a laquelle il s'arrete (None s'il dure jusqu'a la fin
    dans la plupart des combats), medianes sur les combats. Un combat au
    repere suppose (conseil, add) est ignore : sa vie serait celle d'un add."""
    per = defaultdict(lambda: {"onsetHp": [], "onsetT": [], "stops": []})
    for log, fight in fights.items():
        log_events = [event for event in events if event["log"] == log]
        boss = boss_of(log_events, log, fight.get("name"))
        if boss is None or boss[2]:
            continue
        track = boss_health(log_events, log, boss)
        if not track[0]:
            continue
        uses = defaultdict(list)
        kinds = defaultdict(lambda: defaultdict(list))   # recharge : casts, sinon debuts, sinon coups
        for event in log_events:
            if event["spellId"] is not None and from_enemy(event, npc_id) \
                    and (event["type"] in ("cast", "begincast") or player_hit(event)):
                uses[event["spellId"]].append(event["t"])
                kinds[event["spellId"]][event["type"]].append(event["t"])
        end = float(fight.get("duration") or track[0][-1])
        for spell_id, times in uses.items():
            row = per[spell_id]
            row["onsetT"].append(times[0])
            row["onsetHp"].append(health_at(track, times[0]))
            # Recharge mesuree sur un seul type d'evenement : melanger debut,
            # cast et coup ferait de l'incantation (1,5 s) l'ecart median.
            by_kind = kinds[spell_id]
            ticks = by_kind.get("cast") or by_kind.get("begincast") or by_kind.get("damage")
            gaps = [b - a for a, b in zip(ticks, ticks[1:]) if b - a > HIT_GROUP_WINDOW]
            # Arret : un sort repete, puis plus rien bien apres l'echeance
            # attendue. Un sort lent que la mort du boss coupe avant son
            # prochain usage ne s'arrete pas ; un sort unique non plus.
            stop = None
            if gaps and end - times[-1] > max(PHASE_MIN_T,
                                              PHASE_LATE_RATIO * statistics.median(gaps)):
                stop = health_at(track, times[-1])
            row["stops"].append((bool(fight.get("kill")), stop))
    out = {}
    for spell_id, row in per.items():
        hps = [v for v in row["onsetHp"] if v is not None]
        # Un wipe coupe le combat en pleine phase : les kills font foi s'il y en a.
        fights_seen = [stop for kill, stop in row["stops"] if kill] \
            or [stop for _, stop in row["stops"]]
        stops = [v for v in fights_seen if v is not None]
        end_hp = statistics.median(stops) if 2 * len(stops) > len(fights_seen) else None
        out[spell_id] = {
            "onsetHp": round(statistics.median(hps), 1) if hps else None,
            # Arret sous 8 % : le boss meurt, rien a en dire.
            "endHp": round(end_hp, 1) if end_hp is not None and end_hp >= PHASE_HP_STEP else None,
            "onsetT": round(statistics.median(row["onsetT"]), 1),
        }
    return out


def hit_share(events, npc_id=None) -> dict:
    """{spellId: part mediane du raid touchee par un meme cast} (coups a moins
    d'une seconde). Une trainee de feu qui touche 15 joueurs l'un apres
    l'autre n'est pas un degat de raid ; une aura qui les touche ensemble, si."""
    players = defaultdict(set)
    groups = defaultdict(set)
    open_group = {}
    for event in events:
        if event["targetIsPlayer"] and event["target"]:
            players[event["log"]].add(event["target"])
        if not (player_hit(event) and from_enemy(event, npc_id)) or event["spellId"] is None:
            continue
        key = (event["log"], event["spellId"], event["source"], event.get("sourceInstance"))
        start = open_group.get(key)
        if start is None or event["t"] - start > HIT_GROUP_WINDOW:
            start = open_group[key] = event["t"]
        groups[key + (start,)].add(event["target"])
    shares = defaultdict(list)
    for (log, spell_id, _, _, _), targets in groups.items():
        shares[spell_id].append(len(targets) / max(1, len(players[log])))
    return {spell_id: statistics.median(values) for spell_id, values in shares.items()}


def phase_groups(rows) -> list:
    """Sorts groupes par seuil de vie d'apparition : [(seuil, [lignes])], le
    premier groupe a seuil None = des le pull. Un sort sans vie mesuree va au
    pull."""
    groups = []

    def threshold(row):
        # Un sort a recharge qui arrive a sa premiere echeance n'ouvre pas de
        # phase : seul un debut tardif (plus d'une recharge et demie, et 30 s
        # au moins) en signale une. Un effet sans cast (zone au sol, aura)
        # suit le sort qui le pose : il n'en ouvre pas.
        hp, onset = row.get("onsetHp"), row.get("onsetT")
        if hp is None or hp >= PULL_HP or onset is None or row.get("firstCast") is None \
                or onset < max(PHASE_MIN_T, PHASE_LATE_RATIO * (row.get("interval") or 0)):
            return None
        return hp

    # Sorts d'une meme famille (« Prismatic Aura: Fire », « ...: Frost ») :
    # une rotation. Seul le premier de la famille peut ouvrir une phase.
    families = defaultdict(list)
    for row in rows:
        if row.get("spell") and ":" in row["spell"]:
            families[row["spell"].split(":", 1)[0]].append(row)
    rotating = {id(row) for members in families.values() if len(members) > 1
                for row in sorted(members, key=lambda r: r.get("onsetT") or 0)[1:]}
    base_threshold = threshold

    def threshold(row):   # noqa: F811 - la famille passe avant la regle generale
        return None if id(row) in rotating else base_threshold(row)

    def order(row):
        start = threshold(row)
        return -(100.0 if start is None else start)

    effects = []
    for row in sorted(rows, key=order):
        start = threshold(row)
        if start is None and (row.get("firstCast") is None or id(row) in rotating) \
                and row.get("onsetHp") is not None and (row.get("onsetT") or 0) >= PHASE_MIN_T:
            effects.append(row)     # place apres, dans la phase ou il apparait
            continue
        if groups and (start is None and groups[-1][0] is None
                       or start is not None and groups[-1][0] is not None
                       and 0 <= groups[-1][0] - start < PHASE_HP_STEP):
            groups[-1][1].append(row)
        else:
            groups.append((start, [row]))
    for row in effects:
        # Effet sans cast (zone au sol, mele d'un add) ou membre d'une
        # rotation : phase la plus basse deja ouverte a sa vie d'apparition
        # (seuil au moins egal), sinon le pull.
        opened = [group for group in groups if group[0] is not None
                  and group[0] >= row["onsetHp"]]
        target = min(opened, key=lambda g: g[0]) if opened else None
        if target is None:
            if not groups or groups[0][0] is not None:
                groups.insert(0, (None, []))
            target = groups[0]
        target[1].append(row)
    return groups
