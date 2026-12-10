-- Kathris the Haunted — flavor vanilla (npcId 250077)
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

ns.BossTimerData[250077] = {
    name        = "Kathris the Haunted",
    kind        = "raid",
    encounterId = 3346,
    flavors     = { vanilla = true },
    zone        = "Hyjal Summit",
    timers      = {
        -- 40 log(s), sigma pull 0.48s / interval 20.48s
        {
            trigger        = "PULL",
            time           = 6.5,
            spellId        = 1269404,
            castTime       = 1.5,
            repeatInterval = 37.9,
            bar            = true,
            variable       = true,
        },
        -- 40 log(s), sigma pull 0.57s / interval 30.71s
        {
            trigger  = "PULL",
            time     = 9.3,
            spellId  = 1269546,
            castTime = 2,
            announce = "Interrompez Shriek",
            flash    = true,
            bar      = true,
            variable = true,
        },
        -- 40 log(s), sigma pull 10.16s / interval 20.2s
        {
            trigger        = "PULL",
            time           = 15.8,
            spellId        = 1289435,
            repeatInterval = 69.1,
            announce       = "Défensif de raid",
            bar            = true,
            variable       = true,
        },
        -- 40 log(s), sigma pull 2.22s / interval 13.96s
        {
            trigger        = "PULL",
            time           = 25.1,
            spellId        = 1269872,
            castTime       = 1.5,
            repeatInterval = 52.2,
            bar            = true,
            variable       = true,
        },
        -- 40 log(s), sigma pull 3.06s / interval 9.0s
        {
            trigger        = "PULL",
            time           = 45.1,
            spellId        = 1270498,
            castTime       = 3,
            repeatInterval = 64.3,
            bar            = true,
            variable       = true,
        },
        -- 40 log(s), sigma pull 3.23s / interval 14.56s
        {
            trigger        = "PULL",
            time           = 52.3,
            spellId        = 1270187,
            repeatInterval = 62.7,
            bar            = true,
            variable       = true,
        },
        -- 40 log(s), sigma pull 3.06s / interval 24.62s
        {
            trigger  = "PULL",
            time     = 53.2,
            spellId  = 1289433,
            bar      = true,
            variable = true,
        },
    },
}

-- ENCOUNTER_START livre un encounterID, pas un npcId.
ns.BossTimerEncounter[3346] = 250077
