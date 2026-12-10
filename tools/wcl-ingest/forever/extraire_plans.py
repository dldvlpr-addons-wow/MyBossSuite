"""Extrait des rapports WCL Forever les donnees des plans de raid (aucun nom de joueur).

Usage : python3 -I extraire.py <racine MyBossSuite> <sortie.json>
"""
import html
import json
import re
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(sys.argv[1])
OUT = Path(sys.argv[2])

RAIDS = [
    ("onyxia", "Onyxia", "onyxia.md", ["251084"]),
    ("hyjal", "Hyjal Summit", None,
     ["3337", "3338", "3345", "3346", "3341", "3342", "3343", "3344", "3340", "3347", "3348", "3339", "3349"]),
    ("barrow-deeps", "Barrow Deeps", "barrow-deeps.md", ["3489", "3486", "3491", "3483", "3484"]),
]
MISSING = {"barrow-deeps": [("3485", "Ravus and Darlissa"), ("3487", "Del'lynar Songwood"),
                            ("3490", "Sonya Darkhollow")]}
ROLES = ("tank", "healer", "melee", "ranged")
# Zones mesurees par l'analyse (docs/strats) et absentes des notes de l'outil :
# [angle debut, angle fin (0 = avant, sens horaire), rayon, sorts].
CONES = {
    "251084": [[-50, 50, 30, "Flame Breath, Cleave, Wing Buffet"], [130, 230, 15, "Tail Sweep"]],
    "3491": [[0, 360, 20, "Furious Smash"]],
}


def inline(text):
    text = html.escape(text, quote=False)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
    return text


def markdown(lines):
    """Sous-ensemble utilise par les strats : titres, listes, tableaux, gras."""
    out, i = [], 0
    while i < len(lines):
        line = lines[i].rstrip()
        if not line.strip() or re.fullmatch(r"\s*-{3,}\s*", line):
            i += 1
            continue
        if line.startswith("#"):
            level = min(len(line) - len(line.lstrip("#")) + 1, 4)
            out.append("<h%d>%s</h%d>" % (level, inline(line.lstrip("# ")), level))
            i += 1
        elif line.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-+:?", c) for c in cells):
                    rows.append(cells)
                i += 1
            head = "".join("<th>%s</th>" % inline(c) for c in rows[0])
            body = "".join("<tr>%s</tr>" % "".join("<td>%s</td>" % inline(c) for c in r) for r in rows[1:])
            out.append('<div class="scroll"><table class="stack"><thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>'
                       % (head, body))
        elif re.match(r"\s*[-*] ", line):
            items = []
            while i < len(lines) and re.match(r"\s*[-*] ", lines[i]):
                items.append("<li>%s</li>" % inline(re.sub(r"^\s*[-*] ", "", lines[i].rstrip())))
                i += 1
            out.append("<ul>%s</ul>" % "".join(items))
        else:
            para = []
            while i < len(lines) and lines[i].strip() and not re.match(r"(#|\||\s*[-*] )", lines[i]):
                para.append(lines[i].strip())
                i += 1
            out.append("<p>%s</p>" % inline(" ".join(para)))
    return "".join(out)


def strat_sections():
    sections = {}
    for path in sorted((ROOT / "docs/strats").glob("*.md")):
        current, buffer = None, []
        for line in path.read_text(encoding="utf-8").splitlines() + ["## (fin)"]:
            if line.startswith("## "):
                if current:
                    sections[current] = markdown(buffer)
                match = re.search(r"encounter (\d+)", line)
                current, buffer = (match.group(1) if match else ("251084" if "onyxia" in path.name and "(fin)" not in line else None)), []
            elif current:
                buffer.append(line)
    return sections


ACCENTS = [(r"\bpres\b", "près"), (r"\ba (\d)", r"à \1"), (r"\btouches à", "touchés à"),
           (r"\bmele\b", "mêlée"), (r"au-dela", "au-delà"), (r"\beloignes\b", "éloignés"),
           (r"\bdedie\b", "dédié"), (r"\becarter\b", "écarter"), (r"\blance par\b", "lancé par"),
           (r"\bderriere\b", "derrière"), (r"\bplace\b", "placé"), (r"\bpartage\b", "partagé")]


def accents(text):
    for pattern, repl in ACCENTS:
        text = re.sub(pattern, repl, text)
    return text


def danger_rings(notes):
    """(sort, rayon) des sorts du boss qui touchent pres de lui."""
    rings = []
    for note in notes:
        match = re.match(r"(.+?) : touche pres de son lanceur.*?au-dela de (\d+) m", note)
        if match and "(lance par" not in note:
            rings.append([match.group(1), int(match.group(2))])
    return rings


def split_brief(html_text):
    """Separe la sous-section « En bref » du reste de la strat."""
    match = re.search(r"<h4>En bref</h4>(<ul>.*?</ul>)", html_text)
    if not match:
        return "", html_text
    return match.group(1), html_text[:match.start()] + html_text[match.end():]


def median(values):
    return statistics.median(values) if values else None


def boss_data(zone, encounter, strats):
    folder = ROOT / "reports" / ("forever-" + zone) / encounter
    report = json.loads((folder / "rapport.json").read_text(encoding="utf-8"))["bosses"][0]
    placement = report.get("placement") or {}
    advice = report.get("advice") or {}
    fights = report["fightSummary"]
    best = next((f for f in fights if f.get("best")), fights[0])
    boss_name = placement.get("boss") or report["title"]
    roles_by_player = {name: p["role"] for name, p in (placement.get("players") or {}).items()}

    room = Counter()
    world_players = defaultdict(lambda: ([], []))
    boss_track, hp, casts, best_deaths = [], [], defaultdict(list), []
    all_deaths, enemy_points = [], []
    spell_ids = {s["spellId"]: s for s in report["spells"]}
    with open(folder / "evenements.jsonl", encoding="utf-8") as handle:
        for raw in handle:
            e = json.loads(raw)
            if e["type"] == "death" and e.get("t") is not None:
                all_deaths.append(round(e["t"], 1))
                if e["log"] == best["log"]:
                    best_deaths.append(round(e["t"], 1))
            x, y = e.get("x"), e.get("y")
            pos_name = e["source"] if e.get("posOf") == "source" else e["target"] if e.get("posOf") == "target" else None
            pos_player = e["sourceIsPlayer"] if e.get("posOf") == "source" else e.get("targetIsPlayer")
            if x is not None and pos_name:
                if pos_player:
                    room[(x, y)] += 1
                    if e["log"] == placement.get("log") and pos_name in roles_by_player:
                        world_players[pos_name][0].append(x)
                        world_players[pos_name][1].append(y)
                else:
                    enemy_points.append((x, y))
                    if e["log"] == placement.get("log") and pos_name == boss_name:
                        boss_track.append((e["t"], x, y))
            if e["log"] == best["log"]:
                if e.get("source") == boss_name and e.get("posOf") == "source" and e.get("hpPct") is not None:
                    hp.append((round(e["t"], 1), round(e["hpPct"], 1)))
                if not e["sourceIsPlayer"] and e["spellId"] in spell_ids and e["type"] in ("cast", "damage", "applydebuff"):
                    casts[(e["spellId"], e["type"])].append(round(e["t"], 1))

    points = list(room.items())
    xs = [p[0][0] for p in points]
    ys = [p[0][1] for p in points]
    span = max(max(xs) - min(xs), max(ys) - min(ys), 20) if points else 20
    cell = max(round(span / 70, 2), 0.5)
    grid = Counter()
    for (x, y), n in points:
        grid[(int(x // cell), int(y // cell))] += n
    cells = [[gx, gy, n] for (gx, gy), n in grid.items() if n >= 3]

    track = boss_track[::max(1, len(boss_track) // 120)]
    players = []
    for name, (px, py) in world_players.items():
        if len(px) >= 5:
            players.append([round(median(px), 1), round(median(py), 1), roles_by_player[name]])
    frame = [[round(p["right"], 1), round(p["forward"], 1), p["role"]]
             for p in (placement.get("players") or {}).values() if p.get("forward") is not None]

    # Pistes du deroulement : les sorts qui tuent ou font le plus de degats.
    ranked = sorted(report["spells"], key=lambda s: (-(s.get("deaths") or 0), -(s.get("damagePerLog") or 0)))
    lanes, seen = [], set()
    for spell in ranked:
        if spell["spell"] in seen or spell["spell"] == "Melee" and len(lanes) > 0:
            continue
        times = casts.get((spell["spellId"], "cast")) or casts.get((spell["spellId"], "applydebuff")) \
            or casts.get((spell["spellId"], "damage")) or []
        merged = []
        for t in sorted(times):
            if not merged or t - merged[-1] > 1.5:
                merged.append(t)
        if not merged:
            continue
        seen.add(spell["spell"])
        lanes.append({"spell": spell["spell"], "badges": spell.get("badges") or [],
                      "deaths": spell.get("deaths") or 0, "times": merged[:200]})
        if len(lanes) == 9:
            break

    brief, strat = split_brief(strats.get(encounter, ""))
    death_counter = Counter(s.get("spell") or "cause inconnue" for s in report.get("deaths") or [])
    durations = [f["duration"] for f in fights]
    deaths_per_kill = [f["deaths"] for f in fights]
    return {
        "id": encounter, "name": report["title"] if len(report["title"]) < 40 else boss_name,
        "kills": len(fights), "best": best["duration"], "bestDeaths": best["deaths"],
        "medianDuration": median(durations), "medianDeaths": median(deaths_per_kill),
        "topKillers": death_counter.most_common(3),
        "cell": cell, "cells": cells,
        "boss": [round(median([p[1] for p in boss_track]), 1), round(median([p[2] for p in boss_track]), 1)]
        if boss_track else None,
        "bossGuess": bool(placement.get("bossGuess")), "bossName": boss_name,
        "track": [[round(x, 1), round(y, 1)] for _, x, y in track],
        "players": players, "frame": frame,
        "zones": {role: [accents(part) for part in zone] if zone else None
                  for role in ROLES
                  for zone in [(advice.get("roles") or {}).get(role, {}).get("zone")]},
        "dangers": danger_rings([n["text"] for n in (advice.get("notes") or [])]),
        "cones": CONES.get(encounter, []),
        "notes": [accents(n["text"]) for n in (advice.get("notes") or [])],
        "lanes": lanes, "bestDeathTimes": best_deaths,
        "allDeaths": all_deaths, "hp": hp[::max(1, len(hp) // 150)],
        "brief": brief,
        "strat": strat,
    }


def main():
    strats = strat_sections()
    raids = []
    for zone, title, _, encounters in RAIDS:
        bosses = [boss_data(zone, encounter, strats) for encounter in encounters]
        missing = [{"id": i, "name": n} for i, n in MISSING.get(zone, [])]
        raids.append({"zone": zone, "title": title, "bosses": bosses, "missing": missing})
        print(title, len(bosses), file=sys.stderr)
    OUT.write_text(json.dumps(raids, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print("ecrit %s (%d ko)" % (OUT, OUT.stat().st_size // 1024), file=sys.stderr)


main()
