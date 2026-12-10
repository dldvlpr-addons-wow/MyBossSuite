-- Bandalar — flavor vanilla (npcId 249790)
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

ns.BossTimerData[249790] = {
    name        = "Bandalar",
    kind        = "raid",
    encounterId = 3337,
    flavors     = { vanilla = true },
    zone        = "Hyjal Summit",
    timers      = {
        -- 40 log(s), sigma pull 1.62s / interval 1.68s
        {
            trigger        = "PULL",
            time           = 14.4,
            spellId        = 1250494,
            castTime       = 1,
            repeatInterval = 20.6,
            warnBefore     = 5,
            announce       = "Défensif tank",
            bar            = true,
        },
        -- 40 log(s), sigma pull 0.21s / interval 0.18s
        {
            trigger        = "PULL",
            time           = 20.6,
            spellId        = 1250316,
            repeatInterval = 60.7,
            bar            = true,
        },
        -- 40 log(s), sigma pull 0.32s / interval 15.77s
        {
            trigger  = "PULL",
            time     = 21.8,
            spellId  = 1250320,
            bar      = true,
            variable = true,
        },
        -- 40 log(s), sigma pull 0.37s / interval 0.24s
        {
            trigger        = "PULL",
            time           = 49,
            spellId        = 1250381,
            castTime       = 3,
            repeatInterval = 60.7,
            warnBefore     = 5,
            announce       = "Dispel les racines",
            bar            = true,
        },
        -- 40 log(s), sigma pull 0.39s / interval 0.26s
        {
            trigger        = "PULL",
            time           = 51.6,
            spellId        = 1250387,
            castTime       = 2,
            repeatInterval = 60.7,
            warnBefore     = 5,
            announce       = "Écartez-vous de 11 m",
            countdown      = 3,
            flash          = true,
            bar            = true,
        },
    },
}

-- ENCOUNTER_START livre un encounterID, pas un npcId.
ns.BossTimerEncounter[3337] = 249790
