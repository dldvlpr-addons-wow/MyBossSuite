-- Tracker Stillwind — flavor vanilla (npcId 250074)
--
-- GENERE PAR tools/wcl-ingest/wcl_ingest.py — mediane des deltas mesures.
-- Rencontre WCL : ? | logs retenus : 34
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

ns.BossTimerData[250074] = {
    name        = "Tracker Stillwind",
    kind        = "raid",
    encounterId = 3343,
    flavors     = { vanilla = true },
    zone        = "Hyjal Summit",
    timers      = {
        -- 34 log(s), sigma pull 3.78s / interval 7.57s
        {
            trigger        = "PULL",
            time           = 11.4,
            spellId        = 1287976,
            repeatInterval = 31.5,
            announce       = "Soins sur les marqués",
            flash          = true,
            bar            = true,
            variable       = true,
        },
        -- 34 log(s), sigma pull 0.67s / interval 24.94s
        {
            trigger  = "PULL",
            time     = 11.4,
            spellId  = 1293958,
            bar      = true,
            variable = true,
        },
        -- 34 log(s), sigma pull 0.69s / interval 24.97s
        {
            trigger  = "PULL",
            time     = 12.1,
            spellId  = 1288961,
            bar      = true,
            variable = true,
        },
        -- 34 log(s), sigma pull 0.37s / interval 0.32s
        {
            trigger        = "PULL",
            time           = 45.9,
            spellId        = 1294274,
            repeatInterval = 92.2,
            bar            = true,
        },
        -- 34 log(s), sigma pull 2.71s / interval 18.59s
        {
            trigger  = "PULL",
            time     = 54.4,
            spellId  = 1288850,
            castTime = 1,
            bar      = true,
            variable = true,
        },
        -- 34 log(s), sigma pull 0.35s / interval 16.64s
        {
            trigger        = "PULL",
            time           = 59.8,
            spellId        = 1285990,
            castTime       = 3,
            repeatInterval = 29.2,
            bar            = true,
            variable       = true,
        },
        -- 34 log(s), sigma pull 0.4s / interval 22.02s
        {
            trigger        = "PULL",
            time           = 61.7,
            spellId        = 1288908,
            repeatInterval = 25.6,
            bar            = true,
            variable       = true,
        },
        -- 34 log(s), sigma pull 0.45s / interval 0.29s
        {
            trigger        = "PULL",
            time           = 92,
            spellId        = 1294270,
            repeatInterval = 92.2,
            bar            = true,
        },
        -- 34 log(s), sigma pull 12.65s / interval 0.0s
        {
            trigger  = "PULL",
            time     = 206,
            spellId  = 1288972,
            announce = "Enrage : DPS à fond",
            bar      = true,
            variable = true,
        },
    },
}

-- ENCOUNTER_START livre un encounterID, pas un npcId.
ns.BossTimerEncounter[3343] = 250074
