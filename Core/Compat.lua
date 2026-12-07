-- Core/Compat.lua
-- Couche d'abstraction API. AUCUN module ne doit appeler une API qui diffère
-- entre flavors : tout passe par ici.
--
-- Regle : le flavor sert au branchement de *data*, la feature-detection sert au
-- branchement d'*API*. Un patch classic qui backporte une fonction ne doit rien
-- casser.

local addonName, ns = ...

_G.MyBossSuite = ns
ns.addonName = addonName

--------------------------------------------------------------------------------
-- Flavor
--------------------------------------------------------------------------------

local projectId = _G.WOW_PROJECT_ID

local function IsProject(constant)
    local value = _G[constant]
    return value ~= nil and projectId == value
end

local function FlavorFromInterface()
    -- Filet de secours pour les builds ou WOW_PROJECT_ID n'existe pas.
    local _, _, _, iface = GetBuildInfo()
    iface = tonumber(iface) or 0
    if iface >= 100000 then return "retail" end
    if iface >= 50000 then return "mists" end
    if iface >= 40000 then return "cata" end
    if iface >= 30000 then return "wrath" end
    if iface >= 20000 then return "tbc" end
    return "vanilla"
end

ns.flavor = (projectId and (
       (IsProject("WOW_PROJECT_MAINLINE") and "retail")
    or (IsProject("WOW_PROJECT_CLASSIC") and "vanilla")
    or (IsProject("WOW_PROJECT_BURNING_CRUSADE_CLASSIC") and "tbc")
    or (IsProject("WOW_PROJECT_WRATH_CLASSIC") and "wrath")
    or (IsProject("WOW_PROJECT_CATACLYSM_CLASSIC") and "cata")
    or (IsProject("WOW_PROJECT_MISTS_CLASSIC") and "mists")
)) or FlavorFromInterface()

ns.isRetail  = (ns.flavor == "retail")
ns.isClassic = not ns.isRetail
-- WoW Forever (1.60.x) : contenu Classic (flavor "vanilla", rangs de sorts)
-- sur le moteur retail 12.x (combat log interdit, valeurs secretes). Les
-- capacites (ns.has) decrivent le moteur ; isForever ne sert qu'aux donnees.
ns.isForever = IsProject("WOW_PROJECT_CAMELOT")

--------------------------------------------------------------------------------
-- Valeurs secretes (retail 12.x)
--------------------------------------------------------------------------------
-- Sur un chemin d'addon, comparer, calculer ou indexer avec une valeur secrete
-- leve une erreur. `type()` et le test de verite d'un non-booleen restent
-- permis. Toute donnee d'unite, de sort ou de cooldown qui peut etre secrete
-- passe par ce test avant d'etre lue ; absent du client = jamais secret.

local issecretvalue = _G.issecretvalue

function ns.IsSecret(value)
    return issecretvalue ~= nil and issecretvalue(value) == true
end

--- UnitGUID lisible ou nil. Le GUID d'une unite hors groupe peut etre secret
-- (`SecretWhenUnitIdentityRestricted`) : il ne doit alors servir ni de cle ni
-- d'operande de comparaison.
function ns.UnitGUID(unit)
    -- Jeton lui-meme secret (charge utile d'un UNIT_SPELLCAST_* restreint) :
    -- UnitGUID le refuserait en argument.
    if ns.IsSecret(unit) then return nil end
    local guid = UnitGUID(unit)
    if ns.IsSecret(guid) then return nil end
    return guid
end

--------------------------------------------------------------------------------
-- Detection d'events
--------------------------------------------------------------------------------
-- RegisterEvent leve une erreur sur un event inconnu : c'est le seul test fiable
-- de la presence d'un event, et il survit aux backports.

local probe = CreateFrame("Frame")

local eventExists = {}

function ns.EventExists(event)
    local cached = eventExists[event]
    if cached ~= nil then return cached end
    local ok = pcall(probe.RegisterEvent, probe, event)
    if ok then pcall(probe.UnregisterEvent, probe, event) end
    eventExists[event] = ok
    return ok
end

--------------------------------------------------------------------------------
-- Addon metadata
--------------------------------------------------------------------------------

local GetAddOnMetadata = (C_AddOns and C_AddOns.GetAddOnMetadata) or _G.GetAddOnMetadata
ns.version = (GetAddOnMetadata and GetAddOnMetadata(addonName, "Version")) or "dev"

--------------------------------------------------------------------------------
-- Spell API
--------------------------------------------------------------------------------
-- C_Spell.* introduit en 11.0 retail, backporte partiellement en classic.

-- Retourne nil quand le sort est inconnu du client : c'est ce qui permet de
-- distinguer "cooldown a zero" de "sort absent du grimoire".
-- Retours : start, duration, isEnabled, isActive, isOnGCD. Les deux derniers
-- n'existent qu'avec C_Spell et sont NeverSecret : ce sont eux qu'on lit quand
-- start et duration sont secrets (en combat, retail 12.x).
ns.GetSpellCooldown = (C_Spell and C_Spell.GetSpellCooldown)
    and function(id)
        local info = C_Spell.GetSpellCooldown(id)
        if not info then return nil end
        return info.startTime, info.duration, info.isEnabled, info.isActive, info.isOnGCD
    end
    or _G.GetSpellCooldown

ns.GetSpellInfo = (C_Spell and C_Spell.GetSpellInfo)
    and function(id)
        local info = C_Spell.GetSpellInfo(id)
        if not info then return nil end
        return info.name, nil, info.iconID, info.castTime
    end
    or _G.GetSpellInfo

ns.GetSpellTexture = (C_Spell and C_Spell.GetSpellTexture)
    or _G.GetSpellTexture
    or function(id) return (select(3, ns.GetSpellInfo(id))) end

function ns.GetSpellName(id)
    local name = ns.GetSpellInfo(id)
    return name
end

--- Le joueur connait-il ce sort ?
-- `IsSpellKnown` teste un id exact : en classic, un sort a un id par rang et
-- l'id du rang 1 ne dit rien du rang 6 appris. Le repli par nom couvre tous les
-- rangs d'un coup, puisque le grimoire est indexe par nom.
-- En retail 12.x, IsPlayerSpell / IsSpellKnown ne sont plus que des cales de
-- depreciation (CVar loadDeprecationFallbacks) : C_SpellBook d'abord.
local C_SpellBook = _G.C_SpellBook

function ns.KnowsSpell(spellId)
    if not spellId then return false end
    if C_SpellBook and C_SpellBook.IsSpellKnown and C_SpellBook.IsSpellKnown(spellId) then
        return true
    end
    if _G.IsPlayerSpell and IsPlayerSpell(spellId) then return true end
    if _G.IsSpellKnown and IsSpellKnown(spellId) then return true end
    -- Sort de familier (Spell Lock du demoniste en classic) : second argument
    -- isPet de l'ancienne API.
    if _G.IsSpellKnown and IsSpellKnown(spellId, true) then return true end
    if C_SpellBook and C_SpellBook.IsSpellKnown and _G.Enum and Enum.SpellBookSpellBank
        and C_SpellBook.IsSpellKnown(spellId, Enum.SpellBookSpellBank.Pet) then
        return true
    end
    local name = ns.GetSpellName(spellId)
    if not name then return false end
    -- type() et non `~= nil` : start peut etre secret en combat.
    return type((ns.GetSpellCooldown(name))) == "number"
end

--- Cooldown restant d'un sort, en secondes. 0 = pret.
-- Le GCD (duree <= 1.5s) ne compte pas comme un cooldown : un kick reste
-- annonce comme disponible pendant le GCD, sinon l'alerte clignote a chaque
-- sort lance.
--
-- Cooldown secret (combat, retail 12.x) : seuls isActive et isOnGCD se lisent.
-- Pret -> 0 ; en recharge -> nil, la duree restante n'etant pas lisible.
function ns.GetSpellRemaining(spellId)
    local start, duration, _, isActive, isOnGCD = ns.GetSpellCooldown(spellId)
    if not start then return nil end
    if ns.IsSecret(start) or ns.IsSecret(duration) then
        if isActive == false or isOnGCD == true then return 0 end
        return nil
    end
    if start == 0 or duration == 0 or duration <= 1.5 then return 0 end
    local remaining = start + duration - GetTime()
    return remaining > 0 and remaining or 0
end

--------------------------------------------------------------------------------
-- Incantations
--------------------------------------------------------------------------------
-- Forme unique quelle que soit la version :
--   name, icon, startMs, endMs, notInterruptible, spellId, isChannel
-- `notInterruptible` n'existe pas sur les clients les plus anciens : l'absence
-- de l'information se lit "interruptible", jamais "protege" — une alerte de
-- trop vaut mieux qu'un kick manque.

local UnitCastingInfo = _G.UnitCastingInfo
local UnitChannelInfo = _G.UnitChannelInfo

-- Le nombre de valeurs rendues varie selon le client. Classic Era n'a pas de
-- `notInterruptible` : le spellId y occupe la case ou les autres clients mettent
-- le booleen, et une lecture positionnelle aveugle perdrait le spellId (lu nil)
-- tout en prenant un nombre pour le booleen. On lit donc par type.
--   cast    retail : name, text, texture, start, end, isTradeSkill, castID, notInterruptible, spellId
--   cast    era    : name, text, texture, start, end, isTradeSkill, castID, spellId
--   channel retail : name, text, texture, start, end, isTradeSkill, notInterruptible, spellId
--   channel era    : name, text, texture, start, end, isTradeSkill, spellId
--
-- Retail 12.x : l'incantation d'une unite autre que le joueur est secrete
-- (`SecretWhenUnitSpellCastRestricted`). Chaque valeur secrete est remplacee :
-- nom generique, icone / temps / spellId a nil, `notInterruptible` inconnu donc
-- "interruptible" (meme regle que l'absence de l'information).
-- Le nom et l'icone d'origine, secrets ou non, sont rendus en plus (8e et 9e
-- valeurs) : un FontString et une Texture les affichent sans que l'addon les
-- lise (SetText / SetTexture acceptent un secret). Ils ne servent qu'a ca.
ns.SECRET_CAST_NAME = "Incantation"

local IsSecret = ns.IsSecret

local function ReadCast(isChannel, name, _, texture, startTime, endTime, _, a7, a8, a9)
    if not name then return nil end
    local notInterruptible, spellId
    if isChannel then
        if type(a7) == "number" then spellId = a7 else notInterruptible, spellId = a7, a8 end
    else
        if type(a8) == "number" then spellId = a8 else notInterruptible, spellId = a8, a9 end
    end
    local shownName, shownIcon = name, texture
    if IsSecret(name) then name = ns.SECRET_CAST_NAME end
    if IsSecret(texture) then texture = nil end
    if IsSecret(startTime) then startTime = nil end
    if IsSecret(endTime) then endTime = nil end
    if IsSecret(spellId) then spellId = nil end
    if IsSecret(notInterruptible) then notInterruptible = nil end
    return name, texture, startTime, endTime, notInterruptible == true, spellId, isChannel,
        shownName, shownIcon
end

function ns.GetCastInfo(unit)
    if UnitCastingInfo then
        local name, texture, startTime, endTime, notInterruptible, spellId, _, shownName, shownIcon =
            ReadCast(false, UnitCastingInfo(unit))
        if name then
            return name, texture, startTime, endTime, notInterruptible, spellId, false,
                shownName, shownIcon
        end
    end
    if UnitChannelInfo then
        local name, texture, startTime, endTime, notInterruptible, spellId, _, shownName, shownIcon =
            ReadCast(true, UnitChannelInfo(unit))
        if name then
            return name, texture, startTime, endTime, notInterruptible, spellId, true,
                shownName, shownIcon
        end
    end
    return nil
end

--- Entoure un texte d'un prefixe et d'un suffixe, que le texte soit secret ou
-- non. Un secret ne se concatene pas cote addon sans risque : le client le fait
-- (C_StringUtil.WrapString, SecretArguments = AllowedWhenTainted) et rend un
-- texte que seul un FontString saura afficher.
local WrapString = _G.C_StringUtil and _G.C_StringUtil.WrapString

function ns.WrapText(text, prefix, suffix)
    if IsSecret(text) then
        -- Sans l'API, le texte seul : les affixes sont perdus, pas le texte.
        if not WrapString then return text end
        return WrapString(text, prefix, suffix) or text
    end
    return (prefix or "") .. tostring(text or "") .. (suffix or "")
end

--- Sort utilisable maintenant (posture, forme, ressource) ? nil = le client ne
-- sait pas repondre. Le cooldown n'entre pas en compte.
local IsSpellUsableAPI = (C_Spell and C_Spell.IsSpellUsable) or _G.IsUsableSpell

function ns.IsSpellUsable(spellId)
    if not IsSpellUsableAPI then return nil end
    local usable = IsSpellUsableAPI(spellId)
    if ns.IsSecret(usable) then return nil end
    return usable and true or false
end

--- Portee d'un sort sur une unite : 1 a portee, 0 hors de portee, nil quand le
-- client ne sait pas repondre. C_Spell.IsSpellInRange (11.x) rend un booleen,
-- l'ancienne API un entier : on garde la forme entiere partout.
ns.IsSpellInRange = (C_Spell and C_Spell.IsSpellInRange)
    and function(spell, unit)
        local inRange = C_Spell.IsSpellInRange(spell, unit)
        if inRange == nil then return nil end
        return inRange and 1 or 0
    end
    or _G.IsSpellInRange

--------------------------------------------------------------------------------
-- Sons
--------------------------------------------------------------------------------
-- Deux mecanismes distincts : un id de SOUNDKIT (son du client) ou un chemin de
-- fichier (son fourni par l'utilisateur). Les deux passent par pcall : un id
-- absent d'un vieux client ou un fichier manquant ne doit jamais casser
-- l'alerte visuelle qui l'accompagne.

local PlaySound     = _G.PlaySound
local PlaySoundFile = _G.PlaySoundFile

-- Chaine de repli : le premier nom de SOUNDKIT qui existe sur ce client gagne.
-- Les constantes varient d'une version a l'autre, la liste evite un `if
-- isRetail` de plus.
ns.SOUND_PRESETS = {
    raidwarning = { "RAID_WARNING" },
    readycheck  = { "READY_CHECK", "READY_CHECK_WARNING", "RAID_WARNING" },
    alarm       = { "UI_RAID_BOSS_WHISPER_WARNING", "RAID_BOSS_EMOTE_WARNING", "RAID_WARNING" },
    ping        = { "IG_MAINMENU_OPTION_CHECKBOX_ON", "IG_MAINMENU_OPEN" },
    murloc      = { "MURLOC_AGGRO", "RAID_WARNING" },
}

function ns.ResolveSoundKit(name)
    local kit = _G.SOUNDKIT
    if not kit then return nil end
    local candidates = ns.SOUND_PRESETS[name]
    if candidates then
        for i = 1, #candidates do
            local id = kit[candidates[i]]
            if id then return id end
        end
        return nil
    end
    return kit[name]
end

--- Joue un son decrit par une valeur de configuration :
--   nombre        -> id de SOUNDKIT brut
--   chemin        -> fichier (contient \ ou / ou finit par .ogg/.mp3/.wav)
--   nom de preset -> ns.SOUND_PRESETS
--   nom de kit    -> SOUNDKIT[nom]
-- Retourne false si rien n'a pu etre joue, pour que l'appelant puisse le dire.
-- PlaySound / PlaySoundFile rendent `willPlay` : false pour un fichier
-- introuvable ou un id invalide. Un retour absent (vieux clients) vaut succes.
local function Play(fn, ...)
    local ok, willPlay = pcall(fn, ...)
    return ok and willPlay ~= false
end

function ns.PlayAlertSound(sound, channel)
    if not sound then return false end
    channel = channel or "Master"

    if type(sound) == "number" then
        if not PlaySound then return false end
        return Play(PlaySound, sound, channel)
    end

    if type(sound) ~= "string" then return false end

    if sound:find("[\\/]") or sound:lower():find("%.%a%a%a?$") then
        if not PlaySoundFile then return false end
        return Play(PlaySoundFile, sound, channel)
    end

    local kit = ns.ResolveSoundKit(sound)
    if kit and PlaySound then
        return Play(PlaySound, kit, channel)
    end

    -- Tout premiers clients : PlaySound prenait un nom de son, pas un id.
    if PlaySound then return Play(PlaySound, sound, channel) end
    return false
end

--------------------------------------------------------------------------------
-- Auras
--------------------------------------------------------------------------------
-- Retourne une forme unique quelle que soit la version :
--   name, icon, count, duration, expirationTime, source, spellId

local C_UnitAuras = _G.C_UnitAuras

if C_UnitAuras and C_UnitAuras.GetAuraDataByIndex then
    function ns.GetAuraByIndex(unit, index, filter)
        local data = C_UnitAuras.GetAuraDataByIndex(unit, index, filter)
        if not data then return nil end
        return data.name, data.icon, data.applications, data.duration,
               data.expirationTime, data.sourceUnit, data.spellId
    end
else
    local UnitAura = _G.UnitAura
    function ns.GetAuraByIndex(unit, index, filter)
        local name, icon, count, _, duration, expirationTime, source, _, _, spellId =
            UnitAura(unit, index, filter)
        if not name then return nil end
        return name, icon, count, duration, expirationTime, source, spellId
    end
end

-- GetAuraDataByIndex leve en combat sur retail 12.x (RequiresUnitAuraAccess) :
-- pour le joueur, la recherche directe par id rend simplement nil quand l'aura
-- est secrete.
local GetPlayerAuraBySpellID = C_UnitAuras and C_UnitAuras.GetPlayerAuraBySpellID

function ns.FindAura(unit, spellId, filter)
    if unit == "player" and GetPlayerAuraBySpellID then
        local data = GetPlayerAuraBySpellID(spellId)
        if not data then return nil end
        return data.name, data.icon, data.applications, data.duration,
               data.expirationTime, data.sourceUnit, data.spellId
    end
    for i = 1, 40 do
        -- GetAuraDataByIndex leve sur une aura secrete en restriction
        -- (Forever, retail 12.x) : illisible = introuvable.
        local ok, name, icon, count, duration, expirationTime, source, id =
            pcall(ns.GetAuraByIndex, unit, i, filter)
        if not ok or not name or ns.IsSecret(name) then return nil end
        if not ns.IsSecret(id) and id == spellId then
            return name, icon, count, duration, expirationTime, source, id
        end
    end
end

--------------------------------------------------------------------------------
-- Addon comm
--------------------------------------------------------------------------------

ns.SendAddonMessage = (C_ChatInfo and C_ChatInfo.SendAddonMessage) or _G.SendAddonMessage
ns.RegisterAddonMessagePrefix =
    (C_ChatInfo and C_ChatInfo.RegisterAddonMessagePrefix) or _G.RegisterAddonMessagePrefix

--------------------------------------------------------------------------------
-- Timers
--------------------------------------------------------------------------------
-- C_Timer.NewTimer n'existe pas sur les tout premiers builds Classic Era.
-- Implementation maison sur OnUpdate en secours : meme interface (:Cancel()),
-- donc le Scheduler ne voit jamais la difference.

local Timer = {}
ns.Timer = Timer

local hasNativeTimer = (C_Timer and C_Timer.NewTimer and C_Timer.NewTicker) and true or false
Timer.native = hasNativeTimer

if hasNativeTimer then

    function Timer.NewTimer(delay, callback)
        return C_Timer.NewTimer(delay, callback)
    end

    function Timer.NewTicker(interval, callback)
        return C_Timer.NewTicker(interval, callback)
    end

else

    local driver = CreateFrame("Frame")
    local tasks = {}

    local TaskMeta = {}
    TaskMeta.__index = TaskMeta

    function TaskMeta:Cancel()
        self._cancelled = true
    end

    function TaskMeta:IsCancelled()
        return self._cancelled == true
    end

    driver:SetScript("OnUpdate", function(_, elapsed)
        local n = #tasks
        if n == 0 then return end
        for i = n, 1, -1 do
            local task = tasks[i]
            if task._cancelled then
                tremove(tasks, i)
            else
                task._remaining = task._remaining - elapsed
                if task._remaining <= 0 then
                    if task._interval then
                        -- On reporte le reliquat pour ne pas deriver.
                        task._remaining = task._remaining + task._interval
                        if task._remaining <= 0 then task._remaining = task._interval end
                    else
                        task._cancelled = true
                        tremove(tasks, i)
                    end
                    task._callback()
                end
            end
        end
    end)

    local function NewTask(delay, callback, interval)
        local task = setmetatable({
            _remaining = delay,
            _callback  = callback,
            _interval  = interval,
            _cancelled = false,
        }, TaskMeta)
        tasks[#tasks + 1] = task
        return task
    end

    function Timer.NewTimer(delay, callback)
        return NewTask(delay, callback, nil)
    end

    function Timer.NewTicker(interval, callback)
        return NewTask(interval, callback, interval)
    end

end

function Timer.After(delay, callback)
    return Timer.NewTimer(delay, callback)
end

--------------------------------------------------------------------------------
-- Divers
--------------------------------------------------------------------------------

ns.GetNumGroupMembers = _G.GetNumGroupMembers or function()
    local raid = GetNumRaidMembers and GetNumRaidMembers() or 0
    if raid > 0 then return raid end
    local party = GetNumPartyMembers and GetNumPartyMembers() or 0
    return party > 0 and (party + 1) or 0
end

ns.IsInRaidGroup = function()
    if IsInRaid then return IsInRaid() end
    return (GetNumRaidMembers and GetNumRaidMembers() or 0) > 0
end

--- Nom complet d'une unite : "Nom" ou "Nom-Royaume". C'est la forme que livre
-- un message addon, et donc la seule qui distingue deux homonymes de royaumes
-- differents. Deux modules la lisent (CD Tracker, rotation d'interrupt) : deux
-- copies auraient fini par diverger sur le cas du royaume vide.
function ns.UnitFullName(unit)
    local name, realm = UnitName(unit)
    -- Identite restreinte (Forever, retail 12.x) : nom secret, inutilisable
    -- comme cle ou dans un message.
    if not name or ns.IsSecret(name) then return nil end
    if realm and not ns.IsSecret(realm) and realm ~= "" then return name .. "-" .. realm end
    return name
end

--- Nom court, sans royaume : ce qu'on affiche, jamais ce qu'on stocke.
function ns.ShortName(name)
    return (name and (name:match("^([^%-]+)") or name)) or "?"
end

--- Prefixe et nombre des unites de groupe (hors joueur) : "raid", N ou
-- "party", N-1. Un seul point de verite pour parcourir le groupe, quel que
-- soit le client.
function ns.GroupUnitPrefix()
    if ns.IsInRaidGroup() then return "raid", ns.GetNumGroupMembers() end
    local members = ns.GetNumGroupMembers()
    return "party", math.max(0, members - 1)
end

--- Canal de messages addon du groupe courant : "INSTANCE_CHAT" (groupe
-- d'instance / LFG, retail), "RAID", "PARTY", ou nil hors groupe.
function ns.GetGroupChannel()
    if _G.IsInGroup and _G.LE_PARTY_CATEGORY_INSTANCE
        and IsInGroup(LE_PARTY_CATEGORY_INSTANCE) then
        return "INSTANCE_CHAT"
    end
    if ns.IsInRaidGroup() then return "RAID" end
    if ns.GetNumGroupMembers() > 1 then return "PARTY" end
    return nil
end

--------------------------------------------------------------------------------
-- Combat et instance
--------------------------------------------------------------------------------
-- Ce qui permet de distinguer un wipe d'une simple sortie de combat : en donjon
-- ou en raid, on est mort mais le groupe se bat toujours ; sur un world boss,
-- on peut sortir de combat sans que le boss soit reset.

ns.UnitAffectingCombat = _G.UnitAffectingCombat or function() return false end

-- IsEncounterInProgress n'existe pas sur les clients les plus anciens : nil
-- signifie "le client ne sait pas", jamais "pas de rencontre en cours". En
-- retail 12.x la globale n'est plus qu'une cale de depreciation.
ns.IsEncounterInProgress = (_G.C_InstanceEncounter and C_InstanceEncounter.IsEncounterInProgress)
    or _G.IsEncounterInProgress

--- Groupe en combat ? Le joueur d'abord (le cas le plus frequent), puis chaque
-- membre : tant qu'un seul se bat, la rencontre n'est pas finie.
function ns.IsGroupInCombat()
    if ns.UnitAffectingCombat("player") then return true end
    local prefix, count = ns.GroupUnitPrefix()
    for i = 1, count do
        if ns.UnitAffectingCombat(prefix .. i) then return true end
    end
    return false
end

--- Forme unique : name, instanceType ("none"/"party"/"raid"/"pvp"/"arena"/
-- "scenario"), difficultyId, difficultyName, instanceId.
-- GetInstanceInfo manque sur les tout premiers builds : on retombe sur
-- IsInInstance, qui ne connait ni la difficulte ni l'id.
function ns.GetInstanceInfo()
    if _G.GetInstanceInfo then
        local name, instanceType, difficultyId, difficultyName, _, _, _, instanceId =
            GetInstanceInfo()
        return name, instanceType or "none", difficultyId or 0, difficultyName, instanceId or 0
    end
    local inInstance, instanceType = false, "none"
    if _G.IsInInstance then
        inInstance, instanceType = IsInInstance()
    end
    local name = (_G.GetRealZoneText and GetRealZoneText()) or "?"
    return name, (inInstance and instanceType) or "none", 0, nil, 0
end

--- Nature du contenu ou se trouve le joueur : "raid", "dungeon" ou "world".
-- Sert de valeur par defaut quand une entree de data ne precise pas `kind`.
function ns.GetContentKind()
    local _, instanceType = ns.GetInstanceInfo()
    if instanceType == "raid" then return "raid" end
    if instanceType == "party" then return "dungeon" end
    return "world"
end

--------------------------------------------------------------------------------
-- Table de capacites
--------------------------------------------------------------------------------
-- Un seul point de verite, plutot que des `if isRetail` disperses.

ns.has = {
    encounterEvents     = ns.EventExists("ENCOUNTER_START"),
    bossUnitFrames      = ns.EventExists("INSTANCE_ENCOUNTER_ENGAGE_UNIT"),
    unitHealthFrequent  = ns.EventExists("UNIT_HEALTH_FREQUENT"),
    specializations     = _G.GetSpecialization ~= nil,
    lossOfControl       = _G.C_LossOfControl ~= nil,
    namePlates          = _G.C_NamePlate ~= nil,
    -- Sans UnitCastingInfo, l'incantation d'une cible ne se lit que dans le
    -- combat log : le module interrupt bascule sur ce repli.
    unitCastInfo        = _G.UnitCastingInfo ~= nil,
    nativeTimers        = hasNativeTimer,
    -- Le parry haste (swing en cours ampute) n'existe plus en retail.
    parryHaste          = not ns.isRetail,
    -- IsEncounterInProgress : le client sait dire si un boss est engage, ce
    -- qui rend la detection de wipe fiable meme quand tout le groupe est mort.
    encounterProgress   = ns.IsEncounterInProgress ~= nil,
    -- Combat log lisible par un addon. Retail 12.x : COMBAT_LOG_EVENT_UNFILTERED
    -- est restreint et GetCurrentEventInfo n'existe plus que cote securise.
    -- Teste par la fonction, jamais par RegisterEvent (qui peut declencher
    -- ADDON_ACTION_FORBIDDEN meme sous pcall).
    combatLog           = _G.CombatLogGetCurrentEventInfo ~= nil,
    instanceInfo        = _G.GetInstanceInfo ~= nil,
    -- Unites nameplate1..40 : en classic c'est souvent le seul moyen de lire la
    -- vie d'un boss qu'on ne cible pas.
    namePlateUnits      = ns.EventExists("NAME_PLATE_UNIT_ADDED"),
}

--------------------------------------------------------------------------------
-- GUID
--------------------------------------------------------------------------------

function ns.NpcIdFromGUID(guid)
    if not guid or ns.IsSecret(guid) then return nil end
    local id = guid:match("^Creature%-0%-%d+%-%d+%-%d+%-(%d+)%-")
        or guid:match("^Vehicle%-0%-%d+%-%d+%-%d+%-(%d+)%-")
    return id and tonumber(id)
end

--------------------------------------------------------------------------------
-- Sortie console
--------------------------------------------------------------------------------

local PREFIX = "|cff33ff99MyBossSuite|r: "

function ns.Print(...)
    print(PREFIX .. strjoin(" ", tostringall(...)))
end

function ns.Debug(...)
    if not ns.debug then return end
    print("|cffff7f00MBS|r " .. strjoin(" ", tostringall(...)))
end
