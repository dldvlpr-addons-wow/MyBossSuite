-- Onyxia — flavor vanilla (npcId 10184)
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

ns.BossTimerData[10184] = {
    name        = "Onyxia",
    kind        = "raid",
    encounterId = 1084,
    flavors     = { vanilla = true },
    zone        = "Onyxia's Lair",
    timers      = {
        -- 30 log(s), sigma pull 0.92s / interval 46.5s
        {
            trigger  = "PULL",
            time     = 5.9,
            spellId  = 19983,
            bar      = true,
            variable = true,
        },
        -- 30 log(s), sigma pull 3.01s / interval 60.49s
        {
            trigger  = "PULL",
            time     = 16.1,
            spellId  = 18435,
            castTime = 2,
            announce = "Sortez du cône",
            flash    = true,
            bar      = true,
            variable = true,
        },
        -- 30 log(s), sigma pull 2.92s / interval 4.66s
        {
            trigger        = "PULL",
            time           = 16.8,
            spellId        = 18500,
            castTime       = 1,
            repeatInterval = 25.3,
            bar            = true,
            variable       = true,
        },
        -- 30 log(s), sigma pull 1.52s / interval 63.91s
        {
            trigger  = "PULL",
            time     = 19,
            spellId  = 15847,
            bar      = true,
            variable = true,
        },
        -- 3 log(s), sigma pull 24.82s / interval 4.8s
        {
            trigger        = "PULL",
            time           = 85.8,
            spellId        = 20311,
            repeatInterval = 23.7,
            bar            = true,
            variable       = true,
        },
        -- 30 log(s), sigma pull 12.6s / interval 2.44s
        {
            trigger  = "PULL",
            time     = 152.5,
            spellId  = 18392,
            announce = "Écartez-vous de 10 m",
            bar      = true,
            variable = true,
        },
        -- 18 log(s), sigma pull 46.27s / interval 33.82s
        {
            trigger  = "PULL",
            time     = 227.4,
            spellId  = 1297517,
            castTime = 5,
            bar      = true,
            variable = true,
        },
        -- 18 log(s), sigma pull 46.26s / interval 33.83s
        {
            trigger  = "PULL",
            time     = 228.5,
            spellId  = 22191,
            bar      = true,
            variable = true,
        },
        -- 30 log(s), sigma pull 42.71s / interval 12.1s
        {
            trigger        = "PULL",
            time           = 341.7,
            spellId        = 22686,
            castTime       = 1.5,
            repeatInterval = 21.9,
            announce       = "Remontez les vies",
            bar            = true,
            variable       = true,
        },
        -- 30 log(s), sigma pull 44.41s / interval 10.39s
        {
            trigger        = "PULL",
            time           = 371.2,
            spellId        = 19633,
            repeatInterval = 31.5,
            bar            = true,
            variable       = true,
        },
        -- 4 log(s), sigma pull 103.24s / interval 10.32s
        {
            trigger  = "PULL",
            time     = 394.9,
            spellId  = 20279,
            bar      = true,
            variable = true,
        },
    },
}

-- ENCOUNTER_START livre un encounterID, pas un npcId.
ns.BossTimerEncounter[1084] = 10184
