-- Ancient of Decay — flavor vanilla (npcId 250076)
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

ns.BossTimerData[250076] = {
    name        = "Ancient of Decay",
    kind        = "raid",
    encounterId = 3344,
    flavors     = { vanilla = true },
    zone        = "Hyjal Summit",
    timers      = {
        -- 40 log(s), sigma pull 1.54s / interval 3.85s
        {
            trigger        = "PULL",
            time           = 8.1,
            spellId        = 1258277,
            repeatInterval = 13.4,
            bar            = true,
            variable       = true,
        },
        -- 40 log(s), sigma pull 1.39s / interval 3.61s
        {
            trigger        = "PULL",
            time           = 11.8,
            spellId        = 1258747,
            repeatInterval = 12.2,
            announce       = "Dispel Mycosis",
            flash          = true,
            bar            = true,
            variable       = true,
        },
        -- 40 log(s), sigma pull 0.25s / interval 3.7s
        {
            trigger        = "PULL",
            time           = 15.8,
            spellId        = 1258572,
            repeatInterval = 18.3,
            announce       = "Distance : 13 m du boss",
            bar            = true,
            variable       = true,
        },
        -- conserve : spell 1315458 absent des logs de ce passage
        {
            trigger        = "PULL",
            time           = 31.8,
            spellId        = 1315458,
            repeatInterval = 51,
            warnBefore     = 5,
            announce       = "Écartez-vous des Fungus",
            bar            = true,
        },
    },
}

-- ENCOUNTER_START livre un encounterID, pas un npcId.
ns.BossTimerEncounter[3344] = 250076
