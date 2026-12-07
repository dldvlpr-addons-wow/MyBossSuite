-- Modules/CDTracker/CDTracker.lua
-- Cooldowns du groupe : qui a quoi de pret, et dans combien de temps.
--
-- Le principe qui rend le module possible sur les six flavors : **chaque client
-- connait SON propre cooldown exactement**. `GetSpellCooldown` tient compte des
-- talents, du haste et des procs — pour soi. Blizzard bloque volontairement la
-- lecture du cooldown d'un autre joueur (API anti-triche), donc la seule facon
-- d'avoir un chiffre juste est que ce joueur l'annonce lui-meme. C'est ce que
-- fait `Core/Comm.lua`, deja ecrit pour le Boss Timer.
--
-- Trois sources, par ordre de confiance :
--
--   `self`   ton propre cooldown, lu directement. Exact, sans reseau.
--   `mbs`    un pair qui fait tourner MyBossSuite et annonce le sien. Exact.
--   `lor`    LibOpenRaid, qui fait la meme chose pour les addons qui l'embarquent
--            (Details!, OmniCD...). Exact aussi — mais **retail uniquement** :
--            la bibliotheque sort en tete de son propre fichier sur tout client
--            non retail. Voir Modules/CDTracker/Libs/README.md.
--   `static` estimation depuis une table par flavor. **Aucune data livree pour
--            l'instant** : rien n'est affiche comme estime aujourd'hui.
--
-- Une source moins sure n'ecrase jamais une source plus sure encore fraiche :
-- un cooldown estime affiche a la place d'un cooldown exact est pire qu'un
-- joueur absent de la liste. Et un cooldown estime s'affiche grise et prefixe
-- « ~ », jamais comme un cooldown mesure.

local _, ns = ...

local Bars      = ns.Bars
local Comm      = ns.Comm
local GetTime   = GetTime

-- Remplie par les fichiers de Data/, charges apres celui-ci : les sorts a
-- suivre par classe, en plus des interrupts. Vide tant qu'aucune table statique
-- n'est ecrite — cf. Modules/CDTracker/Data/README.md.
ns.CDTrackerData = ns.CDTrackerData or {}

local M = ns:NewModule("cdTracker", {
    enabled    = true,
    bars       = true,     -- barres a l'ecran
    broadcast  = true,     -- annoncer SES cooldowns au groupe
    showSelf   = true,     -- s'afficher soi-meme dans la liste
    interrupts = true,     -- suivre les interrupts (la liste deja curee)
    estimates  = true,     -- afficher les cooldowns estimes (grises)
})
M.title = "CD Tracker"

local ANCHOR_KEY = "CDTracker_Bars"
local COLORS = {
    interrupt = { 0.25, 0.85, 1 },
    defensive = { 0.35, 0.75, 0.4 },
    offensive = { 0.9, 0.5, 0.2 },
    utility   = { 0.6, 0.6, 0.85 },
}
local DEFAULT_COLOR = { 0.5, 0.5, 0.6 }

-- Confiance des sources. Une valeur plus basse ne remplace pas une valeur plus
-- haute tant que celle-ci n'a pas expire.
local TRUST = { self = 4, mbs = 3, lor = 2, static = 1 }

-- Le cooldown est lu juste apres le cast : a l'instant exact ou le combat log
-- signale le sort, le client n'a pas encore arme le cooldown.
local READ_DELAY = 0.1

-- Reponse a une demande d'etat : jamais plus d'une fois par cette periode, et
-- avec un decalage aleatoire. Sans ca, vingt joueurs repondent dans la meme
-- image a l'arrivee d'un vingt-et-unieme.
local ANSWER_THROTTLE = 5
local ANSWER_JITTER   = 2

--------------------------------------------------------------------------------
-- Etat
--------------------------------------------------------------------------------

-- tracked[unit][spellId] = { start, duration, source, kind }
-- `unit` est le nom complet ("Nom" ou "Nom-Royaume") : c'est ce que livre un
-- message addon, et c'est ce qui distingue deux homonymes de royaumes
-- differents.
local tracked = {}
local lastAnswer = 0

-- Qui possede quel sort, appris de ses annonces. Initialise ici et pas dans
-- OnInitialize : `ReadyUnits` doit pouvoir repondre « je ne sais rien » avant
-- meme que le module soit initialise, jamais lever.
M.known = {}

-- Nom complet ("Nom" ou "Nom-Royaume") et nom court : dans Compat, parce que la
-- rotation d'interrupt lit exactement les memes noms que ce module.
local UnitFullName = ns.UnitFullName
local ShortName    = ns.ShortName

--------------------------------------------------------------------------------
-- Identite d'un joueur
--------------------------------------------------------------------------------
-- Le meme joueur n'a pas forcement le meme nom des deux cotes : l'expediteur
-- d'un message addon arrive parfois avec son royaume ("Tank-Royaume") la ou
-- `UnitName("party1")` n'en rend aucun, et l'inverse existe aussi (royaumes
-- connectes). Deux orthographes du meme joueur, c'est deux entrees dans le
-- magasin, une barre en double, et un joueur qu'on croit sans kick alors qu'il
-- vient de l'annoncer.
--
-- On ramene donc tout nom recu sur celui du roster. Le compromis est celui que
-- `ns.IsOwnName` prend deja : deux homonymes de royaumes differents dans le meme
-- groupe ne sont pas separables par le nom court. Ici on refuse alors de
-- trancher plutot que de confondre — la correspondance exacte continue de
-- marcher, seule la correspondance courte est abandonnee.

local rosterMap

function M:RosterMap()
    if rosterMap then return rosterMap end
    rosterMap = {}

    local function add(unit)
        local full = UnitFullName(unit)
        if not full then return end
        rosterMap[full] = full
        local short = ShortName(full)
        if rosterMap[short] == nil then
            rosterMap[short] = full
        elseif rosterMap[short] ~= full then
            -- Deux joueurs partagent ce nom court : il ne designe plus personne.
            rosterMap[short] = false
        end
    end

    add("player")
    local prefix, count = ns.GroupUnitPrefix()
    for i = 1, count do add(prefix .. i) end
    return rosterMap
end

function M:ForgetRoster()
    rosterMap = nil
end

--- Nom de roster correspondant a `name`, ou `name` tel quel si le joueur n'y est
-- pas (encore) : les evenements de roster arrivent parfois apres le premier
-- message d'un nouveau venu.
function M:Canonical(name)
    if not name then return nil end
    local map = self:RosterMap()
    if map[name] then return map[name] end
    local short = map[ShortName(name)]
    if short then return short end
    return name
end

--------------------------------------------------------------------------------
-- Sorts suivis
--------------------------------------------------------------------------------
-- Ce que le module suit chez SOI. La liste des autres joueurs n'a pas besoin
-- d'etre connue : chacun annonce la sienne. C'est ce qui evite d'avoir a
-- maintenir une table de sorts par classe et par version du jeu — le probleme
-- qui rend un CD tracker classic habituellement faux.

--- Sorts a suivre pour une classe : les interrupts (liste deja curee et testee
-- par le module d'alerte kick) plus ce que la data declare.
function M:SpellsForClass(class)
    local out = {}
    local seen = {}

    local config = self:GetConfig()
    if (not config or config.interrupts ~= false) and ns.InterruptSpells then
        local list = ns.InterruptSpells[class or ""]
        for i = 1, (list and #list or 0) do
            local spellId = list[i]
            if not seen[spellId] then
                seen[spellId] = true
                out[#out + 1] = { spellId = spellId, kind = "interrupt" }
            end
        end
    end

    local extra = ns.CDTrackerData[class or ""]
    for i = 1, (extra and #extra or 0) do
        local entry = extra[i]
        if entry.spellId and not seen[entry.spellId] then
            seen[entry.spellId] = true
            out[#out + 1] = { spellId = entry.spellId, kind = entry.kind or "utility" }
        end
    end

    return out
end

--- Sorts que le joueur connait REELLEMENT, parmi ceux de sa classe.
-- `ns.KnowsSpell` couvre les rangs classic (un id par rang) via le repli par
-- nom : un id de rang 1 dans la table suffit a reconnaitre le rang 6 appris.
-- Un id qui ne correspond a rien ne passe simplement jamais ce filtre — c'est
-- ce qui rend une table de data approximative inoffensive.
function M:MySpells()
    if self.mySpells then return self.mySpells end
    local _, class = UnitClass("player")
    local out = {}
    local candidates = self:SpellsForClass(class)
    for i = 1, #candidates do
        local entry = candidates[i]
        if ns.KnowsSpell(entry.spellId) then
            out[#out + 1] = entry
        end
    end
    self.mySpells = out
    self:Debug(("%d sort(s) suivi(s) pour %s"):format(#out, tostring(class)))
    return out
end

function M:ForgetMySpells()
    self.mySpells = nil
end

--------------------------------------------------------------------------------
-- Magasin
--------------------------------------------------------------------------------

--- Enregistre un cooldown. Retourne true s'il a ete retenu.
-- `remaining` peut valoir 0 : ca veut dire « pret », et ca doit effacer une
-- entree plus ancienne plutot que de laisser une barre fantome tourner.
function M:Record(unit, spellId, remaining, duration, source, kind)
    if not unit or not spellId then return false end
    spellId = tonumber(spellId)
    remaining = tonumber(remaining) or 0
    duration = tonumber(duration) or 0
    if not spellId then return false end
    -- inf / nan : ne jamais laisser une valeur non finie entrer dans le magasin.
    if remaining ~= remaining or duration ~= duration
        or remaining == math.huge or duration == math.huge then
        return false
    end

    local trust = TRUST[source] or 0
    local byUnit = tracked[unit]
    local existing = byUnit and byUnit[spellId]

    if existing then
        -- Une source moins sure ne parle pas par-dessus une source plus sure
        -- tant que celle-ci a encore quelque chose a dire.
        local stillValid = existing.start + existing.duration > GetTime()
        if stillValid and (TRUST[existing.source] or 0) > trust then
            return false
        end
    end

    if remaining <= 0 or duration <= 0 then
        self:Clear(unit, spellId)
        return true
    end

    byUnit = byUnit or {}
    tracked[unit] = byUnit
    byUnit[spellId] = {
        start    = GetTime() - math.max(0, duration - remaining),
        duration = duration,
        source   = source,
        kind     = kind or (existing and existing.kind) or "utility",
    }
    self:ShowBar(unit, spellId, byUnit[spellId])
    return true
end

function M:Clear(unit, spellId)
    local byUnit = tracked[unit]
    if not byUnit then return end
    byUnit[spellId] = nil
    if not next(byUnit) then tracked[unit] = nil end
    if self.group then self.group:StopBar(unit .. "|" .. spellId) end
end

function M:ClearUnit(unit)
    local byUnit = tracked[unit]
    if not byUnit then return end
    for spellId in pairs(byUnit) do
        if self.group then self.group:StopBar(unit .. "|" .. spellId) end
    end
    tracked[unit] = nil
end

function M:ClearAll()
    for unit in pairs(tracked) do tracked[unit] = nil end
    if self.group then self.group:StopAll() end
end

function M:Get(unit, spellId)
    local byUnit = tracked[unit]
    return byUnit and byUnit[spellId]
end

--- Temps restant sur un cooldown connu, ou nil si on n'en sait rien.
-- nil et 0 ne veulent pas dire la meme chose : « je ne sais pas » n'est pas
-- « c'est pret ». La rotation d'interrupt (phase 6) repose entierement sur
-- cette distinction.
function M:Remaining(unit, spellId)
    local entry = self:Get(unit, spellId)
    if not entry then return nil end
    local remaining = entry.start + entry.duration - GetTime()
    return remaining > 0 and remaining or 0
end

--- Joueurs dont le sort est pret, dans l'ordre du groupe.
--
-- Deux conditions, et la premiere est celle qui compte : il faut **savoir** que
-- le joueur possede ce sort, c'est-a-dire qu'il l'ait annonce au moins une fois.
-- Un joueur dont on ne sait rien n'est jamais compte pret — designer quelqu'un
-- qui n'a plus son kick (ou qui ne l'a jamais eu) est le bug qui tue la
-- credibilite d'une rotation.
--
-- Une fois qu'on sait qu'il l'a, l'absence de cooldown enregistre veut bien dire
-- « pret » : soit il a annonce 0, soit le cooldown qu'on suivait est arrive a
-- terme. C'est `Knows` qui porte le doute, pas `Remaining`.
function M:ReadyUnits(spellId)
    local out = {}

    local function ready(unit)
        if not self:Knows(unit, spellId) then return false end
        local remaining = self:Remaining(unit, spellId)
        return remaining == nil or remaining <= 0
    end

    local me = UnitFullName("player")
    if me and ready(me) then out[#out + 1] = me end

    local prefix, count = ns.GroupUnitPrefix()
    for i = 1, count do
        local unit = UnitFullName(prefix .. i)
        if unit and unit ~= me and ready(unit) then out[#out + 1] = unit end
    end
    return out
end

--- Sait-on que ce joueur possede ce sort ? On ne le sait que s'il l'a annonce
-- au moins une fois.
function M:Knows(unit, spellId)
    local byUnit = self.known[unit]
    return byUnit ~= nil and byUnit[spellId] == true
end

--- Retient qu'un joueur possede ce sort. Signale les nouveautes, et rien
-- d'autre : la rotation d'interrupt tient en cache la liste des porteurs (son
-- chemin chaud la relit cinq fois par seconde), et c'est ici qu'elle change.
-- Une re-annonce d'un sort deja connu ne change rien et n'emet rien.
function M:NoteKnown(unit, spellId)
    local byUnit = self.known[unit]
    if not byUnit then byUnit = {}; self.known[unit] = byUnit end
    if byUnit[spellId] then return false end
    byUnit[spellId] = true
    ns.EventBus:Fire("CD_KNOWN_CHANGED", unit, spellId)
    return true
end

--- Oublie un sort que ce joueur n'a plus (changement de spe ou de talents).
function M:ForgetKnown(unit, spellId)
    local byUnit = self.known[unit]
    if not byUnit or not byUnit[spellId] then return false end
    byUnit[spellId] = nil
    if not next(byUnit) then self.known[unit] = nil end
    self:Clear(unit, spellId)
    ns.EventBus:Fire("CD_KNOWN_CHANGED", unit, spellId)
    return true
end

--- Sorts qu'on sait possedes par ce joueur, parce qu'il les a annonces.
-- La rotation d'interrupt (phase 6) s'en sert pour savoir QUI porte un kick
-- sans fouiller dans le magasin : le magasin ne contient que des cooldowns en
-- cours, et un kick pret n'y laisse rien. Sans cet accesseur, un joueur pret
-- serait indistinguable d'un joueur inconnu.
function M:KnownSpells(unit)
    local out = {}
    local byUnit = self.known[unit]
    if not byUnit then return out end
    for spellId in pairs(byUnit) do out[#out + 1] = spellId end
    table.sort(out)
    return out
end

--------------------------------------------------------------------------------
-- Affichage
--------------------------------------------------------------------------------

function M:GetGroup()
    if not self.group then
        self.group = Bars:GetGroup(ANCHOR_KEY, {
            label        = "CD Tracker",
            width        = 220,
            height       = 16,
            maxBars      = 10,
            defaultPoint = { "CENTER", "UIParent", "CENTER", 280, 0 },
            test = function(group)
                Bars:TestBar(group, ANCHOR_KEY, 24, "Testeur — Kick", nil, COLORS.interrupt)
            end,
        })
    end
    return self.group
end

function M:ShowBar(unit, spellId, entry)
    local config = self:GetConfig()
    if not config or config.bars == false then return end
    if config.showSelf == false and unit == UnitFullName("player") then return end

    local estimated = (entry.source == "static")
    if estimated and config.estimates == false then return end

    local remaining = entry.start + entry.duration - GetTime()
    if remaining <= 0 then return end

    local name = ns.GetSpellName(spellId) or ("sort " .. spellId)
    self:GetGroup():StartBar(unit .. "|" .. spellId, remaining,
        ("%s — %s"):format(ShortName(unit), name),
        ns.GetSpellTexture and ns.GetSpellTexture(spellId) or nil, {
            color    = COLORS[entry.kind] or DEFAULT_COLOR,
            -- `variable` grise la barre et la prefixe « ~ ». C'est exactement ce
            -- qu'on veut dire d'une estimation : utilisable, mais pas mesuree.
            variable = estimated,
            onExpire = function() self:Clear(unit, spellId) end,
        })
end

function M:RefreshBars()
    if not self.group then return end
    self.group:StopAll()
    local config = self:GetConfig()
    if not config or config.bars == false then return end
    for unit, byUnit in pairs(tracked) do
        for spellId, entry in pairs(byUnit) do
            self:ShowBar(unit, spellId, entry)
        end
    end
end

--------------------------------------------------------------------------------
-- Ses propres cooldowns
--------------------------------------------------------------------------------

-- Derniere duree lisible de chaque sort propre, apprise hors combat. En combat
-- (retail 12.x) le cooldown est secret : c'est la duree qu'on annonce sans la
-- lire. Gardee par personnage (talents compris) pour survivre au /reload.
local function LearnedDurations()
    local char = ns.char
    if not char then return {} end
    char.cdLearned = char.cdLearned or {}
    return char.cdLearned
end

--- Sorts annonces au groupe au moins une fois, [spellId] = true. Garde le
-- droit d'envoyer CDLOST apres un /reload, meme si l'annonce a ete coupee.
local function AnnouncedSpells()
    local char = ns.char
    if not char then return {} end
    char.cdAnnounced = char.cdAnnounced or {}
    return char.cdAnnounced
end

-- Repli quand rien n'a encore ete appris (premier kick apres login, cle M+ ou
-- la restriction ne tombe jamais) : cooldown de base des interrupts.
-- Une estimation, annoncee comme telle et corrigee a la sortie de combat.
-- Les ids sont ceux de la table (rang 1), jamais ceux du rang lance.
local BASE_COOLDOWN
if ns.isRetail then
    BASE_COOLDOWN = {
        [6552] = 15, [1766] = 15, [2139] = 24, [57994] = 12, [15487] = 45,
        [106839] = 15, [96231] = 15, [31935] = 15, [47528] = 15, [147362] = 24,
        [187707] = 15, [19647] = 24, [119910] = 24, [132409] = 24, [116705] = 15,
        [183752] = 15, [351338] = 20,
    }
else
    -- Contenu Classic (WoW Forever en tete), relevé wow-forever.gg : Kick et
    -- Pummel 10 s, Shield Bash 12 s, Counterspell 30 s, Earth Shock 6 s,
    -- Feral Charge 15 s. Silence et Spell Lock : non releves, pas d'estimation.
    BASE_COOLDOWN = {
        [1766] = 10, [6552] = 10, [72] = 12, [2139] = 30, [8042] = 6, [16979] = 15,
    }
end

--- Lit un cooldown chez soi et l'enregistre. C'est la seule lecture exacte que
-- le client autorise, et elle ne coute rien.
-- Cooldown secret (combat, retail 12.x) : rien n'est compare ni enregistre.
-- Retours : remaining, duration ; `nil, nil, true` quand la valeur est secrete
-- (la relecture se fait a PLAYER_REGEN_ENABLED).
function M:ReadOwn(spellId, kind)
    local start, duration, _, isActive, isOnGCD = ns.GetSpellCooldown(spellId)
    if not start then return nil end
    local me = UnitFullName("player")
    if not me then return nil end

    self:NoteKnown(me, spellId)

    if ns.IsSecret(start) or ns.IsSecret(duration) then
        if isActive == false or isOnGCD == true then
            self:Record(me, spellId, 0, 0, "self", kind)
            return 0, 0
        end
        self.pendingReread = true
        return nil, nil, true
    end

    -- Le GCD n'est pas un cooldown : l'annoncer ferait clignoter la liste a
    -- chaque sort lance. Meme regle que ns.GetSpellRemaining.
    if start == 0 or duration == 0 or duration <= 1.5 then
        self:Record(me, spellId, 0, 0, "self", kind)
        return 0, 0
    end

    LearnedDurations()[spellId] = duration
    local remaining = start + duration - GetTime()
    if remaining < 0 then remaining = 0 end
    self:Record(me, spellId, remaining, duration, "self", kind)
    return remaining, duration
end

function M:ReadAllOwn()
    local spells = self:MySpells()
    for i = 1, #spells do
        self:ReadOwn(spells[i].spellId, spells[i].kind)
    end
end

--------------------------------------------------------------------------------
-- Diffusion
--------------------------------------------------------------------------------

function M:Broadcast(spellId, remaining, duration, kind)
    local config = self:GetConfig()
    if not config or config.broadcast == false then return false end
    -- Une valeur secrete ne part jamais dans un message addon.
    if type(remaining) ~= "number" or type(duration) ~= "number"
        or ns.IsSecret(remaining) or ns.IsSecret(duration) then
        return false
    end
    -- Retenu pour CDLOST : un sort annonce une fois doit pouvoir etre retire,
    -- meme si l'annonce a ete coupee depuis.
    AnnouncedSpells()[spellId] = true
    -- Les durees partent en entiers : un message addon est limite a 255 octets
    -- et une decimale sur un cooldown de 15 s n'interesse personne.
    return Comm:Send("CD", spellId, math.floor(remaining + 0.5),
        math.floor(duration + 0.5), kind or "utility")
end

--- Annonce tout ce qu'on a. Sert de reponse a une demande d'etat, et de
-- presentation a l'arrivee dans un groupe : c'est ce qui fait connaitre aux
-- autres les sorts qu'on possede, meme prets.
function M:BroadcastAll()
    local spells = self:MySpells()
    for i = 1, #spells do
        local entry = spells[i]
        local remaining, duration = self:ReadOwn(entry.spellId, entry.kind)
        if remaining then
            self:Broadcast(entry.spellId, remaining, duration or 0, entry.kind)
        end
    end
end

function M:AnswerRequest()
    local now = GetTime()
    if now - lastAnswer < ANSWER_THROTTLE then return end
    lastAnswer = now
    -- Decalage aleatoire : sans lui, tout le raid repond dans la meme image.
    self:Schedule("answer", math.random() * ANSWER_JITTER, function()
        self:BroadcastAll()
    end)
end

--- Se presenter au groupe et demander l'etat des autres. Passe par le meme
-- throttle que les reponses : un raid qui se recompose emet un
-- GROUP_ROSTER_UPDATE par arrivee, et se re-presenter a chacune inonderait le
-- canal pour rien.
function M:SayHello()
    local now = GetTime()
    if now - lastAnswer < ANSWER_THROTTLE then return end
    lastAnswer = now
    self:Schedule("hello", 1 + math.random() * ANSWER_JITTER, function()
        self:BroadcastAll()
        Comm:Send("CDREQ")
    end)
end

--------------------------------------------------------------------------------
-- Reception
--------------------------------------------------------------------------------

-- Borne un champ numerique d'un message recu : fini et dans [0, MAX_FIELD].
-- Une heure : couvre les plus longs cooldowns (rez de combat, Reincarnation).
local MAX_FIELD = 3600
-- Sorts distincts retenus par joueur : un message forge ne remplit pas la
-- memoire ni la liste des porteurs de la rotation.
local MAX_KNOWN_PER_UNIT = 16

-- Ensemble des sorts suivis, toutes classes : un spellId recu hors de cette
-- liste n'a rien a faire dans le magasin. Construit au premier message, quand
-- toute la data est chargee.
local trackedSpellSet

local function IsTrackedSpell(spellId)
    if not trackedSpellSet then
        trackedSpellSet = {}
        for _, list in pairs(ns.InterruptSpells or {}) do
            for i = 1, #list do trackedSpellSet[list[i]] = true end
        end
        for _, list in pairs(ns.CDTrackerData) do
            for i = 1, #list do
                if list[i].spellId then trackedSpellSet[list[i].spellId] = true end
            end
        end
    end
    return trackedSpellSet[spellId] == true
end

local function CountKnown(byUnit)
    local count = 0
    for _ in pairs(byUnit or {}) do count = count + 1 end
    return count
end

local function Bounded(value)
    value = tonumber(value)
    if not value or value ~= value or value < 0 or value > MAX_FIELD then return nil end
    return value
end

function M:OnCooldownMessage(sender, spellId, remaining, duration, kind)
    spellId = tonumber(spellId)
    if not spellId or not IsTrackedSpell(spellId) then return end
    remaining, duration = Bounded(remaining), Bounded(duration)
    if not remaining or not duration then return end
    if not COLORS[kind] then kind = nil end
    sender = self:Canonical(sender)
    if not self:Knows(sender, spellId)
        and CountKnown(self.known[sender]) >= MAX_KNOWN_PER_UNIT then
        return
    end
    self:NoteKnown(sender, spellId)
    local previous = self:Remaining(sender, spellId)
    local recorded = self:Record(sender, spellId, remaining, duration, "mbs", kind)
    -- Un kick qui vient de partir est annonce avec un restant proche de sa
    -- duree. Une re-annonce en cours de recharge (CDREQ, arrivee dans le
    -- groupe) n'est pas un cast : elle ne doit pas faire avancer la rotation.
    if recorded and remaining > 0 and duration - remaining <= 2
        and (previous == nil or previous <= 0) then
        ns.EventBus:Fire("CD_PEER_CAST", sender, spellId, remaining, duration)
    end
end

--- Un pair ne possede plus ce sort : il l'annonce lui-meme (`CDLOST`).
function M:OnLostMessage(sender, spellId)
    spellId = tonumber(spellId)
    if not spellId or not IsTrackedSpell(spellId) then return end
    self:ForgetKnown(self:Canonical(sender), spellId)
end

--------------------------------------------------------------------------------
-- Combat log — chemin chaud
--------------------------------------------------------------------------------
-- On ecoute SPELL_CAST_SUCCESS, pas SPELL_INTERRUPT : un kick lance dans le
-- vide part quand meme en cooldown mais ne genere aucun SPELL_INTERRUPT. Ecouter
-- le mauvais evenement ferait croire le sort encore disponible — c'est le bug
-- qui tue la credibilite du module, et de la rotation d'interrupt qui s'appuie
-- dessus.

local CombatLogGetCurrentEventInfo = CombatLogGetCurrentEventInfo
local playerGUID

--- Sort suivi correspondant a un cast. Compare l'id exact, puis le NOM : en
-- classic un sort a un id par rang, et la table ne porte que l'id du rang 1
-- (Kick rang 5 = 11297, meme nom).
function M:MatchOwnSpell(spellId, spellName)
    local spells = self.mySpells
    if not spells then return nil end
    for i = 1, #spells do
        if spells[i].spellId == spellId then return spells[i] end
    end
    spellName = spellName or ns.GetSpellName(spellId)
    if not spellName then return nil end
    for i = 1, #spells do
        local entry = spells[i]
        entry.name = entry.name or ns.GetSpellName(entry.spellId)
        if entry.name == spellName then return entry end
    end
    return nil
end

--- Son propre cast d'un sort suivi : relire le cooldown puis l'annoncer.
-- Chemin commun au combat log et a UNIT_SPELLCAST_SUCCEEDED. Les ids sont ceux
-- de l'entree (rang 1), jamais celui du rang lance.
function M:OnOwnCast(entry)
    local spellId, kind = entry.spellId, entry.kind
    -- Le cooldown n'est pas encore arme a l'instant du cast.
    self:Schedule("read_" .. spellId, READ_DELAY, function()
        local remaining, duration, secret = self:ReadOwn(spellId, kind)
        if secret then
            -- Cooldown illisible (combat, retail 12.x) : on annonce la duree
            -- apprise hors combat, corrigee a la sortie de combat.
            local source = "self"
            duration = LearnedDurations()[spellId]
            if not duration then
                duration, source = BASE_COOLDOWN[spellId], "static"
            end
            if not duration then
                ns.Debug("CD Tracker : cooldown secret et duree inconnue pour", spellId)
                return
            end
            remaining = duration
            local me = UnitFullName("player")
            if me then self:Record(me, spellId, remaining, duration, source, kind) end
        end
        if remaining and remaining > 0 then
            self:Broadcast(spellId, remaining, duration, kind)
        end
    end)
end

local function OnCombatLog()
    local _, sub, _, srcGUID, _, _, _, _, _, _, _, spellId, spellName = CombatLogGetCurrentEventInfo()
    if sub ~= "SPELL_CAST_SUCCESS" or srcGUID ~= playerGUID then return end

    local entry = M:MatchOwnSpell(spellId, spellName)
    if entry then M:OnOwnCast(entry) end
end

--- Retail 12.x : le combat log est illisible, le cast du joueur se lit sur
-- UNIT_SPELLCAST_SUCCEEDED (spellId lisible pour "player").
function M:UNIT_SPELLCAST_SUCCEEDED(_, unit, _, spellId)
    if ns.IsSecret(unit) or unit ~= "player" then return end
    if ns.IsSecret(spellId) or type(spellId) ~= "number" then return end
    local entry = self:MatchOwnSpell(spellId)
    if entry then self:OnOwnCast(entry) end
end

--------------------------------------------------------------------------------
-- LibOpenRaid (retail uniquement)
--------------------------------------------------------------------------------
-- La bibliotheque couvre les joueurs qui ne font pas tourner MyBossSuite mais
-- un addon qui l'embarque (Details!, OmniCD...). Elle ne se charge pas hors
-- retail : `LibStub:GetLibrary(..., true)` rend alors nil, et le module
-- fonctionne exactement pareil, juste avec une source de moins.

function M:GetLib()
    local libStub = _G.LibStub
    if not libStub or not libStub.GetLibrary then return nil end
    local ok, lib = pcall(libStub.GetLibrary, libStub, "LibOpenRaid-1.0", true)
    return ok and lib or nil
end

--- Lecture defensive de `GetCooldownStatusFromCooldownInfo`.
-- `docs.txt` de la bibliotheque se contredit sur l'ordre des retours (deux
-- blocs, deux ordres differents pour `timeLeft` et `percent`). La source fait
-- foi — `isReady, percent, timeLeft, charges, minValue, maxValue, currentValue,
-- duration` — mais on valide quand meme le resultat : mieux vaut ignorer une
-- mise a jour qu'afficher une barre fausse si l'amont reordonne un jour.
function M:ReadLibCooldown(lib, cooldownInfo)
    local ok, isReady, _, timeLeft, _, _, _, _, duration =
        pcall(lib.GetCooldownStatusFromCooldownInfo, cooldownInfo)
    if not ok then return nil end
    if isReady then return 0, tonumber(duration) or 0 end

    timeLeft = tonumber(timeLeft)
    duration = tonumber(duration)
    if not timeLeft or not duration or duration <= 0 then return nil end
    if timeLeft < 0 or timeLeft > duration + 1 then return nil end
    return timeLeft, duration
end

function M:OnLibCooldown(unitId, spellId, cooldownInfo)
    local lib = self.lib
    if not lib then return end
    if ns.IsSecret(unitId) or ns.IsSecret(spellId) then return end
    local unit = UnitFullName(unitId)
    if not unit then return end
    unit = self:Canonical(unit)
    -- Ses propres cooldowns sont deja lus a la source : ne pas les degrader.
    if unit == UnitFullName("player") then return end

    self:NoteKnown(unit, spellId)
    local remaining, duration = self:ReadLibCooldown(lib, cooldownInfo)
    if not remaining then return end
    self:Record(unit, spellId, remaining, duration, "lor")
end

--- La lib embarquee n'enregistre aucun evenement quand le toc depasse 11.99.99
-- (LibOpenRaid.lua, `canRegisterEvents`) : elle se charge mais reste muette.
local function LibIsInert()
    local toc = select(4, GetBuildInfo())
    return type(toc) == "number" and toc > 119999
end

function M:HookLib()
    self.lib, self.libInert, self.libWhyFail = nil, nil, nil
    local lib = self:GetLib()
    if not lib then return false end
    if not lib.RegisterCallback then
        self.libWhyFail = "chargee mais sans RegisterCallback (version inattendue)"
        return false
    end
    if LibIsInert() then
        self.libInert = true
        return false
    end

    -- Signature de la lib : RegisterCallback(addonObject, event, nomDeMethode),
    -- appel POINT. Elle rappelle ensuite addonObject[nomDeMethode](...) SANS
    -- self : on lui passe un relais plutot que le module, pour ne pas lui
    -- laisser la main sur nos propres champs.
    self.libRelay = self.libRelay or {
        OnCooldownUpdate = function(unitId, spellId, cooldownInfo)
            M:OnLibCooldown(unitId, spellId, cooldownInfo)
        end,
    }
    local ok, registered = pcall(lib.RegisterCallback, self.libRelay, "CooldownUpdate", "OnCooldownUpdate")
    if not ok or registered ~= true then
        self.libWhyFail = "inscription refusee (" .. tostring(registered) .. ")"
        return false
    end
    self.lib = lib
    if lib.RequestAllData then pcall(lib.RequestAllData) end
    return true
end

function M:UnhookLib()
    local lib = self.lib
    if lib and lib.UnregisterCallback and self.libRelay then
        pcall(lib.UnregisterCallback, self.libRelay, "CooldownUpdate", "OnCooldownUpdate")
    end
    self.lib, self.libInert = nil, nil
end

--------------------------------------------------------------------------------
-- Etat lisible (/mbs cd)
--------------------------------------------------------------------------------

function M:Status()
    local counts = { self = 0, mbs = 0, lor = 0, static = 0 }
    local units = 0
    for _, byUnit in pairs(tracked) do
        units = units + 1
        for _, entry in pairs(byUnit) do
            counts[entry.source] = (counts[entry.source] or 0) + 1
        end
    end
    return {
        units    = units,
        counts   = counts,
        mySpells = #self:MySpells(),
        lib      = self.lib ~= nil,
        -- Pourquoi la lib manque : ce n'est pas la meme chose de ne pas l'avoir
        -- installee et de tourner sur un client ou elle refuse de se charger.
        libWhy   = self.lib and "active"
            or (self.libInert and "inerte (build > 11.99.99 : la bibliotheque n'ecoute rien)")
            or (self.libWhyFail and ("presente, " .. self.libWhyFail))
            or (ns.isRetail and "absente (non chargee)" or "absente (ne se charge pas hors retail)"),
    }
end

--- Liste triee par temps restant : ce que /mbs cd list affiche.
function M:List()
    local out = {}
    for unit, byUnit in pairs(tracked) do
        for spellId, entry in pairs(byUnit) do
            out[#out + 1] = {
                unit      = unit,
                spellId   = spellId,
                remaining = math.max(0, entry.start + entry.duration - GetTime()),
                source    = entry.source,
                kind      = entry.kind,
            }
        end
    end
    table.sort(out, function(a, b)
        if a.remaining ~= b.remaining then return a.remaining < b.remaining end
        return tostring(a.unit) < tostring(b.unit)
    end)
    return out
end

--------------------------------------------------------------------------------
-- Groupe
--------------------------------------------------------------------------------

--- Oublie ceux qui ne sont plus la. Une barre qui continue a tourner pour un
-- joueur parti est un mensonge tranquille.
function M:PruneRoster()
    self:ForgetRoster()
    local present = {}
    local me = UnitFullName("player")
    if me then present[me] = true end
    local prefix, count = ns.GroupUnitPrefix()
    for i = 1, count do
        local unit = UnitFullName(prefix .. i)
        if unit then present[unit] = true end
    end

    for unit in pairs(tracked) do
        if not present[unit] then self:ClearUnit(unit) end
    end
    local forgotten = false
    for unit in pairs(self.known) do
        if not present[unit] then
            self.known[unit] = nil
            forgotten = true
        end
    end
    if forgotten then ns.EventBus:Fire("CD_KNOWN_CHANGED") end
end

function M:GROUP_ROSTER_UPDATE()
    self:PruneRoster()
    -- Nouveau groupe : on se presente, et on demande aux autres de le faire.
    self:SayHello()
end

function M:PLAYER_ENTERING_WORLD()
    playerGUID = UnitGUID("player")
    self:ForgetRoster()
    self:ForgetMySpells()
    self:ReadAllOwn()
    self:GROUP_ROSTER_UPDATE()
end

--- Un changement de talents (ou de spec) change la liste des sorts connus.
-- Un sort perdu est annonce (`CDLOST`) : sans ca, les pairs continuent de
-- designer un joueur qui n'a plus son interrupt.
local LOST_CHECK_DELAY = 3

function M:SPELLS_CHANGED()
    local old = self.mySpells
    self:ForgetMySpells()
    self:ReadAllOwn()
    if not old then return end

    -- SPELLS_CHANGED tombe aussi pendant un rechargement du grimoire (zone,
    -- changement de spe), quand il est encore vide. La perte n'est jugee
    -- qu'une fois le grimoire stable : la liste de reference est celle d'avant
    -- la premiere salve, le verdict tombe LOST_CHECK_DELAY apres la derniere.
    self.lostCheckBase = self.lostCheckBase or old
    self:Schedule("lostCheck", LOST_CHECK_DELAY, function() self:CheckLostSpells() end)
end

function M:CheckLostSpells()
    local old = self.lostCheckBase
    self.lostCheckBase = nil
    if not old then return end
    self:ForgetMySpells()
    local current = {}
    local spells = self:MySpells()
    for i = 1, #spells do current[spells[i].spellId] = true end
    local me = UnitFullName("player")
    -- Seul un sort deja annonce au groupe est retire : annonce coupee depuis
    -- le debut, les pairs ne le connaissent pas.
    for i = 1, #old do
        local spellId = old[i].spellId
        if not current[spellId] then
            if me then self:ForgetKnown(me, spellId) end
            local announced = AnnouncedSpells()
            if announced[spellId] then
                announced[spellId] = nil
                Comm:Send("CDLOST", spellId)
            end
        end
    end
end

--- Sorti de combat : relit les cooldowns qui etaient secrets, et corrige ce
-- qu'on avait annonce a la duree apprise.
function M:PLAYER_REGEN_ENABLED()
    if not self.pendingReread then return end
    self.pendingReread = nil
    self:BroadcastAll()
end

--------------------------------------------------------------------------------
-- Cycle de vie
--------------------------------------------------------------------------------

function M:OnInitialize()
    self.known = self.known or {}
    self:GetGroup()
end

function M:OnEnable()
    self.known = self.known or {}
    playerGUID = UnitGUID("player")
    self:ForgetMySpells()

    if ns.has.combatLog then
        self:RegisterRawEvent("COMBAT_LOG_EVENT_UNFILTERED", OnCombatLog)
    else
        self:RegisterEvent("UNIT_SPELLCAST_SUCCEEDED")
    end
    self:RegisterEvent("PLAYER_REGEN_ENABLED")
    self:RegisterEvent("GROUP_ROSTER_UPDATE")
    self:RegisterEvent("PLAYER_ENTERING_WORLD")
    if ns.EventExists("SPELLS_CHANGED") then
        self:RegisterEvent("SPELLS_CHANGED")
    end

    Comm:On("CD", function(sender, ...) self:OnCooldownMessage(sender, ...) end)
    Comm:On("CDREQ", function() self:AnswerRequest() end)
    Comm:On("CDLOST", function(sender, ...) self:OnLostMessage(sender, ...) end)

    self:HookLib()
    self:ReadAllOwn()
    self:PruneRoster()

    -- On se presente une fois en arrivant : les pairs deja en place n'ont aucune
    -- raison de reparler tout seuls.
    lastAnswer = 0
    self:SayHello()
end

function M:OnDisable()
    self:UnregisterAllEvents()
    self:UnregisterAllMessages()
    self:CancelAllTimers()
    Comm:Off("CD")
    Comm:Off("CDREQ")
    Comm:Off("CDLOST")
    self.lostCheckBase = nil
    self:UnhookLib()
    self:ClearAll()
    self.known = {}
    self.pendingReread = nil
    self:ForgetMySpells()
    self:ForgetRoster()
    lastAnswer = 0
    if self.group then self.group:StopAll() end
end
