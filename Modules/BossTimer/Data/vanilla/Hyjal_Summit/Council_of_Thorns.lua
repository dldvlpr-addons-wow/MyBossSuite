-- Council of Thorns — flavor vanilla (npcId 250084)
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

ns.BossTimerData[250084] = {
    name        = "Council of Thorns",
    kind        = "raid",
    encounterId = 3347,
    npcIds      = { 250082, 250083, 250085 },
    flavors     = { vanilla = true },
    zone        = "Hyjal Summit",
    timers      = {
        -- 30 log(s), sigma pull 0.17s / interval 0.87s
        {
            trigger        = "PULL",
            time           = 5.2,
            spellId        = 1280669,
            castTime       = 1.5,
            repeatInterval = 6.5,
            bar            = true,
        },
        -- 30 log(s), sigma pull 0.37s / interval 0.19s
        {
            trigger        = "PULL",
            time           = 6.1,
            spellId        = 1289136,
            repeatInterval = 70.4,
            bar            = true,
        },
        -- 30 log(s), sigma pull 1.12s / interval 4.85s
        {
            trigger        = "PULL",
            time           = 7,
            spellId        = 1280468,
            repeatInterval = 17,
            bar            = true,
            variable       = true,
        },
        -- 30 log(s), sigma pull 6.59s / interval 11.18s
        {
            trigger  = "PULL",
            time     = 8.8,
            spellId  = 1335345,
            bar      = true,
            variable = true,
        },
        -- 30 log(s), sigma pull 0.53s / interval 19.37s
        {
            trigger  = "PULL",
            time     = 10.9,
            spellId  = 1289140,
            bar      = true,
            variable = true,
        },
        -- 30 log(s), sigma pull 0.26s / interval 0.7s
        {
            trigger        = "PULL",
            time           = 10.9,
            spellId        = 1289128,
            repeatInterval = 20.6,
            bar            = true,
        },
        -- 30 log(s), sigma pull 0.75s / interval 2.85s
        {
            trigger        = "PULL",
            time           = 12.1,
            spellId        = 1280564,
            repeatInterval = 20.6,
            bar            = true,
            variable       = true,
        },
        -- 30 log(s), sigma pull 0.43s / interval 18.68s
        {
            trigger  = "PULL",
            time     = 12.1,
            spellId  = 1289142,
            bar      = true,
            variable = true,
        },
        -- 30 log(s), sigma pull 0.91s / interval 3.02s
        {
            trigger        = "PULL",
            time           = 15.8,
            spellId        = 1281765,
            repeatInterval = 30.3,
            bar            = true,
            variable       = true,
        },
        -- 30 log(s), sigma pull 0.55s / interval 0.34s
        {
            trigger        = "PULL",
            time           = 17,
            spellId        = 1289141,
            repeatInterval = 70.4,
            bar            = true,
        },
        -- 30 log(s), sigma pull 0.25s / interval 45.47s
        {
            trigger  = "PULL",
            time     = 22.2,
            spellId  = 1280634,
            castTime = 1.5,
            announce = "Interrompez Tranquility",
            bar      = true,
            variable = true,
        },
        -- 30 log(s), sigma pull 0.47s / interval 0.29s
        {
            trigger        = "PULL",
            time           = 21.8,
            spellId        = 1289238,
            repeatInterval = 70.4,
            bar            = true,
        },
        -- 30 log(s), sigma pull 2.2s / interval 46.9s
        {
            trigger  = "PULL",
            time     = 19.1,
            spellId  = 1280472,
            castTime = 3,
            bar      = true,
            variable = true,
        },
        -- 30 log(s), sigma pull 0.16s / interval 0.39s
        {
            trigger        = "PULL",
            time           = 33.4,
            spellId        = 1289129,
            castTime       = 3,
            repeatInterval = 34,
            warnBefore     = 5,
            announce       = "À 28 m de Sendariel",
            countdown      = 3,
            flash          = true,
            bar            = true,
        },
        -- 30 log(s), sigma pull 0.37s / interval 5.04s
        {
            trigger        = "PULL",
            time           = 36.1,
            spellId        = 1289137,
            repeatInterval = 70.4,
            bar            = true,
            variable       = true,
        },
        -- 30 log(s), sigma pull 0.7s / interval 14.92s
        {
            trigger  = "PULL",
            time     = 40.4,
            spellId  = 1289144,
            bar      = true,
            variable = true,
        },
        -- 30 log(s), sigma pull 0.99s / interval 1.11s
        {
            trigger        = "PULL",
            time           = 47.3,
            spellId        = 1289133,
            repeatInterval = 46.6,
            warnBefore     = 5,
            announce       = "Défensif raid + dispel",
            bar            = true,
        },
        -- 30 log(s), sigma pull 0.47s / interval 0.41s
        {
            trigger        = "PULL",
            time           = 61.7,
            spellId        = 1289145,
            repeatInterval = 70.4,
            bar            = true,
        },
        -- 30 log(s), sigma pull 0.36s / interval 3.52s
        {
            trigger        = "PULL",
            time           = 66.1,
            spellId        = 1289143,
            repeatInterval = 70.4,
            bar            = true,
            variable       = true,
        },
    },
}

-- ENCOUNTER_START livre un encounterID, pas un npcId.
ns.BossTimerEncounter[3347] = 250084
