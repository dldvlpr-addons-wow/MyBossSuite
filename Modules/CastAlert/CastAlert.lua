-- Modules/CastAlert/CastAlert.lua
-- Alerte "CAST" : un ennemi elite en combat commence une incantation pres de
-- toi (cible ou plaque de nom).
--
-- Pense pour les clients sans combat log (retail 12.x, WoW Forever) : le
-- jeton d'unite d'un UNIT_SPELLCAST_* reste lisible, le sort non. Tout le tri
-- se fait donc sur des donnees lisibles (classification, niveau, hostilite,
-- combat), et le sort n'est jamais lu : son id, meme secret, part tel quel au
-- client (C_Spell.GetSpellName / GetSpellTexture acceptent un secret), qui en
-- tire un nom et une icone que seuls un FontString et une Texture affichent.
--
-- Pendant une rencontre de boss, le module se tait par defaut : les alertes de
-- boss ont leurs propres sources, et un boss incante sans arret.

local _, ns = ...

local Alerts = ns.Alerts

--- UnitIsUnit sans piege : carte restreinte, le resultat peut etre un booleen
-- secret, qu'aucun test (`or`, `not`) ne peut lire. Secret ou rien : faux.
local function SameUnit(a, b)
    local same = UnitIsUnit(a, b)
    if ns.IsSecret(same) then return false end
    return same == true
end

local M = ns:NewModule("castAlert", {
    enabled    = true,
    allMobs    = false,   -- false : elites, rares elites et boss du monde seulement
    duringBoss = false,   -- alerter aussi pendant une rencontre de boss
    throttle   = 2,       -- secondes entre deux alertes, sauf pour ta cible
    alert = Alerts.MakeDefaults({
        text      = "CAST",
        color     = { 1, 0.6, 0.1 },
        fontSize  = 36,
        duration  = 1.5,
        soundName = "alarm",
    }),
})
M.title = "Alerte incantations (elites)"

local ALERT_KEY  = "cast"
local ANCHOR_KEY = "CastAlert_Display"

-- Mobs 15 niveaux ou plus sous le joueur : du farm de donjon bas niveau, pas
-- une menace. Meme seuil que DBM sur Forever.
local TRIVIAL_LEVEL_GAP = 15

-- Le drapeau de combat d'un mob arrive souvent une frame apres le debut de son
-- incantation, a l'engage : une seule relecture, aussitot.
local COMBAT_RETRY = 0.05

local ELITE = { elite = true, rareelite = true, worldboss = true }
local NORMAL = { normal = true, rare = true, minus = true }

-- Variantes non filtrees (12.x) : elles couvrent aussi `softenemy`. Absentes du
-- source Blizzard publie, donc testees au chargement ; sinon les filtrees.
local UNFILTERED = ns.EventExists("UNIT_SPELLCAST_START_UNFILTERED")
    and ns.EventExists("UNIT_SPELLCAST_CHANNEL_START_UNFILTERED")
local EVENT_START   = UNFILTERED and "UNIT_SPELLCAST_START_UNFILTERED" or "UNIT_SPELLCAST_START"
local EVENT_CHANNEL = UNFILTERED and "UNIT_SPELLCAST_CHANNEL_START_UNFILTERED"
    or "UNIT_SPELLCAST_CHANNEL_START"

local lastShown, lastFrame, lastUnit = nil, nil, nil

--- Un meme cast arrive sous plusieurs jetons (target et nameplate3). Seuls
-- ceux-ci comptent : focus, boss1, party1target ne feraient que des doublons.
local function IsWatchedToken(unit)
    if ns.IsSecret(unit) or type(unit) ~= "string" then return false end
    return unit == "target" or unit == "softenemy" or unit:find("^nameplate%d+$") ~= nil
end

--- Nom et icone du sort, lisibles ou secrets, pour l'affichage seulement.
local function SpellDisplay(spellId)
    if ns.IsSecret(spellId) then
        local C_Spell = _G.C_Spell
        if not C_Spell then return nil end
        return C_Spell.GetSpellName(spellId), C_Spell.GetSpellTexture(spellId)
    end
    if not spellId then return nil end
    return ns.GetSpellName(spellId), ns.GetSpellTexture(spellId)
end

--- La raison du refus, ou nil si l'incantation merite une alerte.
function M:Reject(unit, config)
    if not UnitExists(unit) then return "unite absente" end
    if _G.UnitIsEnemy and not UnitIsEnemy("player", unit) then return "pas un ennemi" end
    if not config.duringBoss and ns.IsEncounterInProgress and ns.IsEncounterInProgress() then
        return "rencontre de boss"
    end
    local classification = _G.UnitClassification and UnitClassification(unit)
    if not (ELITE[classification] or (config.allMobs and NORMAL[classification])) then
        return "classification"
    end
    local level, playerLevel = UnitLevel(unit), UnitLevel("player")
    if level ~= -1 and level <= playerLevel - TRIVIAL_LEVEL_GAP then return "niveau" end
    if not ns.UnitAffectingCombat(unit) then return "hors combat" end
    return nil
end

function M:OnCast(unit, spellId, retried)
    if not self.isEnabled or not IsWatchedToken(unit) then return end
    local config = self:GetConfig()
    if not config then return end

    local reason = self:Reject(unit, config)
    if reason == "hors combat" and not retried then
        self:Schedule("retry:" .. unit, COMBAT_RETRY, function()
            self:OnCast(unit, spellId, true)
        end)
        return
    end
    if reason then return end

    local now = GetTime()
    -- Meme frame et meme unite sous un second jeton : le meme cast. Deux mobs
    -- qui incantent dans la meme frame restent deux alertes possibles.
    if lastFrame == now and (lastUnit == unit or SameUnit(lastUnit, unit)) then return end
    local isTarget = unit == "target" or SameUnit("target", unit)
    if not isTarget and lastShown and now - lastShown < (tonumber(config.throttle) or 2) then
        return
    end
    lastFrame, lastShown, lastUnit = now, now, unit

    local name, icon = SpellDisplay(spellId)
    Alerts:Show(ALERT_KEY, { subtitle = name, icon = icon })
end

function M:UNIT_SPELLCAST_START(_, unit, _, spellId)
    self:OnCast(unit, spellId)
end

M.UNIT_SPELLCAST_CHANNEL_START            = M.UNIT_SPELLCAST_START
M.UNIT_SPELLCAST_START_UNFILTERED         = M.UNIT_SPELLCAST_START
M.UNIT_SPELLCAST_CHANNEL_START_UNFILTERED = M.UNIT_SPELLCAST_START

function M:StatusLines()
    local config = self:GetConfig() or {}
    return {
        ("source : %s"):format(UNFILTERED and "UNIT_SPELLCAST_*_UNFILTERED (cible, plaques, softenemy)"
            or "UNIT_SPELLCAST_* (cible, plaques)"),
        ("mobs : %s   pendant un boss : %s   throttle : %ss"):format(
            config.allMobs and "tous" or "elites seulement",
            config.duringBoss and "oui" or "non",
            tostring(config.throttle)),
    }
end

function M:OnInitialize()
    Alerts:Register(ALERT_KEY, {
        anchorKey    = ANCHOR_KEY,
        label        = "Alerte incantation",
        order        = 30,
        defaultPoint = { "CENTER", "UIParent", "CENTER", 0, 120 },
        getConfig    = function()
            local config = self:GetConfig()
            return config and config.alert
        end,
        defaults = ns.PROFILE_DEFAULTS.modules.castAlert.alert,
    })
end

function M:OnEnable()
    lastShown, lastFrame, lastUnit = nil, nil, nil
    self:RegisterEvent(EVENT_START)
    self:RegisterEvent(EVENT_CHANNEL)
end

function M:OnDisable()
    Alerts:Hide(ALERT_KEY)
    self:UnregisterAllEvents()
    self:CancelAllTimers()
end
