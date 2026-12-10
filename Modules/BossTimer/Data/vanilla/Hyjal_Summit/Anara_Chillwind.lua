-- Anara Chillwind — flavor vanilla (npcId 249787)
--
-- GENERE PAR tools/wcl-ingest/wcl_ingest.py — mediane des deltas mesures.
-- Rencontre WCL : ? | logs retenus : 40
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

ns.BossTimerData[249787] = {
    name        = "Anara Chillwind",
    kind        = "raid",
    encounterId = 3341,
    npcIds      = { 265464 },
    flavors     = { vanilla = true },
    zone        = "Hyjal Summit",
    timers      = {
        -- 40 log(s), sigma pull 0.36s / interval 32.51s
        {
            trigger  = "PULL",
            time     = 7.5,
            spellId  = 1271351,
            castTime = 1.5,
            bar      = true,
            variable = true,
        },
        -- 15 log(s), sigma pull 0.76s / interval 25.19s
        {
            trigger  = "PULL",
            time     = 9.4,
            spellId  = 1271357,
            bar      = true,
            variable = true,
        },
        -- 15 log(s), sigma pull 0.76s / interval 15.17s
        {
            trigger  = "PULL",
            time     = 9.4,
            spellId  = 1271414,
            bar      = true,
            variable = true,
        },
        -- 40 log(s), sigma pull 0.19s / interval 38.03s
        {
            trigger  = "PULL",
            time     = 12.3,
            spellId  = 1270650,
            castTime = 1.5,
            bar      = true,
            variable = true,
        },
        -- 40 log(s), sigma pull 0.19s / interval 36.05s
        {
            trigger  = "PULL",
            time     = 18.2,
            spellId  = 1286114,
            castTime = 2.5,
            bar      = true,
            variable = true,
        },
        -- 40 log(s), sigma pull 0.14s / interval 0.16s
        {
            trigger  = "PULL",
            time     = 62.5,
            spellId  = 1271632,
            castTime = 2,
            bar      = true,
        },
        -- 40 log(s), sigma pull 0.15s / interval 0.0s
        {
            trigger    = "PULL",
            time       = 65.2,
            spellId    = 1288388,
            castTime   = 1,
            warnBefore = 5,
            announce   = "Défensif de raid",
            bar        = true,
        },
        -- 40 log(s), sigma pull 0.19s / interval 0.15s
        {
            trigger        = "PULL",
            time           = 82.7,
            spellId        = 1271352,
            castTime       = 1.5,
            repeatInterval = 31.6,
            bar            = true,
        },
        -- 40 log(s), sigma pull 0.2s / interval 0.26s
        {
            trigger        = "PULL",
            time           = 92.4,
            spellId        = 1270651,
            castTime       = 1.5,
            repeatInterval = 31.6,
            bar            = true,
        },
        -- 37 log(s), sigma pull 0.16s / interval 0.0s
        {
            trigger    = "PULL",
            time       = 141.5,
            spellId    = 1293989,
            castTime   = 2,
            warnBefore = 5,
            announce   = "Singularity : burst maxi",
            countdown  = 3,
            flash      = true,
            bar        = true,
        },
        -- 37 log(s), sigma pull 0.16s / interval 2.41s
        {
            trigger = "PULL",
            time    = 141.5,
            spellId = 1293991,
            bar     = true,
        },
    },
}

-- ENCOUNTER_START livre un encounterID, pas un npcId.
ns.BossTimerEncounter[3341] = 249787
