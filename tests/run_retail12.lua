-- tests/run_retail12.lua
-- Client retail 12.x : combat log illisible et valeurs secretes.
--   lua5.1 tests/run_retail12.lua
--
-- La suite principale (run_tests.lua --retail) simule un client 11.2 ou tout se
-- lit. Celle-ci verifie que rien ne calcule, ne compare ni n'indexe une valeur
-- secrete, et que les modules sans source le disent au lieu de tourner a vide.

package.path = "tests/?.lua;" .. package.path
require("wow_mock")

local passed, failed = 0, 0
local function say(line) io.write(line, "\n") end
local function suite(name) say("\n== " .. name) end
local function ok(condition, label)
    if condition then passed = passed + 1; say("  ok   " .. label)
    else failed = failed + 1; say("  FAIL " .. label) end
end
local function equal(actual, expected, label)
    ok(actual == expected,
        ("%s (attendu %s, obtenu %s)"):format(label, tostring(expected), tostring(actual)))
end

-- Toute erreur de handler remonte ici au lieu d'etre avalee.
local errors = {}
_G.geterrorhandler = function()
    return function(err) errors[#errors + 1] = tostring(err) end
end
local function noErrors(label)
    ok(#errors == 0, label .. (#errors > 0 and (" : " .. errors[1]) or ""))
    for i = #errors, 1, -1 do errors[i] = nil end
end

-- --forever : meme moteur, projet camelot et contenu Classic (WoW Forever).
local forever = arg and arg[1] == "--forever"

Mock.InstallTimerAPI(true)
if forever then Mock.InstallForever() else Mock.InstallRetail12() end

local FILES = {
    "Core/Compat.lua", "Core/Scheduler.lua", "Core/EventBus.lua", "Core/Comm.lua",
    "Core/DB.lua", "Core/Anchors.lua", "Core/Bars.lua", "Core/Alerts.lua",
    "Core/Config.lua", "Core/ModuleLoader.lua",
    "Modules/SwingTimer/SwingTimer.lua",
    "Modules/BossTimer/BossTimer.lua", "Modules/BossTimer/Bridge.lua",
    "Modules/BossTimer/Extracted.lua",
    "Modules/InterruptAlert/InterruptAlert.lua",
    "Modules/MoveAlert/MoveAlert.lua",
    "Modules/CastAlert/CastAlert.lua",
    "Modules/AuraSound/AuraSound.lua",
    "Modules/CDTracker/CDTracker.lua",
    "Modules/InterruptRotation/InterruptRotation.lua",
    "tests/fixtures/BossData.lua",
}

local ns = {}
for _, file in ipairs(FILES) do
    assert(loadfile(file))("MyBossSuite", ns)
end

Mock.FireEvent("ADDON_LOADED", "MyBossSuite")
Mock.FireEvent("PLAYER_LOGIN")

--------------------------------------------------------------------------------
suite("Capacites")
if forever then
    equal(ns.flavor, "vanilla", "Forever : data du flavor vanilla")
    equal(ns.isForever, true, "Forever detecte par WOW_PROJECT_CAMELOT")
else
    equal(ns.flavor, "retail", "flavor retail")
    equal(ns.isForever, false, "retail : pas Forever")
end
equal(ns.has.combatLog, false, "combat log detecte comme illisible")
equal(ns.has.encounterProgress, true, "IsEncounterInProgress via C_InstanceEncounter")
equal(ns.EventBus.handlers.COMBAT_LOG_EVENT_UNFILTERED, nil,
    "aucun handler inscrit sur COMBAT_LOG_EVENT_UNFILTERED")
ok(ns.KnowsSpell(1766), "KnowsSpell via C_SpellBook")

suite("Modules sans source")
equal(ns:IsModuleEnabled("swingTimer"), false, "swing timer non active")
equal(ns:IsModuleEnabled("moveAlert"), false, "alerte move non activee")
equal(ns:SetModuleEnabled("swingTimer", true), false, "activation refusee")
equal(ns.db.modules.swingTimer.enabled, true, "le choix du profil reste intact")
ok(Mock.FindPrinted("indisponible"), "le refus est explique")

--------------------------------------------------------------------------------
suite("Cooldown secret")
Mock.units.player.combat = true
equal(ns.GetSpellRemaining(1766), 0, "kick pret : lisible par isActive")
Mock.cooldowns[1766] = { start = Mock.now, duration = 15 }
equal(ns.GetSpellRemaining(1766), nil, "kick en recharge : duree illisible -> nil")
ok(ns.KnowsSpell(1766), "KnowsSpell sans comparer de secret")
Mock.cooldowns[1766] = nil

--------------------------------------------------------------------------------
suite("Alerte kick sur incantation secrete")
ns:SetModuleEnabled("interruptAlert", true)
local display = ns.Alerts:Get("kick").display
Mock.units.target = { guid = "Creature-0-1-2-3-10184-000001", name = "Onyxia",
                      health = 100, healthMax = 100 }
Mock.FireEvent("PLAYER_TARGET_CHANGED")
Mock.SetCast("target", 17086, false)
Mock.FireEvent("UNIT_SPELLCAST_START", "target")
noErrors("aucune erreur sur une incantation secrete")
ok(display:IsShown(), "alerte affichee (interruptibilite inconnue = interruptible)")
ok(Mock.IsSecret(display.subtitle:GetText()), "nom du sort affiche tel quel, secret, sans etre lu")
equal(rawget(display.subtitle:GetText(), 1), "Flame Breath", "et c'est bien le nom du sort")
Mock.FireEvent("UNIT_SPELLCAST_START", Mock.Secret("target"))
noErrors("jeton d'unite secret dans la charge utile")
Mock.FireEvent("UNIT_SPELLCAST_STOP", Mock.Secret("target"))
Mock.FireEvent("UNIT_SPELLCAST_SUCCEEDED", Mock.Secret("target"), Mock.Secret("cast"), Mock.Secret(17086))
noErrors("fin d'incantation avec jeton secret")
Mock.FireEvent("UNIT_SPELLCAST_START", "target")

Mock.cooldowns[1766] = { start = Mock.now, duration = 15 }
Mock.Advance(0.4)
noErrors("ticker sans erreur, kick en recharge secrete")
equal(display:IsShown(), false, "kick en recharge : alerte retiree")
Mock.cooldowns[1766] = nil
Mock.SetCast("target", nil)
Mock.FireEvent("UNIT_SPELLCAST_STOP", "target")

Mock.secretGUIDs = true
Mock.FireEvent("PLAYER_TARGET_CHANGED")
Mock.SetCast("target", 17086, false)
Mock.FireEvent("UNIT_SPELLCAST_START", "target")
Mock.SetCast("target", nil)
Mock.FireEvent("UNIT_SPELLCAST_STOP", "target")
noErrors("GUID de cible secret")
Mock.secretGUIDs = false

--------------------------------------------------------------------------------
suite("Rencontre avec vie du boss secrete")
Mock.units.boss1 = { guid = "Creature-0-1-2-3-10184-000001", name = "Onyxia",
                     health = 50, healthMax = 100 }
Mock.instance.type = "raid"
Mock.FireEvent("ENCOUNTER_START", 1084, "Onyxia", 9, 40)
Mock.FireEvent("INSTANCE_ENCOUNTER_ENGAGE_UNIT")
local boss = ns:GetModule("bossTimer")
ok(boss.engaged ~= nil, "rencontre engagee")
local polled = 0
local poll = boss.PollHealth
boss.PollHealth = function(...) polled = polled + 1; return poll(...) end
Mock.Advance(2)
boss.PollHealth = poll
ok(polled > 0, "la vie du boss a bien ete sondee")
equal(boss.inactivity, nil,
    "pas de chien de garde sans combat log")
Mock.units.boss1.combat = true
Mock.Advance(0.1)
boss:PollHealth()
equal(boss.lastActivity, Mock.now, "rencontre sans data, boss en combat : activite rafraichie")
Mock.units.boss1.combat = nil
noErrors("aucune erreur en lisant la vie d'un boss")
Mock.secretGUIDs = true
Mock.FireEvent("INSTANCE_ENCOUNTER_ENGAGE_UNIT")
Mock.Advance(1)
noErrors("aucune erreur avec un GUID de boss secret")
Mock.secretGUIDs = false
Mock.FireEvent("CHAT_MSG_RAID_BOSS_EMOTE", Mock.Secret("Onyxia prend son envol"),
    Mock.Secret("Onyxia"))
noErrors("emote de boss secrete ignoree")
Mock.FireEvent("ENCOUNTER_END", 1084, "Onyxia", 9, 40, 1)
Mock.Advance(1)
noErrors("fin de rencontre")

-- Boss avec data et seuil de vie : la vie secrete doit se voir dans le statut.
Mock.units.boss1 = { guid = "Creature-0-1-2-3-99001-000001", name = "Conseil",
                     health = 50, healthMax = 100, combat = true }
boss:Engage(99001, "Creature-0-1-2-3-99001-000001")
equal(boss.engaged, 99001, "world boss de test engage")
equal(boss.inactivity, nil, "pas de chien de garde sans combat log")
boss.healthTriggers = { { threshold = 0.3 } }
Mock.Advance(0.1)
boss:PollHealth()
equal(boss.healthUnreadable, true, "vie secrete signalee quand des seuils de vie existent")
equal(boss.lastActivity, Mock.now, "boss en combat : activite rafraichie sans combat log")
local statusHasHealth = false
for _, line in ipairs(boss:StatusLines()) do
    if line:find("vie du boss illisible", 1, true) then statusHasHealth = true end
end
ok(statusHasHealth, "le statut explique la vie illisible")
boss:Disengage("reset")
noErrors("world boss de test sans erreur")
Mock.units.boss1 = nil
Mock.instance.type = "none"

--------------------------------------------------------------------------------
suite("CD Tracker en combat")
Mock.groupSize = 2
ns:SetModuleEnabled("cdTracker", true)
ns:SetModuleEnabled("interruptRotation", true)
Mock.cooldowns[1766] = { start = Mock.now, duration = 15 }
local before = #Mock.addonMessages
local okCall, err = pcall(function()
    Mock.FireEvent("CHAT_MSG_ADDON", "MBS", "1\tCDREQ", "PARTY", "Autre-Mock")
    Mock.FireEvent("UNIT_SPELLCAST_SUCCEEDED", "player", "cast1", 1766)
    Mock.Advance(6)
end)
ok(okCall, "pas d'erreur hors pcall (timers) : " .. tostring(err))
noErrors("pas d'erreur dans les handlers")
local leaked = false
for i = before + 1, #Mock.addonMessages do
    if Mock.addonMessages[i].message:find("secret", 1, true) then leaked = true end
end
equal(leaked, false, "aucune valeur secrete envoyee au groupe")
Mock.cooldowns[1766] = nil

suite("CD Tracker : premier kick en combat, sans duree apprise")
ns.char.cdLearned = {}
Mock.Advance(10)
Mock.cooldowns[1766] = { start = Mock.now, duration = 15 }
before = #Mock.addonMessages
Mock.FireEvent("UNIT_SPELLCAST_SUCCEEDED", "player", "cast2", 1766)
Mock.Advance(1)
noErrors("pas d'erreur sur le premier kick")
local sent
for i = before + 1, #Mock.addonMessages do
    if Mock.addonMessages[i].message:find("CD\t1766\t", 1, true) then sent = Mock.addonMessages[i].message end
end
ok(sent ~= nil, "kick annonce au groupe avec la duree de base")
local base = forever and 10 or 15
ok(sent and sent:find(("\t%d\t%d\t"):format(base, base), 1, true) ~= nil,
    ("duree de base %d s : %s"):format(base, tostring(sent)))
Mock.cooldowns[1766] = nil
Mock.units.player.combat = false

suite("Verrouillage de messagerie")
Mock.chatLockdown = true
before = #Mock.addonMessages
equal(ns.Comm:Send("CDREQ"), false, "envoi refuse pendant le verrouillage")
equal(#Mock.addonMessages, before, "rien n'est parti")
ok(ns.Comm:StatusText():find("verrouillage", 1, true) ~= nil, "le statut le dit")
Mock.FireEvent("CHAT_MSG_ADDON", Mock.Secret("MBS"), Mock.Secret("1\tCDREQ"), "PARTY", Mock.Secret("Autre-Mock"))
noErrors("message addon secret ignore sans erreur")
Mock.chatLockdown = false
equal(ns.Comm:Send("CDREQ"), true, "envoi retabli apres le verrouillage")

suite("Identite et auras secretes")
local realUnitName = _G.UnitName
_G.UnitName = function(unit)
    if unit == "target" then return Mock.Secret("Inconnu"), Mock.Secret("Royaume") end
    return realUnitName(unit)
end
equal(ns.UnitFullName("target"), nil, "nom secret : pas de nom complet")
_G.UnitName = function(unit)
    if unit == "target" then return "Cible", Mock.Secret("Royaume") end
    return realUnitName(unit)
end
equal(ns.UnitFullName("target"), "Cible", "royaume secret : nom seul")
_G.UnitName = realUnitName
noErrors("aucune erreur sur une identite secrete")
local realAuraByIndex = C_UnitAuras.GetAuraDataByIndex
C_UnitAuras.GetAuraDataByIndex = function() error("Auras cannot be accessed when secret while tainted") end
equal(ns.FindAura("target", 99010, "HARMFUL"), nil, "aura illisible : introuvable")
C_UnitAuras.GetAuraDataByIndex = realAuraByIndex
noErrors("aucune erreur sur une aura protegee")

suite("Texte secret enveloppe")
equal(ns.WrapText("Kick", "<", ">"), "<Kick>", "texte lisible : concatenation simple")
local wrapped = ns.WrapText(Mock.Secret("Flame Breath"), nil, " — au tour de Autre")
ok(Mock.IsSecret(wrapped), "texte secret : enveloppe par le client, reste secret")
equal(rawget(wrapped, 1), "Flame Breath — au tour de Autre", "affixes conserves")
local kick = ns:GetModule("interruptAlert")
kick:ClearAlert()
kick:ShowAlert("target", ns.SECRET_CAST_NAME, nil, nil, false, "Autre", Mock.Secret("Flame Breath"))
local holdText = display.subtitle:GetText()
ok(Mock.IsSecret(holdText) and rawget(holdText, 1):find("Flame Breath", 1, true)
    and rawget(holdText, 1):find("au tour de Autre", 1, true), "rotation : nom secret et tour affiches")
kick:ClearAlert()
noErrors("aucune erreur sur le texte secret enveloppe")

suite("Identite : nom brut")
Mock.units.player.rawName = "Testeur"
Mock.units.player.name = "Testeur le Brave"
equal(ns.IsOwnName("Testeur-Royaume"), true, "echo de soi reconnu par le nom brut")
equal(ns.IsOwnName("Autre-Royaume"), false, "un autre joueur n'est pas soi")
Mock.units.player.name = "Testeur"
Mock.units.player.rawName = nil

suite("Alerte incantation (elites)")
local castModule = ns:GetModule("castAlert")
ok(castModule.isEnabled, "module actif")
local castDisplay = ns.Alerts:Get("cast").display
local function CastFrom(unit, spellId)
    ns.Alerts:Hide("cast")
    Mock.FireEvent("UNIT_SPELLCAST_START", unit, Mock.Secret("cast"), Mock.Secret(spellId))
    return castDisplay:IsShown()
end
Mock.units.nameplate1 = { guid = "Creature-0-1-2-3-11982-000001", name = "Garde",
    health = 100, healthMax = 100, combat = true, classification = "elite", level = 60 }
Mock.Advance(5)
equal(CastFrom("nameplate1", 17086), true, "elite en combat : alerte")
ok(Mock.IsSecret(castDisplay.subtitle:GetText()), "nom secret affiche sans etre lu")
noErrors("aucune erreur sur un sort secret")
equal(CastFrom("nameplate1", 17086), false, "meme frame : doublon ignore")
Mock.Advance(0.5)
equal(CastFrom("nameplate1", 17086), false, "throttle hors cible")
equal(CastFrom("focus", 17086), false, "jeton focus ignore (doublon)")
Mock.targetPlate = "nameplate1"
equal(CastFrom("nameplate1", 17086), true, "ta cible passe outre le throttle, meme par sa plaque")
equal(CastFrom("target", 17086), false, "meme frame, meme unite sous le jeton target : doublon")
Mock.targetPlate = nil
Mock.units.target = { guid = "Creature-0-1-2-3-11982-000002", name = "Chef", health = 100,
    healthMax = 100, combat = true, classification = "elite", level = 60 }
Mock.Advance(0.1)
equal(CastFrom("target", 17086), true, "jeton target : alerte malgre le throttle")
Mock.units.target = nil
Mock.Advance(3)
Mock.units.nameplate1.friendly = true
equal(CastFrom("nameplate1", 17086), false, "plaque amie ignoree")
Mock.units.nameplate1.friendly = nil
equal(CastFrom("nameplate2", 17086), false, "unite absente ignoree")
equal(CastFrom("nameplate1", 17086), true, "controle : l'elite alerte de nouveau")
Mock.Advance(3)
Mock.Advance(3)
Mock.units.nameplate1.classification = "normal"
equal(CastFrom("nameplate1", 17086), false, "mob normal ignore par defaut")
castModule:GetConfig().allMobs = true
equal(CastFrom("nameplate1", 17086), true, "tous les mobs : le normal alerte")
castModule:GetConfig().allMobs = false
Mock.Advance(3)
Mock.units.nameplate1.classification = "elite"
Mock.units.nameplate1.level = 40
equal(CastFrom("nameplate1", 17086), false, "mob 20 niveaux sous le joueur ignore")
Mock.units.nameplate1.level = 60
Mock.encounterInProgress = true
equal(CastFrom("nameplate1", 17086), false, "silence pendant une rencontre de boss")
Mock.encounterInProgress = false
Mock.units.nameplate1.combat = false
equal(CastFrom("nameplate1", 17086), false, "hors combat : pas tout de suite")
Mock.units.nameplate1.combat = true
Mock.Advance(0.1)
equal(castDisplay:IsShown(), true, "relu une fois : entre en combat, alerte")
equal(CastFrom(Mock.Secret("nameplate1"), 17086), false, "jeton secret ignore")
noErrors("aucune erreur sur le filtrage")
-- Carte restreinte : UnitIsUnit rend un booleen secret, jamais teste.
Mock.Advance(3)
local realIsUnit = _G.UnitIsUnit
_G.UnitIsUnit = function() return Mock.Secret(true) end
equal(CastFrom("nameplate1", 17086), true, "comparaison secrete : alerte quand meme")
Mock.Advance(0.5)
equal(CastFrom("nameplate1", 17086), false, "comparaison secrete : pas prise pour la cible (throttle)")
_G.UnitIsUnit = realIsUnit
noErrors("aucune erreur sur une comparaison d'unites secrete")
Mock.units.nameplate1 = nil

suite("Son de debuff sur toi")
local auraModule = ns:GetModule("auraSound")
ok(auraModule.isEnabled, "module actif (AddAuraSound present)")
local function CountSounds()
    local n, spells = 0, {}
    for _, info in pairs(Mock.auraSounds) do n = n + 1; spells[info.spellID] = info end
    return n, spells
end
local count, sounds = CountSounds()
equal(count, 3, "voleur sans mana : 3 sons livres")
equal(sounds[19659], nil, "debuff de mana ignore sans mana")
equal(sounds[19717] and sounds[19717].unitToken, "player", "son pose sur player")
equal(sounds[19717] and sounds[19717].soundFileID, 569200, "fileID par defaut")
Mock.auraSoundRestricted = true
auraModule:Add(99001)
count, sounds = CountSounds()
equal(count, 3, "restriction : les sons deja poses restent")
equal(sounds[99001], nil, "restriction : l'ajout est refuse")
ok(auraModule:StatusLines()[1]:find("en attente", 1, true) ~= nil, "le statut dit l'attente")
noErrors("refus sans erreur remontee")
Mock.auraSoundRestricted = false
Mock.FireEvent("ADDON_RESTRICTION_STATE_CHANGED", 1, Enum.AddOnRestrictionState.Active)
equal(CountSounds(), 3, "restriction encore active : rien de retente")
Mock.FireEvent("ADDON_RESTRICTION_STATE_CHANGED", 1, Enum.AddOnRestrictionState.Inactive)
count, sounds = CountSounds()
equal(count, 4, "restriction levee : tout est enregistre")
ok(sounds[99001] ~= nil, "ajout personnel enregistre")
Mock.auraSoundRestricted = true
auraModule:Remove(19717)
count, sounds = CountSounds()
ok(sounds[19717] ~= nil, "retrait refuse : le client le joue encore")
ok(table.concat(auraModule:StatusLines(), "\n"):find("a retirer", 1, true) ~= nil, "le statut le dit")
Mock.auraSoundRestricted = false
Mock.FireEvent("PLAYER_REGEN_ENABLED")
count, sounds = CountSounds()
equal(sounds[19717], nil, "retrait retente : sort livre coupe")
equal(count, 3, "les autres restent")
auraModule:Add(0)
Mock.auraSoundRestricted = true
Mock.FireEvent("PLAYER_REGEN_ENABLED")
Mock.auraSoundRestricted = false
auraModule:Remove(0)
ns:SetModuleEnabled("auraSound", false)
equal(CountSounds(), 0, "desactivation : tout est retire")
ns:SetModuleEnabled("auraSound", true)
count, sounds = CountSounds()
equal(count, 3, "reactivation : tout est re-enregistre")
equal(sounds[19717], nil, "le sort coupe reste coupe")
Mock.units.player.manaMax = 1000
auraModule:Refresh()
count, sounds = CountSounds()
ok(sounds[19659] ~= nil, "porteur de mana : debuff de mana enregistre")
Mock.units.player.manaMax = nil
auraModule:Refresh()
noErrors("aucune erreur sur les sons d'aura")

suite("CD Tracker : messages recus bornes")
local cd = ns:GetModule("cdTracker")
Mock.FireEvent("CHAT_MSG_ADDON", "MBS", "1\tCD\t999999\t10\t20\tutility", "PARTY", "Autre-Mock")
equal(cd:Knows(cd:Canonical("Autre-Mock"), 999999), false, "sort hors liste ignore")
Mock.FireEvent("CHAT_MSG_ADDON", "MBS", "1\tCD\t2139\t100\t1200\tinterrupt", "PARTY", "Autre-Mock")
equal(cd:Knows(cd:Canonical("Autre-Mock"), 2139), true, "cooldown long (20 min) accepte")

say(("\n%d ok, %d echec(s)"):format(passed, failed))
os.exit(failed == 0 and 0 or 1)
