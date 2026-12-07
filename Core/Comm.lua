-- Core/Comm.lua
-- Messages addon entre joueurs du groupe : un prefixe, un canal choisi tout
-- seul (raid, groupe, ou groupe d'instance), des messages types.
--
-- Ce qui justifie une couche a part plutot que trois appels dans le module
-- boss : le canal depend du client et du type de groupe, ses propres messages
-- reviennent en echo, et la version du protocole doit pouvoir changer sans que
-- deux joueurs a des versions differentes se corrompent mutuellement.
--
-- Format : "<version>\t<type>\t<champ>\t<champ>..." — des champs textuels
-- separes par des tabulations, jamais de serialisation Lua : un message
-- addon est limite a 255 octets et doit rester lisible dans un log.

local _, ns = ...

local Comm = {}
ns.Comm = Comm

local PREFIX  = "MBS"
local VERSION = "1"
local MAX_LEN = 250

Comm.prefix   = PREFIX
Comm.version  = VERSION
Comm.handlers = {}    -- [type] = fn(sender, ...)
Comm.sent     = 0
Comm.received = 0

--------------------------------------------------------------------------------
-- Identite
--------------------------------------------------------------------------------

--- Le nom d'expediteur d'un message addon est "Nom" ou "Nom-Royaume" : on
-- compare le nom court. Un homonyme d'un autre royaume passerait pour soi,
-- c'est un risque assume face a la certitude de l'echo de ses propres messages.
-- L'expediteur porte le nom brut du personnage : UnitNameUnmodified (12.x,
-- Forever) le rend, la ou UnitName peut rendre un nom d'affichage modifie.
local PlayerNameOf = _G.UnitNameUnmodified or UnitName

function ns.IsOwnName(name)
    if not name then return false end
    local short = name:match("^([^%-]+)") or name
    return short == PlayerNameOf("player")
end

--------------------------------------------------------------------------------
-- Envoi
--------------------------------------------------------------------------------

--- Envoie un message type au groupe. Retourne false hors groupe, ou si le
-- client ne sait pas envoyer : l'appelant n'a rien a faire de plus, la
-- synchronisation est un bonus quand elle est possible.
function Comm:Send(msgType, ...)
    local channel = ns.GetGroupChannel()
    if not channel or not ns.SendAddonMessage then return false end

    local n = select("#", ...)
    local message = VERSION .. "\t" .. msgType
    for i = 1, n do
        message = message .. "\t" .. tostring((select(i, ...)))
    end
    if #message > MAX_LEN then return false end

    return self:Transmit(message, channel, true)
end

-- Enum.SendAddonMessageResult (retail) : 0 succes, 3 et 8 throttle, 11
-- verrouillage en rencontre / donjon. Les anciens clients ne rendent rien.
local RESULT_THROTTLED = { [3] = true, [8] = true }
local RETRY_DELAY = 1

--- Envoi effectif. Un message refuse pour throttle est retente une fois ; tout
-- autre refus est perdu, et le dernier code reste lisible (`lastResult`) pour
-- que /mbs l'affiche au lieu de laisser croire que la sync passe.
local InChatMessagingLockdown = C_ChatInfo and C_ChatInfo.InChatMessagingLockdown

function Comm:Transmit(message, channel, retry)
    -- Verrouillage de messagerie (rencontre, cle : WoW Forever et retail 12.x) :
    -- le client refuserait (code 11). Pas de file : le verrou tombe avec la
    -- rencontre, et son etat n'a alors plus de valeur.
    if InChatMessagingLockdown and InChatMessagingLockdown() then
        self.lastResult = "verrouillage"
        self.refused = (self.refused or 0) + 1
        self.lastRefused = "verrouillage"
        return false
    end
    local ok, result = pcall(ns.SendAddonMessage, PREFIX, message, channel)
    local success = ok and (result == nil or result == true or result == 0)
    if ok then self.lastResult = result else self.lastResult = "erreur" end
    if success then
        self.sent = self.sent + 1
        return true
    end
    -- Garde le dernier refus : un envoi reussi ensuite ne doit pas l'effacer.
    self.refused = (self.refused or 0) + 1
    self.lastRefused = self.lastResult
    if retry and ok and RESULT_THROTTLED[result] then
        ns.Timer.After(RETRY_DELAY, function()
            -- Le groupe a pu changer entre-temps : canal relu.
            local current = ns.GetGroupChannel()
            if current then self:Transmit(message, current, false) end
        end)
    end
    return false
end

--------------------------------------------------------------------------------
-- Reception
--------------------------------------------------------------------------------

function Comm:On(msgType, fn)
    self.handlers[msgType] = fn
end

function Comm:Off(msgType)
    self.handlers[msgType] = nil
end

--- Decoupe sans strsplit : la version du mock n'en gere que deux champs, et
-- une petite table par message recu ne coute rien au rythme ou ils arrivent.
local function Split(message)
    local fields = {}
    for field in (message .. "\t"):gmatch("([^\t]*)\t") do
        fields[#fields + 1] = field
    end
    return fields
end

-- Seuls les canaux de groupe font foi : un chuchotement ou un canal de guilde
-- viendrait de quelqu'un hors du groupe, qui n'a pas a piloter un pull ou un
-- kill.
local GROUP_CHANNELS = { PARTY = true, RAID = true, INSTANCE_CHAT = true }

function Comm:Receive(prefix, message, channel, sender)
    -- Charge secrete (verrouillage de messagerie) : illisible, ignoree.
    if ns.IsSecret(prefix) or ns.IsSecret(message) or ns.IsSecret(sender) then return end
    if prefix ~= PREFIX or type(message) ~= "string" then return end
    if not GROUP_CHANNELS[channel] then return end
    if ns.IsOwnName(sender) then return end

    local fields = Split(message)
    if fields[1] ~= VERSION then return end
    local handler = self.handlers[fields[2]]
    if not handler then return end

    self.received = self.received + 1
    handler(sender, unpack(fields, 3, #fields))
end

--------------------------------------------------------------------------------
-- Init
--------------------------------------------------------------------------------

-- Prefixe refuse (limite atteinte) : CHAT_MSG_ADDON n'arrivera jamais. Le
-- statut doit le dire. Retail rend un Enum (0 = succes), les anciens clients
-- un booleen ou rien.
Comm.prefixOk = false
if ns.RegisterAddonMessagePrefix then
    local ok, result = pcall(ns.RegisterAddonMessagePrefix, PREFIX)
    Comm.prefixOk = ok and (result == nil or result == true or result == 0)
end

--- Ligne d'etat commune aux statuts qui dependent de la synchronisation.
function Comm:StatusText()
    local parts = { ("envoyes %d / recus %d"):format(self.sent, self.received) }
    if not self.prefixOk then
        parts[#parts + 1] = "|cffff5555prefixe refuse par le client|r"
    end
    if self.refused and self.refused > 0 then
        parts[#parts + 1] = ("|cffff5555%d envoi(s) refuse(s), dernier code %s|r")
            :format(self.refused, tostring(self.lastRefused))
    end
    return table.concat(parts, "   ")
end

ns.EventBus:RegisterEvent("CHAT_MSG_ADDON", function(_, prefix, message, channel, sender)
    Comm:Receive(prefix, message, channel, sender)
end)
