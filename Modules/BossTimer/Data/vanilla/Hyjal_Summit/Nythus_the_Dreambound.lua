-- Nythus the Dreambound — flavor vanilla (npcId 250078)
--
-- GENERE PAR tools/wcl-ingest/wcl_ingest.py — mediane des deltas mesures.
-- Rencontre WCL : ? | logs retenus : 30
-- Les timers marques `variable` ont un ecart-type eleve : mecanique non
-- deterministe, la barre s'affiche comme incertaine.
--
-- Un timer PHASE compte depuis l'entree dans sa phase : il n'est mesure que
-- si cette borne a pu etre situee dans le log (seuil de vie rejoue, cast
-- declencheur, phaseTransitions). Sinon son `time` reste ecrit a la main et
-- il reste `provisional`. Meme mot sur une phase : entree proposee, a relire.
-- `-- TODO phase ?` marque un sort dont le premier cast se disperse alors que
-- sa cadence est serree : la signature d'un sort qui attend une phase.
--
-- Regeneration : `repeatInterval`, `variable`, `provisional` et le `time`
-- mesure sont reecrits ; `time` est retire d'un timer CAST/HEALTH ;
-- `encounterId` et `zone` prennent la valeur de --encounter / --zone si
-- donnes. Phases, seuils, libelles, annonces et tout autre champ ecrit a la
-- main dans la table du boss sont conserves. Les commentaires et tout code
-- hors de cette table sont regeneres : ne rien ecrire a la main en dehors.

local _, ns = ...

ns.BossTimerData[250078] = {
    name        = "Nythus the Dreambound",
    kind        = "raid",
    encounterId = 3348,
    flavors     = { vanilla = true },
    zone        = "Hyjal Summit",
    timers      = {
        -- 30 log(s), sigma pull 0.61s / interval 2.35s
        {
            trigger        = "PULL",
            time           = 11.4,
            spellId        = 1270262,
            repeatInterval = 16.6,
            bar            = true,
        },
        -- 30 log(s), sigma pull 0.61s / interval 2.35s
        {
            trigger        = "PULL",
            time           = 11.4,
            spellId        = 1296416,
            castTime       = 2,
            repeatInterval = 16.6,
            bar            = true,
        },
        -- 30 log(s), sigma pull 0.68s / interval 3.55s
        {
            trigger        = "PULL",
            time           = 16.7,
            spellId        = 1315237,
            castTime       = 3,
            repeatInterval = 18.2,
            announce       = "Swap tank",
            bar            = true,
            variable       = true,
        },
        -- 30 log(s), sigma pull 1.47s / interval 0.0s
        {
            trigger  = "PULL",
            time     = 57,
            spellId  = 1270643,
            castTime = 5,
            bar      = true,
        },
        -- 30 log(s), sigma pull 1.47s / interval 0.0s
        {
            trigger = "PULL",
            time    = 87,
            spellId = 1270648,
            bar     = true,
        },
        -- 15 log(s), sigma pull 74.37s / interval 38.74s
        {
            trigger  = "PULL",
            time     = 293.5,
            spellId  = 1271091,
            bar      = true,
            variable = true,
        },
        -- conserve : spell 1271000 absent des logs de ce passage
        {
            trigger        = "PULL",
            time           = 30.6,
            spellId        = 1271000,
            repeatInterval = 51,
            warnBefore     = 5,
            announce       = "Brambles : 5 ciblés",
            bar            = true,
        },
    },
}

-- ENCOUNTER_START livre un encounterID, pas un npcId.
ns.BossTimerEncounter[3348] = 250078
