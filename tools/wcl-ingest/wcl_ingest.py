#!/usr/bin/env python3
"""Ingestion WarcraftLogs -> fichier de data MyBossSuite.

Source principale de timings : les logs sont des faits mesures, pas une oeuvre
derivee, et l'API couvre les 6 flavors via les partitions / zones. Un seul
script produit donc la data de toutes les versions du jeu.

Principe : pour N logs d'un meme boss, on releve pour chaque sort ennemi le
delta entre le debut du combat et chaque cast, puis on prend la MEDIANE (robuste
aux pulls rates et aux outliers). Si l'ecart-type des deltas est eleve, le timer
est marque `variable = true` : la barre s'affichera comme incertaine plutot que
de mentir sur une precision qu'on n'a pas.

Un fichier de data n'est pas qu'un releve. La structure — phases, seuils de vie,
libelles, `warnBefore` — s'ecrit a la main et ne se mesure pas. Une regeneration
FUSIONNE donc avec le fichier existant : seuls les champs mesures (`time`,
`repeatInterval`, `variable`) sont reecrits, tout le reste est conserve, y
compris les timers entierement manuels comme les seuils de phase. Sans ca chaque
passage jetterait le travail d'edition, et un boss a phases ne serait jamais
regenerable. `--replace` force le comportement d'ecrasement.

Pre-requis : un client API sur https://www.warcraftlogs.com/api/clients/ (OAuth,
gratuit), puis un fichier `.env` a la racine du depot (voir `.env.example`) :

    WCL_CLIENT_ID=...
    WCL_CLIENT_SECRET=...

Les variables d'environnement font aussi l'affaire et restent prioritaires
(bash : `export WCL_CLIENT_ID=...` ; PowerShell : `$env:WCL_CLIENT_ID = '...'`).

Les rapports de plus de 2 ans sont ARCHIVES et invisibles pour la cle
applicative : `--user-auth` bascule sur l'endpoint /user (compte abonne requis,
autorisation dans le navigateur une seule fois).

Exemples :

    # decouverte automatique des logs via le classement de la rencontre
    tools/wcl-ingest/wcl_ingest.py --encounter 1084 --npc-id 10184 \
        --flavor vanilla --raid "Onyxias_Lair" --boss Onyxia --limit 10

    # logs choisis a la main
    tools/wcl-ingest/wcl_ingest.py --report aBcDeFgH:12 --report xYz123:4 \
        --npc-id 10184 --flavor vanilla --raid "Onyxias_Lair" --boss Onyxia
"""

from __future__ import annotations

import argparse
import math
import re
import statistics
import sys
import urllib.error
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
# Chemins par defaut ancres sur le depot, pas sur le repertoire courant.
REPO_ROOT = Path(__file__).resolve().parents[2]
# lua_table sait relire un litteral Lua sans interpreteur : c'est ce qui permet
# de rouvrir un fichier de data pour le fusionner au lieu de l'ecraser.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "wa-extract"))

import lua_table  # noqa: E402
import wcl_phases  # noqa: E402
from wcl_api import (  # noqa: E402
    DEFAULT_REDIRECT_PORT,
    DEFAULT_SITE,
    site_hint,
    FLAVORS,
    SCOPES,
    TOKEN_CACHE_NAME,
    WCLError,
    add_source_arguments,
    authenticate,
    clean_text,
    connect,
    fetch_events,
    fetch_current_user,
    fetch_fights,
    iter_fights,
    matches_npc,
    fetch_phase_transitions,
    load_credentials,
    parse_report_arg,
    rate_limit_line,
    resolve_reports,
    token_scopes,
)

# Au-dela de cet ecart-type (en secondes) sur les deltas, le timing est traite
# comme non deterministe (cooldown interne + choix aleatoire, cast conditionne
# par une phase, etc.).
VARIABLE_STDEV = 2.5

# En dessous de ce nombre d'observations, on ne publie pas de repeatInterval.
MIN_SAMPLES = 3

# Signature d'une capacite gatee par une phase : le premier cast se disperse
# d'un log a l'autre (la phase n'arrive pas a heure fixe) alors que la cadence,
# elle, reste serree une fois la phase entamee. Une mecanique reellement
# aleatoire disperse les deux. C'est la seule chose qui les distingue depuis un
# delta depuis le pull, et elle ne conclut pas : elle signale.
PHASE_INTERVAL_STDEV = 1.5

# Au-dela de cette part des observations dans une meme phase, on nomme la phase
# suspectee dans le commentaire. En dessous, on dit juste qu'il y a un doute.
PHASE_HINT_SHARE = 0.6

# Au-dela, un begincast et le cast qui suit ne sont pas la meme incantation.
MAX_CAST_TIME = 10.0


def fetch_casts(token: str, code: str, fight_id: int, start: float, end: float):
    return fetch_events(token, code, fight_id, start, end, "Casts", "Enemies")


def fetch_boss_damage(token: str, code: str, fight_id: int, start: float, end: float,
                      target_ids):
    """Degats subis par le boss — c'est ce qui porte sa vie, donc sa courbe.

    Le filtre est evalue par WCL : sans lui on rapatrie les degats de tout le
    raid pour n'en garder qu'une cible. S'il est refuse, on retombe sur la
    version non filtree plutot que de renoncer a la courbe.
    """
    expression = " or ".join("target.id = %d" % actor_id for actor_id in sorted(target_ids))
    try:
        return fetch_events(token, code, fight_id, start, end, "DamageDone", "Friendlies",
                            expression or None, include_resources=True)
    except WCLError as exc:
        if not expression:
            raise
        # Repli lourd (degats du raid entier) : il se dit, il ne se fait pas en douce.
        print(f"  ! {code}:{fight_id} : requete filtree en echec ({exc}), "
              "repli sur les degats non filtres (plus lourd)", file=sys.stderr)
        return fetch_events(token, code, fight_id, start, end, "DamageDone", "Friendlies",
                            include_resources=True)


def needs_health_curve(phases) -> bool:
    return any(phase.get("trigger") == "HEALTH" for phase in phases)


# ----------------------------------------------------------------------------
# Agregation
# ----------------------------------------------------------------------------

def deltas(times):
    """Intervalles entre casts consecutifs, bornes pour ecarter le bruit.

    Sous la seconde on regarde deux coups du meme cast (multi-cible), au-dela de
    dix minutes on regarde deux phases sans rapport : ni l'un ni l'autre n'est
    une cadence.
    """
    return [round(b - a, 2) for a, b in zip(times, times[1:]) if 1.0 < (b - a) < 600.0]


def cast_durations(begun, casts):
    """Durees d'incantation : chaque cast apparie au dernier begincast qui le
    precede de moins de MAX_CAST_TIME secondes, chacun servant une fois."""
    out, pending = [], sorted(begun)
    for cast in sorted(casts):
        candidates = [t for t in pending if 0 <= cast - t <= MAX_CAST_TIME]
        if candidates:
            start = candidates[-1]
            pending.remove(start)
            out.append(round(cast - start, 2))
    return out


def new_stat():
    return {"firsts": [], "intervals": [], "name": None, "castTimes": [], "beginFirsts": [],
            "phases": defaultdict(lambda: {"firsts": [], "intervals": []})}


def collect(token: str, reports, npc_id: int | None, verbose: bool,
            phases=None, want_phases: bool = True):
    """Retourne (stats, nombre de logs exploites, releve des phases).

    `stats[abilityGameID]` porte les deltas depuis le pull, et — quand les
    bornes de phase ont pu etre situees — les memes deltas comptes depuis
    l'entree dans chaque phase. C'est cette seconde mesure qui rend un timer
    `PHASE` mesurable au lieu de rester ecrit a la main.
    """
    phases = phases or []
    stats = defaultdict(new_stat)
    phase_report = {"transitions": defaultdict(list), "situated": defaultdict(int),
                    "curve": 0, "asked": 0,
                    # Evenements ecartes, par raison : la donnee trouee se voit.
                    "dropped": defaultdict(int)}
    used = 0

    def casts(code, fight_id, start, end):
        return fetch_casts(token, code, fight_id, start, end)

    for code, fight_id, fight, actors, abilities, events in iter_fights(token, reports, casts):
        pull = float(fight["startTime"])
        by_ability = defaultdict(list)
        # begincast et cast d'un meme sort dans une seule liste donnaient des
        # deltas qui alternent duree d'incantation / cadence. Les cadences se
        # calculent sur `cast` seul ; `begincast` ne sert qu'aux sorts dont aucun
        # cast n'est venu (incantation interrompue).
        begun = defaultdict(list)

        for event in events:
            if event.get("type") not in ("cast", "begincast"):
                continue
            source = actors.get(event.get("sourceID"))
            if source is None:
                phase_report["dropped"]["source absente de masterData"] += 1
                continue
            if not matches_npc(source, npc_id):
                continue
            ability = event.get("abilityGameID")
            if ability is None:
                phase_report["dropped"]["sans abilityGameID"] += 1
                continue
            target = by_ability if event["type"] == "cast" else begun
            target[ability].append((float(event["timestamp"]) - pull) / 1000.0)
        # Duree d'incantation mesuree avant le repli : un timer `castStart`
        # se declenche au debut de l'incantation, pas a sa fin.
        durations = {ability: cast_durations(times, by_ability.get(ability, []))
                     for ability, times in begun.items()}
        for ability, times in begun.items():
            by_ability.setdefault(ability, times)

        if not by_ability:
            # Sans le detail, ce message est un cul-de-sac : il ne dit pas si le
            # combat est vide, si le npcId est faux, ou si le fightID ne
            # correspond pas au boss vise. Les NPC qui ont REELLEMENT casté sont
            # la reponse, et elle est deja dans les evenements qu'on vient de
            # lire — ne pas l'afficher serait la jeter.
            seen = defaultdict(int)
            for event in events:
                if event.get("type") not in ("cast", "begincast"):
                    continue
                source = actors.get(event.get("sourceID"))
                if source is None or source.get("type") == "Player":
                    continue
                game_id = source.get("gameID")
                if game_id is not None:
                    seen[(game_id, source.get("name") or "?")] += 1
            print(f"  ! {code}:{fight_id} : aucun cast ennemi retenu", file=sys.stderr)
            # Le combat lui-meme situe le probleme : un nom et un encounterID
            # disent tout de suite si le fightID designe le bon pull.
            print("      combat : %s (encounterID %s), %d evenement(s) recus"
                  % (clean_text(fight.get("name") or "?"), clean_text(fight.get("encounterID")),
                     len(events)),
                  file=sys.stderr)
            if not events:
                # Distinction qui compte : zero evenement sur un combat de boss
                # n'est pas un mauvais npcId, c'est un rapport qui ne rend pas
                # son contenu — le cas typique d'une archive a moitie rendue.
                print("      Le rapport n'a rendu AUCUN evenement. Ce n'est pas un "
                      "probleme de --npc-id : soit le fightID ne designe aucun "
                      "combat reel, soit le rapport (archive) ne sert pas encore "
                      "son contenu a l'API. Cette reponse vide est en cache : "
                      "relance avec --refresh une fois l'archive servie.", file=sys.stderr)
            elif seen:
                detail = ", ".join(
                    "%s (npcId %s, %d casts)" % (clean_text(name), clean_text(game_id), count)
                    for (game_id, name), count in sorted(seen.items(), key=lambda kv: -kv[1])[:8])
                print("      NPC ayant caste dans ce combat : %s" % detail, file=sys.stderr)
                if npc_id is not None:
                    print("      --npc-id %s ne correspond a aucun d'eux." % npc_id,
                          file=sys.stderr)
            else:
                print("      aucun NPC n'a caste : ce combat est probablement du "
                      "trash, ou le fightID ne designe pas le boss vise.",
                      file=sys.stderr)
            continue

        used += 1
        for ability, times in by_ability.items():
            times.sort()
            entry = stats[ability]
            entry["name"] = entry["name"] or abilities.get(ability)
            entry["castTimes"].extend(durations.get(ability, []))
            if begun.get(ability):
                # Premier DEBUT d'incantation, meme interrompue : la vraie
                # echeance d'un timer castStart.
                entry["beginFirsts"].append(min(begun[ability]))
            entry["firsts"].append(times[0])
            entry["intervals"].extend(deltas(times))

        bounds = {}
        if want_phases:
            bounds = situate_phases(token, code, fight_id, fight, actors, npc_id,
                                    phases, by_ability, phase_report)
            for index in bounds:
                phase_report["situated"][index] += 1

        if bounds and phases:
            split_by_phase(stats, by_ability, bounds, len(phases))

        if verbose:
            situated = ", ".join(str(index) for index in sorted(bounds)) or "aucune"
            print(f"  + {code}:{fight_id} — {len(by_ability)} sort(s), pull {clean_text(fight['name'])}"
                  f" ; phases situees : {situated}")

    return stats, used, phase_report


def situate_phases(token, code, fight_id, fight, actors, npc_id, phases,
                   by_ability, phase_report):
    """Bornes de phase d'un combat, et releve des transitions pour la proposition.

    Aucun echec n'arrete l'ingestion : une phase non situee laisse simplement le
    timer `PHASE` correspondant tel qu'il a ete ecrit a la main, ce qui est
    exactement l'etat d'avant.
    """
    pull = float(fight["startTime"])
    raw, names = fetch_phase_transitions(token, code, fight_id)
    # Tout le module de phases raisonne en secondes depuis le pull, comme la
    # courbe et les casts : la conversion se fait ici, une fois.
    transitions = [(index, (timestamp - pull) / 1000.0) for index, timestamp in raw]

    # La courbe de vie coute cher (les degats du raid entier avant filtrage) :
    # on ne la demande que si quelque chose la lit — un seuil de vie a rejouer,
    # ou une proposition de phases a etayer.
    curve = []
    if needs_health_curve(phases) or (not phases and transitions):
        phase_report["asked"] += 1
        # Sans npcId on ne sait pas qui filtrer : mieux vaut ne pas filtrer du
        # tout que d'enumerer tous les acteurs du rapport dans l'expression.
        target_ids = [actor_id for actor_id, actor in actors.items()
                      if matches_npc(actor, npc_id)] if npc_id is not None else []
        try:
            damage = fetch_boss_damage(token, code, fight_id, pull,
                                       float(fight["endTime"]), target_ids)
            curve = wcl_phases.health_curve(damage, actors, npc_id, pull)
        except (WCLError, urllib.error.URLError) as exc:
            print(f"  ! {code}:{fight_id} : courbe de vie indisponible ({exc})",
                  file=sys.stderr)
        if curve:
            phase_report["curve"] += 1

    if not phases:
        # Rien a situer, mais tout a relever : ces transitions sont la matiere
        # de la proposition de `phases` pour un fichier qui n'en a pas encore.
        for index, delta in transitions:
            phase_report["transitions"][index].append((delta, wcl_phases.health_at(curve, delta)))
        phase_report["names"] = names
        return {}

    return wcl_phases.phase_bounds(phases, curve, by_ability, transitions)


def split_by_phase(stats, by_ability, bounds, phase_count: int):
    """Repartit les casts par phase et recompte les deltas depuis chaque borne."""
    for ability, times in by_ability.items():
        per_phase = defaultdict(list)
        for time in times:
            index = wcl_phases.phase_of(bounds, phase_count, time)
            if index is not None:
                per_phase[index].append(time)
        for index, phase_times in per_phase.items():
            entry = stats[ability]["phases"][index]
            entry["firsts"].append(round(phase_times[0] - bounds[index], 2))
            entry["intervals"].extend(deltas(phase_times))


def measure(firsts, intervals):
    """Mediane des deltas + dispersion, la brique commune pull / phase."""
    first = statistics.median(firsts)
    first_stdev = statistics.pstdev(firsts) if len(firsts) > 1 else 0.0
    interval = statistics.median(intervals) if len(intervals) >= MIN_SAMPLES else None
    interval_stdev = statistics.pstdev(intervals) if len(intervals) > 1 else 0.0
    return {
        "time": round(first, 1),
        "timeStdev": round(first_stdev, 2),
        "repeatInterval": round(interval, 1) if interval else None,
        "intervalStdev": round(interval_stdev, 2),
        "samples": len(firsts),
    }


def phase_hint(phase_rows):
    """Phase (>= 2) qui concentre les observations, ou None si elles se partagent.

    Sert uniquement a nommer une piste dans un commentaire. Une majorite franche
    est une indication ; une repartition equilibree n'en est pas une, et on
    prefere alors ne rien nommer plutot que de designer au hasard.
    """
    if not phase_rows:
        return None
    total = sum(row["samples"] for row in phase_rows.values())
    late = {index: row for index, row in phase_rows.items() if index >= 2}
    if not total or not late:
        return None
    index, row = max(late.items(), key=lambda item: item[1]["samples"])
    return index if row["samples"] / total >= PHASE_HINT_SHARE else None


def summarise(stats, min_reports: int):
    rows = []
    for ability, entry in stats.items():
        firsts = entry["firsts"]
        if len(firsts) < min_reports:
            continue
        row = measure(firsts, entry["intervals"])
        row["spellId"] = ability
        row["name"] = entry.get("name")
        cast_times = entry.get("castTimes") or []
        row["castTime"] = round(statistics.median(cast_times), 2) if cast_times else None
        begin_firsts = entry.get("beginFirsts") or []
        row["beginTime"] = (round(statistics.median(begin_firsts), 1)
                            if len(begin_firsts) >= min_reports else None)

        row["phases"] = {
            index: measure(data["firsts"], data["intervals"])
            for index, data in sorted(entry.get("phases", {}).items())
            if len(data["firsts"]) >= min_reports
        }

        # Un premier cast disperse alors que la cadence reste serree ne veut pas
        # dire "timing aleatoire" : ca veut dire que le sort attend quelque chose
        # — une phase — avant de partir, puis tourne comme une horloge. Le
        # generateur le signale (`-- TODO phase ?` + `provisional`) au lieu de le
        # noyer dans `variable`, qui dirait le contraire de ce qu'on a mesure.
        tight_cadence = (row["repeatInterval"] is not None
                         and row["intervalStdev"] <= PHASE_INTERVAL_STDEV)
        row["phaseGated"] = row["timeStdev"] > VARIABLE_STDEV and tight_cadence
        row["phaseHint"] = phase_hint(row["phases"]) if row["phaseGated"] else None
        row["variable"] = (not row["phaseGated"]
                           and max(row["timeStdev"], row["intervalStdev"]) > VARIABLE_STDEV)

        rows.append(row)
    rows.sort(key=lambda row: row["time"])
    return rows


# ----------------------------------------------------------------------------
# Fusion avec le fichier existant
# ----------------------------------------------------------------------------
# Ce que les logs mesurent, et donc ce qu'une regeneration a le droit de
# reecrire. Tout le reste d'un timer — trigger, phase, setPhase, seuil, libelle,
# warnBefore — est ecrit a la main : c'est de la structure, pas une mesure.
MEASURED_FIELDS = ("time", "repeatInterval", "variable")

# Triggers pour lesquels un `time` veut dire quelque chose. Ailleurs (CAST,
# AURA, EMOTE, DEATH) le champ est mort et doit disparaitre.
TIME_TRIGGERS = ("PULL", "PHASE")

# Ordre d'emission des champs, pour que deux regenerations du meme fichier
# donnent le meme diff. Les champs inconnus suivent, tries : un champ ajoute au
# format plus tard sort quand meme, il est juste mal place.
FIELD_ORDER = (
    "trigger", "time", "phase", "phases", "spellId", "castStart",
    "threshold", "pattern", "npcId", "on", "event",
    "name", "difficulties", "repeatInterval", "warnBefore", "once",
    "announce", "countdown", "flash", "bar", "variable",
    "testTime", "color", "icon", "key", "provisional",
)

# Ordre d'emission d'une entree de `phases`. Meme raison.
PHASE_FIELD_ORDER = (
    "name", "trigger", "time", "threshold", "spellId", "castStart",
    "event", "pattern", "npcId", "alert", "difficulties",
    "warnBefore", "bar", "color", "testTime", "provisional",
)


def lua_array(table):
    """Partie tableau d'une table parsee (cles 1..n), dans l'ordre."""
    out, index = [], 1
    while index in table:
        out.append(table[index])
        index += 1
    return out


def lua_number(value):
    if isinstance(value, float) and not math.isfinite(value):
        raise ValueError("nombre Lua non serialisable : %r" % (value,))
    if isinstance(value, float) and value == int(value):
        return str(int(value))
    return repr(value)


def ordered_keys(table, order):
    """Cles de `table` : celles de `order` d'abord, le reste trie derriere."""
    keys = [key for key in order if key in table]
    # Cles mixtes (`{ 1, x = 1 }`) : int et str ne se comparent pas en Python 3.
    return keys + sorted((key for key in table if key not in order),
                         key=lambda key: (isinstance(key, str), str(key) if isinstance(key, str) else key))


LUA_IDENTIFIER = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
LUA_RESERVED = frozenset((
    "and", "break", "do", "else", "elseif", "end", "false", "for", "function",
    "goto", "if", "in", "local", "nil", "not", "or", "repeat", "return", "then",
    "true", "until", "while",
))
# Une seule definition de l'echappement, partagee avec bossmod_extract.
lua_string = lua_table.lua_string


def lua_key(key) -> str:
    if not isinstance(key, str):
        return "[%s]" % lua_number(key)
    if LUA_IDENTIFIER.match(key) and key not in LUA_RESERVED:
        return key
    return "[%s]" % lua_string(key)


def lua_value(value, order=()):
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return lua_number(value)
    if isinstance(value, str):
        return lua_string(value)
    if value is None:
        return "nil"
    if isinstance(value, dict):
        items = lua_array(value)
        if items and len(items) == len(value):
            return "{ %s }" % ", ".join(lua_value(item, order) for item in items)
        parts = []
        for key in ordered_keys(value, order):
            parts.append("%s = %s" % (lua_key(key), lua_value(value[key], order)))
        return "{ %s }" % ", ".join(parts)
    raise TypeError("valeur Lua non serialisable : %r" % (value,))


def read_existing(path: Path, npc_id: int):
    """Retourne la def du boss deja presente dans `path`, ou None.

    Un fichier illisible n'est jamais ecrase en silence : l'appelant remonte
    l'erreur. Perdre des phases ecrites a la main sur une regression du parseur
    serait exactement ce que cette fusion existe pour empecher.
    """
    if not path.exists():
        return None
    text = path.read_text(encoding="utf-8")
    match = re.search(r"ns\.BossTimerData\s*\[\s*%d\s*\]\s*=\s*" % npc_id, text)
    if match is None:
        return None
    parser = lua_table.Parser(text)
    parser.pos = match.end()
    try:
        return parser.parse_value()
    except lua_table.LuaSyntaxError:
        raise
    except Exception as exc:
        # Un fichier tronque sort du parseur en IndexError, pas en
        # LuaSyntaxError. Tout ce qui rate se lit pareil ici — "je ne sais pas
        # relire ce fichier" — et doit emprunter le meme chemin, celui qui
        # refuse d'ecrire, plutot que de remonter en traceback.
        raise lua_table.LuaSyntaxError(
            "%s (offset %d)" % (exc.__class__.__name__, parser.pos)) from exc


def has_foreign_content(path: Path) -> bool:
    """Fichier non vide qu'une ecriture sans fusion ferait disparaitre."""
    try:
        return path.is_file() and bool(path.read_text(encoding="utf-8").strip())
    except (OSError, UnicodeDecodeError):
        return True


def applied_measure(timer: dict, row):
    """Mesure qui s'applique a ce timer, et son origine.

    Un timer `PHASE` compte depuis l'entree dans sa phase : il ne peut recevoir
    que la mesure prise depuis cette borne-la, quand le log a permis de la
    situer. Un timer restreint a une phase (`phase = n`) prend lui aussi la
    mesure de cette phase : sinon sa cadence melange deux phases. Flame Breath
    revient toutes les 25 s en P1 puis toutes les 25 s en P3, mais l'ecart entre
    le dernier cast de la P1 et le premier de la P3 est un trou de 70 s, pas un
    intervalle — compte dans le tas, il fait passer un timer parfaitement regulier
    pour du non deterministe.

    Cette fonction est le seul endroit ou ce choix se fait : la fusion et le
    commentaire emis doivent parler de la meme mesure, sinon le fichier documente
    autre chose que ce qu'il porte.
    """
    if row is None:
        return None, None
    measured = (row.get("phases") or {}).get(timer.get("phase"))
    if timer.get("trigger") == "PHASE":
        # Sans borne situee, rien ne s'applique : son `time` reste ecrit a la main.
        return (measured, "phase %s" % timer.get("phase")) if measured else (None, None)
    if measured is not None:
        return measured, "phase %s" % timer.get("phase")
    return row, "pull"


def merge_timer(existing: dict, row):
    """Reecrit les champs mesures d'un timer, conserve tout le reste."""
    merged = dict(existing)
    if row is None:
        return merged

    trigger = merged.get("trigger", "PULL")
    source, origin = applied_measure(merged, row)
    # `source` peut etre la mesure globale : ce qui distingue les deux cas, c'est
    # l'origine, pas la presence d'une mesure.
    from_phase = origin is not None and origin != "pull"

    # Les deltas sont mesures sur la FIN de l'incantation (`cast`). Un timer
    # `castStart` vise son debut : on retire la duree d'incantation mesuree.
    shift = row.get("castTime") or 0.0 if merged.get("castStart") else 0.0

    if trigger == "PULL":
        # Ce qu'on mesure est un delta depuis le pull : ca ne s'ecrit que dans
        # un timer qui compte depuis le pull. La phase 1 commence au pull, donc
        # sa mesure a la meme origine — elle est juste mieux isolee.
        if merged.get("castStart") and not from_phase and row.get("beginTime") is not None:
            # Premier begincast mesure directement : juste meme si la premiere
            # incantation a ete coupee (le premier cast serait l'incantation
            # suivante, un intervalle plus tard).
            merged["time"] = row["beginTime"]
        else:
            merged["time"] = max(0.0, round(source["time"] - shift, 1))
        if row.get("phaseGated") and not from_phase:
            # Mesure suspecte : le sort a l'air d'attendre une phase. On garde
            # le chiffre — c'est le meilleur qu'on ait — mais le timer reste
            # provisoire et le commentaire emis dit quoi verifier.
            merged["provisional"] = True
        else:
            merged.pop("provisional", None)
    elif trigger == "PHASE":
        # Compte depuis l'entree dans sa phase. Quand la borne a pu etre situee
        # dans le log (seuil de vie rejoue, cast declencheur, `phaseTransitions`),
        # le delta est mesurable et le timer cesse d'etre provisoire. Sinon son
        # `time` reste celui ecrit a la main : y ecrire le delta depuis le pull
        # donnerait un chiffre precis et faux. Un meme sort porte souvent un
        # timer par phase (Flame Breath en P1 et en P3) : c'est cette distinction
        # qui empeche la mesure de la P1 d'ecraser le timing de la P3.
        if source is not None:
            merged["time"] = max(0.0, round(source["time"] - shift, 1))
            merged.pop("provisional", None)
    else:
        merged.pop("time", None)

    # Cadence et dispersion viennent de la meme mesure que le `time` : melanger
    # une cadence de phase et une dispersion globale ferait dire au fichier le
    # contraire de ce qu'on a mesure.
    # Timer PHASE dont la borne manque : sa cadence n'est pas mesurable a part,
    # on retombe sur la mesure globale — c'est la seule qu'on ait.
    # Seuls PULL, PHASE et CAST portent une cadence mesuree depuis ce delta : sur
    # un trigger AURA / HEALTH / EMOTE / DEATH le champ n'a pas ce sens.
    if trigger not in ("PULL", "PHASE", "CAST"):
        return merged
    cadence = source or row
    if cadence["repeatInterval"]:
        merged["repeatInterval"] = cadence["repeatInterval"]
    if is_variable(cadence):
        merged["variable"] = True
    else:
        merged.pop("variable", None)
    return merged


def is_variable(source) -> bool:
    """Timing non deterministe : les deux dispersions sont larges.

    Sur la mesure globale le drapeau est deja calcule (il tient compte de la
    piste "phase") ; sur une mesure de phase il se recalcule ici, sur les seuls
    chiffres de cette phase.
    """
    if "variable" in source:
        return source["variable"]
    return max(source["timeStdev"], source["intervalStdev"]) > VARIABLE_STDEV


def new_timer(row):
    timer = {"trigger": "PULL", "time": row["time"], "spellId": row["spellId"], "bar": True}
    if row["repeatInterval"]:
        timer["repeatInterval"] = row["repeatInterval"]
    if row["variable"]:
        timer["variable"] = True
    if row.get("phaseGated"):
        timer["provisional"] = True
    return timer


def merge_timers(existing_timers, rows):
    """Retourne [(timer, row|None), ...] : l'ordre du fichier existant d'abord.

    Conserver l'ordre plutot que retrier par `time` garde les diffs lisibles
    d'un passage a l'autre. Les sorts jamais vus jusqu'ici arrivent a la fin,
    la ou on les remarque.
    """
    by_spell = {row["spellId"]: row for row in rows}
    merged, seen = [], set()

    for timer in existing_timers:
        spell = timer.get("spellId")
        row = by_spell.get(spell) if spell is not None else None
        if row is not None:
            seen.add(spell)
        merged.append((merge_timer(timer, row), row))

    for row in rows:
        if row["spellId"] not in seen:
            merged.append((new_timer(row), row))

    return merged


def merge_header(args, existing, proposed_phases=None):
    """Champs de tete du boss : la CLI tranche, l'existant comble le reste.

    Un tableau `phases` deja present passe par ici sans y toucher : c'est le
    champ le plus manuel du format — la mecanique du combat, pas une mesure — et
    donc celui qu'une regeneration ne doit surtout pas perdre. Une proposition
    n'est ecrite que dans le cas ou il n'y en a aucun, et chaque entree proposee
    porte `provisional = true` : elle demande une relecture, elle ne la remplace
    pas.
    """
    header = dict(existing) if existing else {}
    header.pop("timers", None)
    # L'existant gagne : le nom affiche et la nature sont edites a la main, et un
    # defaut de CLI ne doit pas les ecraser.
    header["name"] = header.get("name") or args.boss
    if not (args.kind or header.get("kind")):
        # Le kind pilote le filtre de sync PULL du module : un donjon ecrit
        # "raid" par defaut se ferait refuser hors raid. Le defaut se dit.
        print("--kind absent : kind = \"raid\" par defaut (donjon : --kind dungeon, "
              "boss du monde : --kind world)", file=sys.stderr)
    header["kind"] = args.kind or header.get("kind") or "raid"
    if args.encounter:
        header["encounterId"] = args.encounter
    if args.zone:
        header["zone"] = args.zone
    if "flavors" not in header:
        header["flavors"] = {args.flavor: True}
    if proposed_phases and not header.get("phases"):
        header["phases"] = {index: phase for index, phase in enumerate(proposed_phases, 1)}
    return header


# ----------------------------------------------------------------------------
# Emission Lua
# ----------------------------------------------------------------------------

HEADER_ORDER = (
    "name", "kind", "encounterId", "instanceId", "npcIds", "flavors", "zone",
    "inactivity", "wipeGrace", "idleTimeout", "phases", "provisional",
)


def render_timer(timer, row, merged_existing: bool):
    lines = []
    if row is not None:
        source, origin = applied_measure(timer, row)
        if source is not None:
            lines.append(
                "        -- %d log(s), sigma %s %ss / interval %ss"
                % (source["samples"], origin, source["timeStdev"],
                   source["intervalStdev"])
            )
            if timer.get("castStart") and row.get("castTime"):
                lines.append("        -- castStart : debut d'incantation, %ss avant le cast"
                             % row["castTime"])
        else:
            # Timer PHASE dont la borne n'a pas ete situee : le dire, plutot que
            # d'afficher la dispersion depuis le pull, qui ne le concerne pas.
            lines.append(
                "        -- phase %s non situee dans ces logs : `time` reste ecrit"
                " a la main" % timer.get("phase", "?")
            )
        if row.get("phaseGated") and origin == "pull" and timer.get("trigger") == "PULL":
            # Le generateur signale, il ne tranche pas : convertir en `PHASE`
            # demande de savoir QUELLE phase, ce qu'un delta depuis le pull ne
            # dit pas. Il dit en revanche precisement pourquoi il doute.
            hint = (" — vu surtout en phase %d" % row["phaseHint"]) if row.get("phaseHint") else ""
            lines.append(
                "        -- TODO phase ? premier cast disperse (sigma %ss) mais cadence"
                " serree (sigma %ss)%s" % (row["timeStdev"], row["intervalStdev"], hint)
            )
    elif merged_existing:
        what = ("spell %d absent des logs de ce passage" % timer["spellId"]
                if timer.get("spellId") else "entree ecrite a la main")
        lines.append("        -- conserve : %s" % what)

    keys = ordered_keys(timer, FIELD_ORDER)
    width = max(len(k) for k in keys) if keys else 0

    lines.append("        {")
    for key in keys:
        lines.append("            %-*s = %s," % (width, key, lua_value(timer[key])))
    lines.append("        },")
    return lines


def render_lua(args, header, timers, encounter_name: str, used_reports: int) -> str:
    merged_existing = any(row is None for _, row in timers)
    lines = [
        "-- %s — flavor %s (npcId %d)" % (clean_text(args.boss), clean_text(args.flavor),
                                      args.npc_id),
        "--",
        "-- GENERE PAR tools/wcl-ingest/wcl_ingest.py — mediane des deltas mesures.",
        "-- Rencontre WCL : %s | logs retenus : %d" % (clean_text(encounter_name or "?"), used_reports),
        "-- Les timers marques `variable` ont un ecart-type eleve : mecanique non",
        "-- deterministe, la barre s'affiche comme incertaine.",
        "--",
        "-- Un timer PHASE compte depuis l'entree dans sa phase : il n'est mesure que",
        "-- si cette borne a pu etre situee dans le log (seuil de vie rejoue, cast",
        "-- declencheur, phaseTransitions). Sinon son `time` reste ecrit a la main et",
        "-- il reste `provisional`. Meme mot sur une phase : entree proposee, a relire.",
        "-- `-- TODO phase ?` marque un sort dont le premier cast se disperse alors que",
        "-- sa cadence est serree : la signature d'un sort qui attend une phase.",
        "--",
        "-- Regeneration : `repeatInterval`, `variable`, `provisional` et le `time`",
        "-- mesure sont reecrits ; `time` est retire d'un timer CAST/HEALTH ;",
        "-- `encounterId` et `zone` prennent la valeur de --encounter / --zone si",
        "-- donnes. Phases, seuils, libelles, annonces et tout autre champ ecrit a la",
        "-- main dans la table du boss sont conserves. Les commentaires et tout code",
        "-- hors de cette table sont regeneres : ne rien ecrire a la main en dehors.",
        "",
        "local _, ns = ...",
        "",
        "ns.BossTimerData[%d] = {" % args.npc_id,
    ]

    keys = ordered_keys(header, HEADER_ORDER)
    width = max([len(k) for k in keys] + [len("timers")])
    for key in keys:
        if key == "phases":
            # Une phase par ligne : c'est la mecanique du combat, ca se relit et
            # ca se corrige a la main, pas sur une ligne de 200 colonnes.
            lines.append("    %-*s = {" % (width, "phases"))
            for phase in lua_array(header["phases"]):
                lines.append("        %s," % lua_value(phase, PHASE_FIELD_ORDER))
            lines.append("    },")
        else:
            lines.append("    %-*s = %s," % (width, key, lua_value(header[key])))

    lines.append("    %-*s = {" % (width, "timers"))
    for timer, row in timers:
        lines.extend(render_timer(timer, row, merged_existing))
    lines += ["    },", "}", ""]

    encounter_id = header.get("encounterId")
    if encounter_id:
        lines.append("-- ENCOUNTER_START livre un encounterID, pas un npcId.")
        lines.append("ns.BossTimerEncounter[%d] = %d" % (encounter_id, args.npc_id))
        lines.append("")
    return "\n".join(lines)


# ----------------------------------------------------------------------------
# CLI
# ----------------------------------------------------------------------------

def parse_args(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    # Les diagnostics ne decrivent aucune ingestion : leur imposer --npc-id,
    # --boss et le reste en ferait des outils qu'on ne peut pas lancer quand on
    # en a justement besoin, c'est-a-dire avant de savoir quoi ingerer. C'est
    # meme le sens de --list-fights, qui sert a TROUVER un de ces arguments.
    DIAGNOSTICS = ("--whoami", "--list-fights")
    given = sys.argv[1:] if argv is None else argv
    needed = not any(arg.split("=")[0] in DIAGNOSTICS for arg in given)
    parser.add_argument("--report", action="append", default=[], metavar="CODE[:FIGHT]",
                        help="log a analyser, repetable. CODE seul : les combats de boss du rapport, avec --encounter obligatoire pour choisir le boss")
    parser.add_argument("--encounter", type=int, help="encounterID WCL : decouverte automatique des logs ; avec --report CODE, "
                             "filtre ce rapport sur ce boss (un CODE:FIGHT explicite n'est pas filtre)")
    parser.add_argument("--partition", type=int, help="partition WCL (une par version/saison)")
    parser.add_argument("--npc-id", type=int, required=needed, help="npcId du boss, cle du fichier de data")
    parser.add_argument("--flavor", required=needed, choices=FLAVORS)
    parser.add_argument("--raid", required=needed, help="dossier de zone (raid, donjon ou zone de monde), ex. Onyxias_Lair")
    parser.add_argument("--kind", choices=["raid", "dungeon", "world"],
                        help="nature de la rencontre : raid (defaut pour un nouveau fichier), dungeon ou world (world boss) ; absent, garde celui du fichier existant")
    parser.add_argument("--zone", help="nom de zone affiche par /mbs boss list")
    parser.add_argument("--boss", required=needed, help="nom du boss (affichage + nom de fichier)")
    parser.add_argument("--limit", type=int, default=10, help="nombre de logs (defaut 10)")
    parser.add_argument("--min-reports", type=int, default=2,
                        help="nombre minimum de logs ou un sort doit apparaitre (defaut 2)")
    parser.add_argument("--out", help="chemin de sortie (defaut : Modules/BossTimer/Data/<flavor>/<raid>/<boss>.lua)")
    parser.add_argument("--replace", action="store_true",
                        help="ecrase le fichier existant au lieu de le fusionner "
                             "(perd phases, seuils et libelles ecrits a la main)")
    parser.add_argument("--no-phases", dest="phases", action="store_false",
                        help="n'essaie pas de situer les bornes de phase : les timers "
                             "PHASE gardent leur `time` ecrit a la main et aucune "
                             "proposition n'est faite. Economise les requetes de degats.")
    parser.add_argument("--user-auth", action="store_true",
                        help="s'authentifie comme UTILISATEUR (endpoint /user) au lieu "
                             "de la cle applicative : seule facon de lire les rapports "
                             "archives (plus de 2 ans), et demande un compte abonne. "
                             "Ouvre le navigateur une fois, puis reutilise le jeton cache.")
    parser.add_argument("--site", default=DEFAULT_SITE,
                        help="site WarcraftLogs qui heberge les rapports (defaut %s, "
                             "le site retail). Un rapport Classic se lit sur le domaine "
                             "de son URL : ex. --site classic.warcraftlogs.com" % DEFAULT_SITE)
    parser.add_argument("--auth-port", type=int, default=DEFAULT_REDIRECT_PORT,
                        help="port d'ecoute de la redirection OAuth (defaut %d). Doit "
                             "correspondre a la redirect URL enregistree sur le client API."
                             % DEFAULT_REDIRECT_PORT)
    parser.add_argument("--list-fights", metavar="CODE",
                        help="diagnostic : liste les combats du rapport CODE avec leur "
                             "fightID, puis sort. C'est le nombre a mettre apres les "
                             "deux-points dans --report CODE:FIGHT.")
    parser.add_argument("--whoami", action="store_true",
                        help="diagnostic : affiche le compte associe au jeton et sort. "
                             "Implique --user-auth. Un compte affiche prouve que "
                             "l'autorisation porte bien les scopes ; si les archives "
                             "restent refusees ensuite, c'est l'abonnement qui est en cause.")
    parser.add_argument("--dry-run", action="store_true", help="affiche les stats sans ecrire de fichier")
    parser.add_argument("-v", "--verbose", action="store_true")
    add_source_arguments(parser)
    return parser.parse_args(argv)


def report_phases(phase_report, existing_phases, used: int, args):
    """Rend compte des bornes situees, et propose un `phases` s'il n'y en a pas.

    Ce que l'operateur doit pouvoir lire en une ligne : est-ce que cette passe a
    rendu les timers PHASE mesurables, ou est-ce qu'ils restent ecrits a la main.
    Une phase situee dans deux logs sur dix ne vaut pas une phase situee partout,
    et le silence sur ce point ferait passer une mesure fragile pour un fait.
    """
    if not args.phases:
        return None

    # Une phase HEALTH ne se situe que sur la courbe de vie : dire combien de
    # logs l'ont fournie, sinon un echec de la courbe passe pour des phases
    # simplement absentes du log.
    if phase_report["asked"]:
        print("courbe de vie du boss : %d/%d log(s)%s" % (
            phase_report["curve"], phase_report["asked"],
            "" if phase_report["curve"] else
            " — aucune : les seuils de vie (phases HEALTH) ne peuvent pas etre situes"))

    if existing_phases:
        situated = phase_report["situated"]
        if not situated:
            print("aucune borne de phase situee : les timers PHASE gardent leur "
                  "`time` ecrit a la main.")
            return None
        detail = ", ".join("phase %d dans %d/%d log(s)" % (index, situated[index], used)
                           for index in sorted(situated) if index >= 2)
        print("bornes de phase situees : %s." % (detail or "phase 1 seulement (le pull)"))
        return None

    samples = phase_report["transitions"]
    if not samples:
        return None

    proposed, notes = wcl_phases.propose_phases(samples, phase_report.get("names"))
    if len(proposed) < 2:
        return None
    print("aucun tableau `phases` dans le fichier : %d phase(s) proposee(s) depuis "
          "phaseTransitions, marquees `provisional` — a relire avant de s'en servir."
          % (len(proposed) - 1))
    for note in notes:
        print(clean_text(note))
    return proposed


def resolve_out(args) -> Path:
    if args.out:
        return Path(args.out)
    # Les fichiers livres nomment raid et boss avec des `_` (Lord_Kazzak.lua) :
    # "Lord Kazzak" ne doit pas creer un second fichier pour le meme npcId.
    raid, boss = (re.sub(r"\s+", "_", value.strip()) for value in (args.raid, args.boss))
    return REPO_ROOT / "Modules/BossTimer/Data" / args.flavor / raid / ("%s.lua" % boss)


def main(argv=None) -> int:
    args = parse_args(argv)
    hint = site_hint(args.flavor, args.site)
    if hint:
        print(hint, file=sys.stderr)

    # Avant tout le reste : les diagnostics ne decrivent aucune ingestion, ils ne
    # doivent toucher ni au fichier de sortie ni aux arguments qui le nomment.
    if args.list_fights:
        try:
            token = connect(args)
            title, fights = fetch_fights(token, args.list_fights)
        except WCLError as exc:
            print(exc, file=sys.stderr)
            return 2
        if not fights:
            print("aucun combat dans ce rapport.", file=sys.stderr)
            return 2
        print("%s — %d combat(s) :" % (clean_text(title or args.list_fights), len(fights)))
        for fight in fights:
            duration = (float(fight.get("endTime") or 0) - float(fight.get("startTime") or 0)) / 1000.0
            # L'encounterID separe un boss du trash : a 0, ce n'est pas une
            # rencontre, et un fightID qui pointe la ne donnera jamais rien.
            kind = "boss" if fight.get("encounterID") else "trash"
            print("  --report %s:%-4s %-28s %-6s %5.0f s%s"
                  % (args.list_fights, clean_text(fight.get("id")),
                     clean_text(fight.get("name") or "?"),
                     kind, duration, "  (kill)" if fight.get("kill") else ""))
        return 0

    if args.whoami:
        if args.offline:
            print("--whoami interroge l'API : incompatible avec --offline.", file=sys.stderr)
            return 2
        try:
            client_id, client_secret = load_credentials()
            token = authenticate(client_id, client_secret, True, args.auth_port, args.site)
            user = fetch_current_user(token)
        except WCLError as exc:
            print(exc, file=sys.stderr)
            return 2
        if not user:
            print("Le jeton ne represente aucun compte : l'autorisation n'a pas "
                  "accorde les scopes attendus (%s). Supprime %s et recommence."
                  % (" ".join(SCOPES), TOKEN_CACHE_NAME), file=sys.stderr)
            return 2
        print("compte  : %s (id %s)" % (clean_text(user.get("name", "?")),
                                       clean_text(user.get("id", "?"))))
        granted = token_scopes(token)
        print("scopes  : %s" % (" ".join(granted) if granted else "(illisibles)"))
        missing = [s for s in SCOPES if s not in granted]
        if granted and missing:
            print("manquant: %s — reautorise apres avoir supprime %s"
                  % (" ".join(missing), TOKEN_CACHE_NAME))
        elif granted:
            print("Les scopes sont complets. Si un rapport archive reste refuse, "
                  "c'est un droit du COMPTE qui manque, pas l'autorisation : "
                  "verifie que %s est bien l'abonne, en ouvrant un de ces rapports "
                  "sur le site." % clean_text(user.get("name", "?")))
        return 0

    out = resolve_out(args)

    # Relu avant le moindre appel API : un fichier qu'on ne sait pas relire doit
    # arreter le passage tout de suite, pas apres dix requetes et juste avant de
    # l'ecraser.
    existing = None
    if not args.replace:
        try:
            existing = read_existing(out, args.npc_id)
        except lua_table.LuaSyntaxError as exc:
            print("%s est illisible (%s) : corrige-le, ou passe --replace pour "
                  "repartir de zero en acceptant de perdre ce qu'il contient."
                  % (out, exc), file=sys.stderr)
            return 2
        if existing is None and has_foreign_content(out):
            print("%s existe mais ne contient pas ns.BossTimerData[%d] : refus de "
                  "l'ecraser, passe --replace pour le remplacer." % (out, args.npc_id),
                  file=sys.stderr)
            return 2
        if existing is not None and not isinstance(existing, dict):
            print("%s : ns.BossTimerData[%d] n'est pas une table." % (out, args.npc_id),
                  file=sys.stderr)
            return 2

    try:
        for item in args.report:
            parse_report_arg(item)   # format verifie avant toute connexion (OAuth)
        token = connect(args)
    except WCLError as exc:
        print(exc, file=sys.stderr)
        return 2

    try:
        encounter_name, reports = resolve_reports(token, args, need_encounter=True)
    except WCLError as exc:
        print(exc, file=sys.stderr)
        return 2

    if not reports:
        print("aucun log a analyser : passe --report CODE[:FIGHT] ou --encounter <id>.", file=sys.stderr)
        return 2

    existing_phases = lua_array(existing.get("phases") or {}) if existing else []

    print(f"analyse de {len(reports)} log(s)...")
    stats, used, phase_report = collect(token, reports, args.npc_id, args.verbose,
                                        existing_phases, args.phases)
    line = rate_limit_line(token)
    if line:
        print(line)
    for reason, count in sorted(phase_report["dropped"].items()):
        print("evenements ecartes : %d (%s)" % (count, reason), file=sys.stderr)
    if used == 0:
        print("aucun log exploitable : voir les causes ci-dessus par log (rapport introuvable "
              "-> --site ; aucun cast du boss -> --npc-id).", file=sys.stderr)
        return 1

    rows = summarise(stats, args.min_reports)
    rare = sorted(spell for spell, entry in stats.items()
                  if len(entry["firsts"]) < args.min_reports)
    if rare:
        print("%d sort(s) ecarte(s), vus dans moins de %d log(s) : %s"
              % (len(rare), args.min_reports,
                 ", ".join("%s (%s)" % (spell, clean_text(stats[spell].get("name") or "?"))
                           for spell in rare)))
    if not rows:
        print("aucun sort retenu : baisse --min-reports.", file=sys.stderr)
        return 1

    proposed = report_phases(phase_report, existing_phases, used, args)

    existing_timers = lua_array(existing.get("timers") or {}) if existing else []
    if existing_timers:
        kept = sum(1 for timer, row in merge_timers(existing_timers, rows) if row is None)
        print("fusion avec %s : %d timer(s) existant(s), %d conserve(s) tel(s) quel(s)."
              % (out, len(existing_timers), kept))

    print(f"{len(rows)} sort(s) retenu(s) sur {used} log(s) :")
    for row in rows:
        flag = " [variable]" if row["variable"] else ""
        if row["phaseGated"]:
            hint = f" {row['phaseHint']} ?" if row["phaseHint"] else ""
            flag = f" [TODO phase{hint}]"
        interval = f", toutes les {row['repeatInterval']}s" if row["repeatInterval"] else ""
        measured = "".join(f", phase {index} +{data['time']}s"
                           for index, data in sorted(row["phases"].items()) if index >= 2)
        name = clean_text(row.get("name") or "?")
        print(f"  spell {row['spellId']:>7} {name} : pull +{row['time']}s{interval}{measured}"
              f" ({row['samples']} log(s)){flag}")

    lua = render_lua(args, merge_header(args, existing, proposed),
                     merge_timers(existing_timers, rows), encounter_name, used)
    if args.dry_run:
        print()
        print(lua)
        return 0

    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(lua, encoding="utf-8")
    print(f"\necrit : {out}")
    print("Pense a relancer tools/gen-toc.sh pour inscrire le fichier dans les .toc.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
