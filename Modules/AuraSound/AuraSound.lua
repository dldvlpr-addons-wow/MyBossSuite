-- Modules/AuraSound/AuraSound.lua
-- Son quand un debuff connu tombe sur toi.
--
-- Sur les clients sans combat log et aux auras secretes (retail 12.x, WoW
-- Forever), un addon ne voit plus ses propres debuffs en rencontre. Le client
-- sait encore jouer un son a leur place : C_UnitAuras.AddAuraSound enregistre
-- "sort X pose sur player -> son Y", et c'est lui qui le joue. L'addon ne lit
-- jamais l'aura, il n'y a donc aucun secret a manipuler.
--
-- L'enregistrement est une action restreinte (HasRestrictions) : refuse, il est
-- retente des que la restriction tombe (ADDON_RESTRICTION_STATE_CHANGED) ou en
-- sortie de combat.

local _, ns = ...

-- Faits de jeu : debuffs de boss vanilla poses sur un joueur, ceux pour
-- lesquels DBM joue un son sur Forever. `mana` : sans interet sans mana.
ns.AuraSoundData = ns.AuraSoundData or {
    [19717] = { label = "Pluie de feu — Gehennas, sors-en" },
    [20604] = { label = "Domination — Lucifron" },
    [20475] = { label = "Bombe vivante — Baron Geddon, ecarte-toi" },
    [19659] = { label = "Embrasement de mana — Baron Geddon", mana = true },
}

local AuraSoundData = ns.AuraSoundData

local M = ns:NewModule("auraSound", {
    enabled  = true,
    sound    = 569200,   -- FileDataID (PVPFlagTaken.ogg), ou chemin de fichier
    channel  = "Master",
    throttle = 3,        -- secondes, 0 a 5 (le client refuse au-dela)
    spells   = {},       -- [spellId] = true — ajouts personnels
    muted    = {},       -- [spellId] = true — sorts livres coupes
})
M.title = "Son de debuff sur toi"

local C_UnitAuras = _G.C_UnitAuras
local AddAuraSound    = C_UnitAuras and C_UnitAuras.AddAuraSound
local RemoveAuraSound = C_UnitAuras and C_UnitAuras.RemoveAuraSound
if not (AddAuraSound and RemoveAuraSound) then
    M.unavailable = "C_UnitAuras.AddAuraSound absent de ce client"
end

local TRIGGER_ADDED = (_G.Enum and Enum.UnitAuraSoundTrigger and Enum.UnitAuraSoundTrigger.Added) or 0
local MANA = (_G.Enum and Enum.PowerType and Enum.PowerType.Mana) or 0
local MAX_THROTTLE = 5

local registered = {}   -- [spellId] = auraSoundID
local stale = {}        -- [auraSoundID] = true — retrait refuse, a retenter
local failed = {}       -- [spellId] = raison du dernier refus
local pending = false
local warned = false

--- Les sorts a enregistrer pour ce personnage, data livree et liste perso.
function M:WantedSpells()
    local config = self:GetConfig()
    local out = {}
    if not config then return out end
    -- Reserve de mana, pas ressource affichee : un druide en forme de chat a
    -- toujours sa mana, un guerrier n'en a jamais.
    local hasMana = _G.UnitPowerMax and (UnitPowerMax("player", MANA) or 0) > 0
    for spellId, info in pairs(AuraSoundData) do
        if not config.muted[spellId] and (not info.mana or hasMana) then out[spellId] = true end
    end
    for spellId in pairs(config.spells) do out[spellId] = true end
    return out
end

function M:SoundInfo(spellId, config)
    local throttle = tonumber(config.throttle) or 3
    local info = {
        unitToken       = "player",
        spellID         = spellId,
        outputChannel   = config.channel or "Master",
        throttleSeconds = math.max(0, math.min(MAX_THROTTLE, throttle)),
    }
    if type(config.sound) == "number" then
        info.soundFileID = config.sound
    else
        info.soundFileName = tostring(config.sound)
    end
    return info
end

--- Retire un son. Un retrait refuse (restriction) garde l'id a retenter : sans
-- ca, le client continuerait de jouer un son que l'addon croit retire.
local function Unregister(id)
    if pcall(RemoveAuraSound, id) then
        stale[id] = nil
    else
        stale[id] = true
        pending = true
    end
end

function M:RemoveAll()
    for spellId, id in pairs(registered) do
        Unregister(id)
        registered[spellId] = nil
    end
end

--- Enregistre ce qui manque et retente les retraits refuses. Un refus laisse
-- le sort en attente : il sera retente, pas oublie.
function M:RegisterAll()
    local config = self:GetConfig()
    if not config then return end
    pending = false
    for id in pairs(stale) do Unregister(id) end
    wipe(failed)
    for spellId in pairs(self:WantedSpells()) do
        if not registered[spellId] then
            local ok, id = pcall(AddAuraSound, TRIGGER_ADDED, self:SoundInfo(spellId, config))
            if ok and id then
                registered[spellId] = id
            else
                pending = true
                failed[spellId] = ok and "refuse par le client" or tostring(id)
                self:Debug("son d'aura refuse :", spellId, failed[spellId])
            end
        end
    end
    if not pending then warned = false end
end

--- Hors combat et hors restriction, un refus n'a plus d'excuse passagere : le
-- joueur est prevenu une fois, /mbs aura status donne le detail.
function M:WarnIfStuck()
    if not pending or warned then return end
    if ns.UnitAffectingCombat("player") then return end
    warned = true
    self:Print("des sons de debuff n'ont pas pu etre enregistres — /mbs aura status")
end

--- Remet les enregistrements en accord avec les reglages. `full` : le son ou
-- le canal a change, tout est a refaire. Sinon seuls les sorts ajoutes ou
-- retires bougent : un refus en combat ne fait pas taire les autres.
function M:Refresh(full)
    if not self.isEnabled then return end
    if full then
        self:RemoveAll()
    else
        local wanted = self:WantedSpells()
        for spellId, id in pairs(registered) do
            if not wanted[spellId] then
                Unregister(id)
                registered[spellId] = nil
            end
        end
    end
    self:RegisterAll()
    self:WarnIfStuck()
end

function M:Add(spellId)
    local config = self:GetConfig()
    if not config or not spellId then return false end
    config.spells[spellId] = true
    config.muted[spellId] = nil
    self:Refresh()
    return true
end

function M:Remove(spellId)
    local config = self:GetConfig()
    if not config or not spellId then return false end
    config.spells[spellId] = nil
    if AuraSoundData[spellId] then config.muted[spellId] = true end
    self:Refresh()
    return true
end

function M:ADDON_RESTRICTION_STATE_CHANGED(_, _, state)
    local inactive = (_G.Enum and Enum.AddOnRestrictionState and Enum.AddOnRestrictionState.Inactive) or 0
    if pending and state == inactive then self:RegisterAll() end
end

function M:PLAYER_REGEN_ENABLED()
    if not pending then return end
    self:RegisterAll()
    self:WarnIfStuck()
end

function M:StatusLines()
    local config = self:GetConfig() or {}
    local active, wanted = 0, 0
    for _ in pairs(registered) do active = active + 1 end
    for _ in pairs(self:WantedSpells()) do wanted = wanted + 1 end
    local lines = {
        ("sons enregistres : %d / %d%s"):format(active, wanted,
            pending and " |cffffaa00(en attente : retente a la sortie de combat ou de restriction)|r" or ""),
        ("son : %s   canal : %s   throttle : %ss"):format(
            tostring(config.sound), tostring(config.channel), tostring(config.throttle)),
    }
    for spellId, reason in pairs(failed) do
        lines[#lines + 1] = ("|cffff5555refuse|r %d : %s"):format(spellId, reason)
    end
    local staleCount = 0
    for _ in pairs(stale) do staleCount = staleCount + 1 end
    if staleCount > 0 then
        lines[#lines + 1] = ("|cffff5555%d son(s) a retirer|r : retrait refuse, retente"):format(staleCount)
    end
    return lines
end

function M:OnEnable()
    self:RegisterEvent("ADDON_RESTRICTION_STATE_CHANGED")
    self:RegisterEvent("PLAYER_REGEN_ENABLED")
    self:RegisterAll()
    self:WarnIfStuck()
end

-- Un retrait refuse ici n'est retente qu'a la reactivation : d'ici la, le son
-- reste actif cote client, ce que le message dit.
function M:OnDisable()
    self:UnregisterAllEvents()
    self:RemoveAll()
    if next(stale) then
        self:Print("certains sons de debuff restent actifs jusqu'au /reload ou a la reactivation (retrait refuse)")
    end
    pending, warned = false, false
    wipe(failed)
end
