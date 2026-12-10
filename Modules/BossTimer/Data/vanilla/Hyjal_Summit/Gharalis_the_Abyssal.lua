-- Gharalis the Abyssal — flavor vanilla (npcId 250075)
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

ns.BossTimerData[250075] = {
    name        = "Gharalis the Abyssal",
    kind        = "raid",
    encounterId = 3345,
    npcIds      = { 254472 },
    flavors     = { vanilla = true },
    zone        = "Hyjal Summit",
    timers      = {
        -- 40 log(s), sigma pull 0.2s / interval 12.92s
        {
            trigger        = "PULL",
            time           = 11.4,
            spellId        = 1263726,
            castTime       = 3,
            repeatInterval = 18.2,
            bar            = true,
            variable       = true,
        },
        -- 40 log(s), sigma pull 0.26s / interval 13.94s
        {
            trigger        = "PULL",
            time           = 14,
            spellId        = 1263086,
            castTime       = 2,
            repeatInterval = 32.8,
            announce       = "Défensif de raid",
            flash          = true,
            bar            = true,
            variable       = true,
        },
        -- 40 log(s), sigma pull 0.53s / interval 12.0s
        {
            trigger        = "PULL",
            time           = 14.4,
            spellId        = 1298627,
            repeatInterval = 19.4,
            bar            = true,
            variable       = true,
        },
        -- 40 log(s), sigma pull 0.21s / interval 13.37s
        {
            trigger        = "PULL",
            time           = 20.5,
            spellId        = 1263129,
            repeatInterval = 21.8,
            announce       = "Défensif tank",
            bar            = true,
            variable       = true,
        },
        -- 39 log(s), sigma pull 35.1s / interval 23.36s
        {
            trigger  = "PULL",
            time     = 33.1,
            spellId  = 1263738,
            bar      = true,
            variable = true,
        },
        -- 38 log(s), sigma pull 4.63s / interval 0.0s
        {
            trigger  = "PULL",
            time     = 91,
            spellId  = 1287664,
            bar      = true,
            variable = true,
        },
        -- 40 log(s), sigma pull 20.72s / interval 0.0s
        {
            trigger  = "PULL",
            time     = 160,
            spellId  = 1287735,
            bar      = true,
            variable = true,
        },
    },
}

-- ENCOUNTER_START livre un encounterID, pas un npcId.
ns.BossTimerEncounter[3345] = 250075
