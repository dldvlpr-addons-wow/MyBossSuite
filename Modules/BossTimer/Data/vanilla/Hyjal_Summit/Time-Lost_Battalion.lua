-- Time-Lost Battalion — flavor vanilla (npcId 250081)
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

ns.BossTimerData[250081] = {
    name        = "Time-Lost Battalion",
    kind        = "raid",
    encounterId = 3339,
    npcIds      = { 250080, 261790 },
    flavors     = { vanilla = true },
    zone        = "Hyjal Summit",
    timers      = {
        -- 40 log(s), sigma pull 34.5s / interval 74.13s
        {
            trigger  = "PULL",
            time     = 8.5,
            spellId  = 1290793,
            bar      = true,
            variable = true,
        },
        -- 39 log(s), sigma pull 67.27s / interval 38.78s
        {
            trigger  = "PULL",
            time     = 10.1,
            spellId  = 1313148,
            bar      = true,
            variable = true,
        },
        -- 40 log(s), sigma pull 4.05s / interval 20.4s
        {
            trigger        = "PULL",
            time           = 13.6,
            spellId        = 1290729,
            castTime       = 1.5,
            repeatInterval = 172.7,
            bar            = true,
            variable       = true,
        },
        -- 40 log(s), sigma pull 2.88s / interval 18.46s
        {
            trigger        = "PULL",
            time           = 35.7,
            spellId        = 1291019,
            castTime       = 3,
            repeatInterval = 175.6,
            bar            = true,
            variable       = true,
        },
        -- 40 log(s), sigma pull 4.36s / interval 37.81s
        {
            trigger  = "PULL",
            time     = 47.9,
            spellId  = 1313152,
            announce = "Dispel malédiction",
            bar      = true,
            variable = true,
        },
        -- 40 log(s), sigma pull 4.94s / interval 48.78s
        {
            trigger  = "PULL",
            time     = 58,
            spellId  = 1291084,
            announce = "Écartez-vous du groupe",
            flash    = true,
            bar      = true,
            variable = true,
        },
        -- 40 log(s), sigma pull 4.94s / interval 48.78s
        {
            trigger  = "PULL",
            time     = 58,
            spellId  = 1291082,
            bar      = true,
            variable = true,
        },
        -- 40 log(s), sigma pull 4.94s / interval 49.51s
        {
            trigger  = "PULL",
            time     = 60.5,
            spellId  = 1291080,
            castTime = 2,
            bar      = true,
            variable = true,
        },
        -- 40 log(s), sigma pull 4.38s / interval 20.26s
        {
            trigger        = "PULL",
            time           = 71.8,
            spellId        = 1291107,
            castTime       = 4,
            repeatInterval = 181.1,
            announce       = "Défensif de raid",
            bar            = true,
            variable       = true,
        },
        -- 35 log(s), sigma pull 6.17s / interval 0.0s
        {
            trigger  = "PULL",
            time     = 101.5,
            spellId  = 1291138,
            castTime = 4,
            bar      = true,
            variable = true,
        },
        -- 40 log(s), sigma pull 9.08s / interval 24.9s
        {
            trigger  = "PULL",
            time     = 111.3,
            spellId  = 1291146,
            bar      = true,
            variable = true,
        },
        -- 40 log(s), sigma pull 10.8s / interval 39.7s
        {
            trigger  = "PULL",
            time     = 117.6,
            spellId  = 1313321,
            bar      = true,
            variable = true,
        },
        -- 4 log(s), sigma pull 2.0s / interval 0.0s
        {
            trigger = "PULL",
            time    = 129.5,
            spellId = 1291139,
            bar     = true,
        },
        -- 40 log(s), sigma pull 9.15s / interval 42.24s
        {
            trigger        = "PULL",
            time           = 136.5,
            spellId        = 1291148,
            repeatInterval = 48.6,
            bar            = true,
            variable       = true,
        },
    },
}

-- ENCOUNTER_START livre un encounterID, pas un npcId.
ns.BossTimerEncounter[3339] = 250081
