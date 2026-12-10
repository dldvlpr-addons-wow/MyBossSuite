-- Khalith the Dreadspinner — flavor vanilla (npcId 259902)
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

ns.BossTimerData[259902] = {
    name        = "Khalith the Dreadspinner",
    kind        = "raid",
    encounterId = 3489,
    npcIds      = { 271308 },
    flavors     = { vanilla = true },
    zone        = "Barrow Deeps",
    timers      = {
        -- 40 log(s), sigma pull 0.08s / interval 4.12s
        {
            trigger        = "PULL",
            time           = 1,
            spellId        = 1308207,
            castTime       = 1,
            repeatInterval = 21,
            announce       = "Fixé : kitez à l'écart",
            bar            = true,
            variable       = true,
        },
        -- 40 log(s), sigma pull 0.31s / interval 1.44s
        {
            trigger        = "PULL",
            time           = 12.7,
            spellId        = 1292327,
            castTime       = 2,
            repeatInterval = 15.4,
            bar            = true,
        },
        -- 40 log(s), sigma pull 0.23s / interval 0.63s
        {
            trigger        = "PULL",
            time           = 20.5,
            spellId        = 1292328,
            repeatInterval = 25.5,
            warnBefore     = 5,
            announce       = "Défensif de raid",
            countdown      = 3,
            flash          = true,
            bar            = true,
        },
        -- 22 log(s), sigma pull 70.55s / interval 37.75s
        {
            trigger  = "PULL",
            time     = 79,
            spellId  = 1308194,
            bar      = true,
            variable = true,
        },
        -- 5 log(s), sigma pull 47.2s / interval 0.0s
        {
            trigger  = "PULL",
            time     = 180.2,
            spellId  = 1311115,
            bar      = true,
            variable = true,
        },
    },
}

-- ENCOUNTER_START livre un encounterID, pas un npcId.
ns.BossTimerEncounter[3489] = 259902
