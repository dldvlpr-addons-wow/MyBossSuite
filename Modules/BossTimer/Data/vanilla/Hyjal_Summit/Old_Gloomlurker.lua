-- Old Gloomlurker — flavor vanilla (npcId 250070)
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

ns.BossTimerData[250070] = {
    name        = "Old Gloomlurker",
    kind        = "raid",
    encounterId = 3338,
    flavors     = { vanilla = true },
    zone        = "Hyjal Summit",
    timers      = {
        -- 40 log(s), sigma pull 1.48s / interval 6.4s
        {
            trigger        = "PULL",
            time           = 17,
            spellId        = 1271848,
            repeatInterval = 18.2,
            announce       = "Défensif de raid",
            flash          = true,
            bar            = true,
            variable       = true,
        },
        -- 40 log(s), sigma pull 6.8s / interval 6.33s
        {
            trigger        = "PULL",
            time           = 33.4,
            spellId        = 1315307,
            castTime       = 3,
            repeatInterval = 43.7,
            bar            = true,
            variable       = true,
        },
        -- 40 log(s), sigma pull 5.46s / interval 10.45s
        {
            trigger        = "PULL",
            time           = 35.2,
            spellId        = 1306438,
            repeatInterval = 35.2,
            bar            = true,
            variable       = true,
        },
        -- 30 log(s), sigma pull 44.15s / interval 35.45s
        {
            trigger        = "PULL",
            time           = 37.4,
            spellId        = 1289927,
            repeatInterval = 43.7,
            bar            = true,
            variable       = true,
        },
    },
}

-- ENCOUNTER_START livre un encounterID, pas un npcId.
ns.BossTimerEncounter[3338] = 250070
