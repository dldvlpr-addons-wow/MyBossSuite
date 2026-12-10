-- tests/run_forever_raids.lua
-- Simulation des raids WoW Forever avec la VRAIE data du depot (Onyxia, Hyjal
-- Summit, Barrow Deeps), dans le client Forever simule (combat log illisible,
-- valeurs secretes). Pour chaque boss : pull par ENCOUNTER_START, barres a
-- l'heure mesuree, timers declenches, fin de rencontre propre. Puis le repli
-- par unite boss1 quand l'encounterID est inconnu, et les ancres deplacables.
--   lua5.1 tests/run_forever_raids.lua

package.path = "tests/?.lua;" .. package.path
require("wow_mock")

local passed, failed = 0, 0
local function say(line) io.write(line, "\n") end
local function suite(name) say("\n== " .. name) end
local function ok(condition, label)
    if condition then passed = passed + 1
    else failed = failed + 1; say("  FAIL " .. label) end
end
local function equal(actual, expected, label)
    ok(actual == expected,
        ("%s (attendu %s, obtenu %s)"):format(label, tostring(expected), tostring(actual)))
end

local errors = {}
_G.geterrorhandler = function()
    return function(err) errors[#errors + 1] = tostring(err) end
end
local function noErrors(label)
    ok(#errors == 0, label .. (#errors > 0 and (" : " .. errors[1]) or ""))
    for i = #errors, 1, -1 do errors[i] = nil end
end

Mock.InstallTimerAPI(true)
Mock.InstallForever()

-- Fichiers dans l'ordre du .toc Forever : moteur puis data, comme en jeu.
local FILES = {}
for line in io.lines("MyBossSuite_Camelot.toc") do
    if line:match("%.lua%s*$") and not line:match("^#") then
        FILES[#FILES + 1] = line:gsub("\\", "/"):gsub("%s+$", "")
    end
end
local DATA_DIRS = { "Onyxias_Lair", "Hyjal_Summit", "Barrow_Deeps" }

local ns = {}
for _, file in ipairs(FILES) do
    assert(loadfile(file))("MyBossSuite", ns)
end
Mock.FireEvent("ADDON_LOADED", "MyBossSuite")
Mock.FireEvent("PLAYER_LOGIN")

local boss = ns:GetModule("bossTimer")
local generic = ns.Bars.groups["BossTimer_GenericBar"]
local fired = {}
ns.EventBus:On("BOSS_TIMER_FIRED", function(def) fired[def] = (fired[def] or 0) + 1 end)
-- Annonces plein ecran : texte et sous-titre ("dans 5s" pour la pre-alerte).
local announced = {}
local announce = boss.Announce
boss.Announce = function(self, text, opts)
    announced[#announced + 1] = { text = text, subtitle = opts and opts.subtitle,
                                  quiet = opts and opts.quiet, at = GetTime() }
    return announce(self, text, opts)
end
-- Annonce de ce texte (et sous-titre) a l'instant attendu, au pas du mock pres.
local function Announced(text, subtitle, at)
    for _, entry in ipairs(announced) do
        if entry.text == text and (subtitle == nil or entry.subtitle == subtitle)
                and (at == nil or math.abs(entry.at - at) <= 0.6) then
            return entry
        end
    end
end

-- Les boss des trois raids, pris dans la data chargee.
local raids = {}
for _, file in ipairs(FILES) do
    for _, dir in ipairs(DATA_DIRS) do
        if file:find("/" .. dir .. "/", 1, true) then raids[#raids + 1] = file end
    end
end

suite("Data chargee par le .toc Forever")
equal(#raids, 19, "19 fichiers de boss (Onyxia, Hyjal Summit, Barrow Deeps)")

local entries = {}
for npcId, def in pairs(ns.BossTimerData) do
    if def.zone == "Onyxia's Lair" or def.zone == "Hyjal Summit" or def.zone == "Barrow Deeps" then
        entries[#entries + 1] = npcId
    end
end
table.sort(entries)
equal(#entries, 19, "19 rencontres inscrites")

Mock.instance.type = "raid"

-- Un nom unique par sort : sans lui le libelle vaut "?" pour tous les timers
-- et une pre-alerte manquante passerait inapercue.
for _, npcId in ipairs(entries) do
    for _, timer in ipairs(ns.BossTimerData[npcId].timers) do
        if timer.spellId then Mock.spells[timer.spellId] = { name = "S" .. timer.spellId } end
    end
end

suite("Pull de chaque boss par ENCOUNTER_START")
for _, npcId in ipairs(entries) do
    local def = ns.BossTimerData[npcId]
    local name = def.name
    wipe(fired)
    wipe(announced)
    Mock.units.boss1 = { guid = ("Creature-0-1-2-3-%d-000001"):format(npcId), name = name,
                         health = 100, healthMax = 100, combat = true }
    local pullAt = GetTime()
    Mock.FireEvent("ENCOUNTER_START", def.encounterId, name, 9, 20)
    Mock.FireEvent("INSTANCE_ENCOUNTER_ENGAGE_UNIT")
    equal(boss.engaged, npcId, name .. " : engage par son encounterID")
    equal(boss.generic, nil, name .. " : pas en mode generique")

    -- Chaque timer PULL a sa barre, d'une duree egale a son heure mesuree.
    local last, timers = 0, def.timers
    for i = 1, #timers do
        local timer = timers[i]
        if timer.trigger == "PULL" and timer.time > 0 then
            local bar = generic:GetBar(timer.key)
            ok(bar ~= nil, ("%s : barre du sort %d au pull"):format(name, timer.spellId))
            if bar then
                ok(math.abs(bar.duration - timer.time) < 0.01,
                    ("%s : barre %d = %.1f s (obtenu %s)"):format(name, timer.spellId,
                        timer.time, tostring(bar.duration)))
            end
            if timer.time > last then last = timer.time end
        end
    end

    -- Le combat tourne jusqu'au dernier timer : chacun part a l'heure.
    Mock.Advance(last + 1, 0.5)
    for i = 1, #timers do
        local timer = timers[i]
        -- Heure trop incertaine pour une pre-alerte ou un compte a rebours.
        if timer.variable then
            ok(timer.warnBefore == nil and timer.countdown == nil,
                ("%s : timer variable %s sans warnBefore ni countdown"):format(name,
                    tostring(timer.spellId)))
        end
        if timer.trigger == "PULL" and timer.time > 0 then
            ok((fired[timer] or 0) >= 1,
                ("%s : timer %d declenche a %.1f s"):format(name, timer.spellId, timer.time))
        end
        -- Consigne a l'echeance, flash si demande ; pre-alerte 5 s avant.
        if type(timer.announce) == "string" and timer.time > 0 then
            local entry = Announced(timer.announce, nil, pullAt + timer.time)
            ok(entry ~= nil, ("%s : annonce \"%s\""):format(name, timer.announce))
            if entry then
                equal(entry.quiet, not timer.flash, ("%s : flash de \"%s\""):format(name,
                    timer.announce))
            end
            if timer.warnBefore and timer.time > timer.warnBefore then
                -- Libelle de la pre-alerte : nom du sort (resolu par l'API,
                -- "?" dans le mock) ; le sous-titre porte le delai.
                local label = timer.name or ns.GetSpellName(timer.spellId) or "?"
                ok(Announced(label, ("dans %ds"):format(timer.warnBefore),
                        pullAt + timer.time - timer.warnBefore) ~= nil,
                    ("%s : pre-alerte de %d"):format(name, timer.spellId))
            end
            -- Compte a rebours n..1, sous-titre = libelle du timer.
            local countdown = tonumber(timer.countdown)
            if countdown then
                local label = timer.name or ns.GetSpellName(timer.spellId) or "?"
                for i = countdown, 1, -1 do
                    if timer.time > i then
                        ok(Announced(tostring(i), label, pullAt + timer.time - i) ~= nil,
                            ("%s : compte a rebours %d de %d"):format(name, i, timer.spellId))
                    end
                end
            end
        end
        -- Une repetition relance la barre ; sans repetition elle disparait.
        local bar = generic:GetBar(timer.key)
        if timer.repeatInterval then
            ok(bar ~= nil, ("%s : %d relance toutes les %.1f s"):format(name, timer.spellId,
                timer.repeatInterval))
        end
    end
    noErrors(name .. " : combat sans erreur")

    Mock.FireEvent("ENCOUNTER_END", def.encounterId, name, 9, 20, 1)
    Mock.Advance(1)
    equal(boss.engaged, nil, name .. " : fin de rencontre au kill")
    equal(generic:Count(), 0, name .. " : barres retirees au kill")
    noErrors(name .. " : fin sans erreur")
end

suite("encounterID inconnu : repli sur l'unite boss1")
local def = ns.BossTimerData[250074]  -- Tracker Stillwind
Mock.units.boss1 = { guid = "Creature-0-1-2-3-250074-000001", name = def.name,
                     health = 100, healthMax = 100, combat = true }
Mock.FireEvent("ENCOUNTER_START", 999999, "Inconnu", 9, 20)
equal(boss.generic, true, "id inconnu : chrono generique")
Mock.FireEvent("INSTANCE_ENCOUNTER_ENGAGE_UNIT")
equal(boss.engaged, 250074, "boss1 reconnu par son npcId : data du boss reprise")
ok(generic:Count() > 0, "les barres du boss s'affichent")
Mock.FireEvent("ENCOUNTER_END", 999999, "Inconnu", 9, 20, 0)
Mock.Advance(1)
equal(boss.engaged, nil, "fin au wipe")
noErrors("repli sans erreur")

suite("Conseil : un PNJ secondaire en boss1 engage la rencontre")
Mock.units.boss1 = { guid = "Creature-0-1-2-3-250083-000001", name = "Lady Starsong",
                     health = 100, healthMax = 100, combat = true }
Mock.FireEvent("ENCOUNTER_START", 999998, "Inconnu", 9, 20)
Mock.FireEvent("INSTANCE_ENCOUNTER_ENGAGE_UNIT")
equal(boss.engaged, 250084, "Lady Starsong -> Council of Thorns")
Mock.FireEvent("ENCOUNTER_END", 999998, "Inconnu", 9, 20, 1)
Mock.Advance(1)
noErrors("conseil sans erreur")
Mock.units.boss1 = nil

suite("GUID du boss secret : ENCOUNTER_START suffit")
Mock.secretGUIDs = true
Mock.units.boss1 = { guid = "Creature-0-1-2-3-259867-000001", name = "Chillhowl",
                     health = 100, healthMax = 100, combat = true }
Mock.FireEvent("ENCOUNTER_START", 3491, "Chillhowl", 9, 10)
Mock.FireEvent("INSTANCE_ENCOUNTER_ENGAGE_UNIT")
equal(boss.engaged, 259867, "Chillhowl engage malgre un GUID secret")
ok(generic:Count() > 0, "ses barres s'affichent")
Mock.FireEvent("ENCOUNTER_END", 3491, "Chillhowl", 9, 10, 1)
Mock.Advance(1)
noErrors("GUID secret sans erreur")
Mock.secretGUIDs = false
Mock.units.boss1 = nil

suite("Recalage sur les incantations d'unite (spellID secret)")
-- Well of Sorrow : 1311134 (castTime 3 s, toutes les 30,4 s, echeance a 13,9 s) et
-- 1293569 (castTime 2 s, variable). Amethrax : deux timers de castTime 3 s.
local function TimerOf(def, spellId)
    for _, timer in ipairs(def.timers) do
        if timer.spellId == spellId then return timer end
    end
end
local function Engage(npcId)
    local def = ns.BossTimerData[npcId]
    wipe(fired)
    Mock.units.boss1 = { guid = ("Creature-0-1-2-3-%d-000001"):format(npcId), name = def.name,
                         health = 100, healthMax = 100, combat = true }
    Mock.units.target = { guid = "Creature-0-1-2-3-999-000001", name = "Cible", health = 100,
                          healthMax = 100, combat = true }
    Mock.units.nameplate1 = Mock.units.target
    Mock.FireEvent("ENCOUNTER_START", def.encounterId, def.name, 9, 20)
    Mock.FireEvent("INSTANCE_ENCOUNTER_ENGAGE_UNIT")
    return def
end
local function Leave(def)
    Mock.FireEvent("ENCOUNTER_END", def.encounterId, def.name, 9, 20, 0)
    Mock.Advance(1)
    Mock.units.boss1, Mock.units.target, Mock.units.nameplate1 = nil, nil, nil
end
-- Un cast vu sur `units` : START, `duration` s plus tard SUCCEEDED, payload secret
-- comme sur un boss (castGUID, spellID).
local function Cast(units, duration)
    for _, unit in ipairs(units) do
        Mock.FireEvent("UNIT_SPELLCAST_START", unit, Mock.Secret("Cast-1"), Mock.Secret(1311134))
    end
    Mock.Advance(duration)
    for _, unit in ipairs(units) do
        Mock.FireEvent("UNIT_SPELLCAST_SUCCEEDED", unit, Mock.Secret("Cast-1"), Mock.Secret(1311134))
    end
end
local resyncs = 0
local resync = boss.ResyncOnCast
boss.ResyncOnCast = function(...) resyncs = resyncs + 1 return resync(...) end

-- (a) cast simule qui finit 6 s avant l'echeance : declenche, barre recalee.
local def = Engage(259866)
local timer = TimerOf(def, 1311134)
ok(boss.castStarts ~= nil, "abonne aux incantations pendant la rencontre")
Mock.Advance(13.9 - 6 - 3)
Cast({ "target" }, 3)
local now = GetTime()
equal(fired[timer], 1, "(a) le timer est declenche 6 s avant son echeance")
ok(math.abs(timer.dueAt - (now + timer.repeatInterval)) < 0.01,
    "(a) prochaine occurrence = maintenant + repeatInterval")
local bar = generic:GetBar(timer.key)
ok(bar ~= nil and math.abs(bar.duration - timer.repeatInterval) < 0.01, "(a) barre recalee")
Mock.Advance(15)   -- au-dela de l'ancienne echeance (13,9 s)
equal(fired[timer], 1, "(a) pas de second tir a l'ancienne echeance")
noErrors("(a) sans erreur")
Leave(def)
equal(boss.castStarts, nil, "desabonne apres la rencontre")

-- (b) meme cast vu sur target et nameplate1 : un seul recalage.
resyncs = 0
def = Engage(259866)
timer = TimerOf(def, 1311134)
Mock.Advance(13.9 - 6 - 3)
Cast({ "target", "nameplate1" }, 3)
equal(resyncs, 1, "(b) deux unites, un seul recalage")
equal(fired[timer], 1, "(b) declenche une fois")
Leave(def)

-- (c) duree sans castTime correspondant : rien ne change.
def = Engage(259866)
timer = TimerOf(def, 1311134)
local due = timer.dueAt
Mock.Advance(13.9 - 6 - 1.2)
Cast({ "target" }, 1.2)
equal(fired[timer], nil, "(c) pas de declenchement")
equal(timer.dueAt, due, "(c) echeance inchangee")
-- Unite amie : ignoree, meme avec la bonne duree.
Mock.units.target.friendly = true
Cast({ "target" }, 3)
equal(fired[timer], nil, "(c) unite amie ignoree")
Mock.units.target.friendly = nil
noErrors("(c) sans erreur")
Leave(def)

-- (d) deux candidats ambigus : rien ne change. Amethrax a deux timers de
-- castTime 3 s ; on rapproche leurs echeances pour qu'aucun ne se distingue.
def = Engage(259907)
local first, second = TimerOf(def, 1304518), TimerOf(def, 1305127)
second.dueAt = first.dueAt
local dueFirst = first.dueAt
Mock.Advance(first.time - 6 - 3)
Cast({ "target" }, 3)
equal(fired[first], nil, "(d) premier timer intact")
equal(fired[second], nil, "(d) second timer intact")
equal(first.dueAt, dueFirst, "(d) echeance inchangee")
noErrors("(d) sans erreur")
Leave(def)

-- (e) timer non repete recale tot : une seule annonce, ni pre-alerte ni 3-2-1
-- apres coup (Anara 1293989 : echeance 141,5 s, castTime 2 s, announce + 3-2-1).
wipe(announced)
def = Engage(249787)
timer = TimerOf(def, 1293989)
local label = timer.name or ns.GetSpellName(timer.spellId) or "?"
Mock.Advance(141.5 - 6 - 2)
Cast({ "target" }, 2)
equal(fired[timer], 1, "(e) declenche 6 s avant l'echeance")
Mock.Advance(20)   -- bien apres 141,5 s
equal(fired[timer], 1, "(e) pas de second tir a l'ancienne echeance")
local count = 0
for _, entry in ipairs(announced) do
    if entry.text == timer.announce then count = count + 1 end
end
equal(count, 1, "(e) une seule annonce")
ok(Announced(label, "dans 5s") == nil, "(e) pas de pre-alerte apres le tir force")
ok(Announced("3", label) == nil and Announced("1", label) == nil, "(e) pas de 3-2-1 apres le tir force")
Leave(def)

-- (f) cast en retard (echeance deja tiree) : la suite est recalee dessus.
def = Engage(259866)
timer = TimerOf(def, 1311134)
Mock.Advance(14.9)                  -- echeance naturelle a 13,9 s
equal(fired[timer], 1, "(f) tir naturel")
Mock.Advance(0)
Cast({ "target" }, 3)               -- le vrai cast finit 4 s apres
equal(fired[timer], 1, "(f) pas de second tir")
ok(math.abs(timer.dueAt - (GetTime() + timer.repeatInterval)) < 0.01,
    "(f) prochaine occurrence recalee sur le cast en retard")
Leave(def)

-- (g) cast d'add de meme duree, loin de la 1re occurrence : ignore
-- (Time-Lost Battalion 1291107 : castTime 4 s, variable, echeance a 70,3 s).
def = Engage(250081)
timer = TimerOf(def, 1291107)
due = timer.dueAt
Mock.Advance(10 - 4)
Cast({ "target" }, 4)
equal(fired[timer], nil, "(g) pas d'annonce 60 s trop tot")
equal(timer.dueAt, due, "(g) echeance inchangee")
Leave(def)

-- (g2) timer non variable a longue cadence (Amethrax 1304518 : 33,2 s, toutes les
-- 60,7 s) : sur la 1re occurrence la fenetre reste a 8 s, pas 25 % de 60,7 s.
def = Engage(259907)
timer = TimerOf(def, 1304518)
Mock.Advance(33.2 - 12 - 3)
Cast({ "target" }, 3)
equal(fired[timer], nil, "(g2) cast a 12 s de la 1re echeance : ignore")
Leave(def)

-- (i) cible changee entre START et SUCCEEDED : le START est oublie, la duree
-- ne veut plus rien dire.
def = Engage(259866)
timer = TimerOf(def, 1311134)
Mock.Advance(13.9 - 6 - 3)
Mock.FireEvent("UNIT_SPELLCAST_START", "target", Mock.Secret("Cast-2"), Mock.Secret(1))
Mock.FireEvent("PLAYER_TARGET_CHANGED")
Mock.Advance(3)
Mock.FireEvent("UNIT_SPELLCAST_SUCCEEDED", "target", Mock.Secret("Cast-2"), Mock.Secret(1))
equal(fired[timer], nil, "(i) START perime oublie au changement de cible")
Leave(def)

-- (h) faux cast puis vrai cast : le tir force par le faux cast ne se laisse pas
-- recaler par le vrai (on ne sait pas lequel des deux est le bon).
def = Engage(259866)
timer = TimerOf(def, 1311134)
Mock.Advance(13.9 - 6 - 3)
Cast({ "target" }, 3)               -- faux positif : tir force
equal(fired[timer], 1, "(h) faux cast : tir force")
due = timer.dueAt
Mock.Advance(2)
Cast({ "target" }, 3)               -- le vrai cast, 5 s plus tard
equal(fired[timer], 1, "(h) le vrai cast ne declenche rien de plus")
equal(timer.dueAt, due, "(h) la barre ne saute pas")
noErrors("(e)-(h) sans erreur")
Leave(def)
boss.ResyncOnCast = resync

suite("Ancres deplacables")
ns.Anchors:Unlock()
ok(generic.mbsUnlocked, "barres de boss deverrouillees")
ok(generic:IsShown(), "visibles pour etre placees, meme hors combat")
ns.Anchors:Lock()
ok(not generic.mbsUnlocked, "reverrouillees")
noErrors("unlock / lock sans erreur")

say(("\n%d ok, %d echec(s)"):format(passed, failed))
os.exit(failed == 0 and 0 or 1)
