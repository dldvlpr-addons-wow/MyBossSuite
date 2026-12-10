-- Chillhowl — flavor vanilla (npcId 259867)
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

ns.BossTimerData[259867] = {
    name        = "Chillhowl",
    kind        = "raid",
    encounterId = 3491,
    flavors     = { vanilla = true },
    zone        = "Barrow Deeps",
    timers      = {
        -- 40 log(s), sigma pull 0.19s / interval 4.31s
        {
            trigger        = "PULL",
            time           = 9.3,
            spellId        = 1302623,
            castTime       = 1,
            repeatInterval = 9.8,
            bar            = true,
            variable       = true,
        },
        -- 40 log(s), sigma pull 0.6s / interval 4.25s
        {
            trigger        = "PULL",
            time           = 11.9,
            spellId        = 1302987,
            repeatInterval = 9.8,
            announce       = "Bougez, 25 m des ciblés",
            flash          = true,
            bar            = true,
            variable       = true,
        },
        -- 40 log(s), sigma pull 0.2s / interval 4.28s
        {
            trigger        = "PULL",
            time           = 15.6,
            spellId        = 1302766,
            repeatInterval = 24.4,
            bar            = true,
            variable       = true,
        },
        -- 40 log(s), sigma pull 0.2s / interval 4.28s
        {
            trigger        = "PULL",
            time           = 17.1,
            spellId        = 1302770,
            castTime       = 1.5,
            repeatInterval = 24.4,
            bar            = true,
            variable       = true,
        },
        -- 40 log(s), sigma pull 4.21s / interval 0.28s
        -- TODO phase ? premier cast disperse (sigma 4.21s) mais cadence serree (sigma 0.28s)
        {
            trigger        = "PULL",
            time           = 39.2,
            spellId        = 1302882,
            repeatInterval = 51,
            warnBefore     = 5,
            announce       = "Défensif de raid",
            bar            = true,
            provisional    = true,
        },
        -- 40 log(s), sigma pull 4.21s / interval 0.28s
        -- TODO phase ? premier cast disperse (sigma 4.21s) mais cadence serree (sigma 0.28s)
        {
            trigger        = "PULL",
            time           = 50.2,
            spellId        = 1304936,
            castTime       = 1,
            repeatInterval = 51,
            warnBefore     = 5,
            announce       = "Sortez à 20 m du boss",
            bar            = true,
            provisional    = true,
        },
        -- 28 log(s), sigma pull 46.17s / interval 26.47s
        {
            trigger  = "PULL",
            time     = 74.6,
            spellId  = 1305338,
            bar      = true,
            variable = true,
        },
    },
}

-- ENCOUNTER_START livre un encounterID, pas un npcId.
ns.BossTimerEncounter[3491] = 259867
