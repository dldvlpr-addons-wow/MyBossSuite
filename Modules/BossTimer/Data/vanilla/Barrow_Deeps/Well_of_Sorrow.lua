-- Well of Sorrow — flavor vanilla (npcId 259866)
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

ns.BossTimerData[259866] = {
    name        = "Well of Sorrow",
    kind        = "raid",
    encounterId = 3483,
    flavors     = { vanilla = true },
    zone        = "Barrow Deeps",
    timers      = {
        -- 40 log(s), sigma pull 0.25s / interval 0.31s
        {
            trigger        = "PULL",
            time           = 13.8,
            spellId        = 1311134,
            castTime       = 3,
            repeatInterval = 30.4,
            warnBefore     = 5,
            announce       = "Écartez-vous de 10 m",
            flash          = true,
            bar            = true,
        },
        -- 40 log(s), sigma pull 1.55s / interval 1.92s
        {
            trigger        = "PULL",
            time           = 17.5,
            spellId        = 1293599,
            repeatInterval = 18.2,
            bar            = true,
        },
        -- 40 log(s), sigma pull 1.3s / interval 3.13s
        {
            trigger        = "PULL",
            time           = 25.2,
            spellId        = 1293569,
            castTime       = 2,
            repeatInterval = 27.9,
            announce       = "Défensif de raid",
            bar            = true,
            variable       = true,
        },
        -- 40 log(s), sigma pull 0.32s / interval 0.79s
        {
            trigger        = "PULL",
            time           = 30.3,
            spellId        = 1293400,
            repeatInterval = 40.1,
            warnBefore     = 5,
            announce       = "Défensif tank",
            bar            = true,
        },
        -- 2 log(s), sigma pull 0.1s / interval 0.0s
        {
            trigger = "PULL",
            time    = 240.3,
            spellId = 1335469,
            bar     = true,
        },
    },
}

-- ENCOUNTER_START livre un encounterID, pas un npcId.
ns.BossTimerEncounter[3483] = 259866
