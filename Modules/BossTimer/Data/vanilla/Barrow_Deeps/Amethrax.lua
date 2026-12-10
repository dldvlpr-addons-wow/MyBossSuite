-- Amethrax — flavor vanilla (npcId 259907)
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

ns.BossTimerData[259907] = {
    name        = "Amethrax",
    kind        = "raid",
    encounterId = 3484,
    flavors     = { vanilla = true },
    zone        = "Barrow Deeps",
    timers      = {
        -- 40 log(s), sigma pull 0.17s / interval 18.2s
        {
            trigger  = "PULL",
            time     = 7.7,
            spellId  = 1305867,
            castTime = 1.9,
            bar      = true,
            variable = true,
        },
        -- 40 log(s), sigma pull 0.94s / interval 0.24s
        {
            trigger        = "PULL",
            time           = 33.2,
            spellId        = 1304518,
            castTime       = 3,
            repeatInterval = 60.7,
            warnBefore     = 5,
            announce       = "Sortez de la zone",
            bar            = true,
        },
        -- 40 log(s), sigma pull 1.04s / interval 15.91s
        {
            trigger  = "PULL",
            time     = 41.2,
            spellId  = 1322304,
            castTime = 1,
            announce = "Défensif tank, 10 m du boss",
            flash    = true,
            bar      = true,
            variable = true,
        },
        -- 40 log(s), sigma pull 0.29s / interval 0.19s
        {
            trigger        = "PULL",
            time           = 63.6,
            spellId        = 1305127,
            castTime       = 3,
            repeatInterval = 60.7,
            warnBefore     = 5,
            announce       = "Expulsion : sortez de zone",
            bar            = true,
        },
    },
}

-- ENCOUNTER_START livre un encounterID, pas un npcId.
ns.BossTimerEncounter[3484] = 259907
