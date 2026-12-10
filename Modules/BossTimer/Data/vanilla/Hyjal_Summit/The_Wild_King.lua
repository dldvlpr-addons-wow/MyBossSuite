-- The Wild King — flavor vanilla (npcId 250079)
--
-- GENERE PAR tools/wcl-ingest/wcl_ingest.py — mediane des deltas mesures.
-- Rencontre WCL : ? | logs retenus : 25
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

ns.BossTimerData[250079] = {
    name        = "The Wild King",
    kind        = "raid",
    encounterId = 3349,
    flavors     = { vanilla = true },
    zone        = "Hyjal Summit",
    timers      = {
        -- 25 log(s), sigma pull 10.11s / interval 0.0s
        {
            trigger  = "PULL",
            time     = 57.7,
            spellId  = 1269045,
            castTime = 3,
            announce = "Interrompez Dreamfall",
            bar      = true,
            variable = true,
        },
        -- 18 log(s), sigma pull 11.85s / interval 63.36s
        {
            trigger  = "PULL",
            time     = 57.6,
            spellId  = 1327341,
            bar      = true,
            variable = true,
        },
        -- 25 log(s), sigma pull 48.47s / interval 19.0s
        {
            trigger        = "PULL",
            time           = 60.2,
            spellId        = 1268774,
            castTime       = 3,
            repeatInterval = 84.8,
            bar            = true,
            variable       = true,
        },
        -- 24 log(s), sigma pull 38.03s / interval 18.83s
        {
            trigger        = "PULL",
            time           = 42.2,
            spellId        = 1268815,
            castTime       = 3,
            repeatInterval = 82.7,
            bar            = true,
            variable       = true,
        },
        -- 23 log(s), sigma pull 39.51s / interval 24.87s
        {
            trigger        = "PULL",
            time           = 61.3,
            spellId        = 1268826,
            castTime       = 3,
            repeatInterval = 83.6,
            bar            = true,
            variable       = true,
        },
        -- 25 log(s), sigma pull 51.71s / interval 25.13s
        {
            trigger  = "PULL",
            time     = 70,
            spellId  = 1269624,
            announce = "Dispel poison",
            bar      = true,
            variable = true,
        },
        -- 25 log(s), sigma pull 57.09s / interval 23.93s
        {
            trigger  = "PULL",
            time     = 73.9,
            spellId  = 1269904,
            announce = "Défensif tank",
            bar      = true,
            variable = true,
        },
        -- 25 log(s), sigma pull 49.52s / interval 27.13s
        {
            trigger  = "PULL",
            time     = 72.4,
            spellId  = 1269603,
            bar      = true,
            variable = true,
        },
        -- 25 log(s), sigma pull 48.49s / interval 42.68s
        {
            trigger        = "PULL",
            time           = 76.6,
            spellId        = 1269585,
            repeatInterval = 82.6,
            bar            = true,
            variable       = true,
        },
        -- 23 log(s), sigma pull 39.51s / interval 34.28s
        {
            trigger  = "PULL",
            time     = 77.4,
            spellId  = 1269868,
            castTime = 3,
            bar      = true,
            variable = true,
        },
        -- 25 log(s), sigma pull 16.87s / interval 0.0s
        {
            trigger  = "PULL",
            time     = 140.1,
            spellId  = 1269047,
            castTime = 3,
            bar      = true,
            variable = true,
        },
        -- 25 log(s), sigma pull 25.15s / interval 0.0s
        {
            trigger        = "PULL",
            time           = 234.5,
            spellId        = 1269150,
            castTime       = 15,
            repeatInterval = 15,
            bar            = true,
            variable       = true,
        },
        -- 25 log(s), sigma pull 24.37s / interval 0.0s
        {
            trigger  = "PULL",
            time     = 235.3,
            spellId  = 1269048,
            bar      = true,
            variable = true,
        },
    },
}

-- ENCOUNTER_START livre un encounterID, pas un npcId.
ns.BossTimerEncounter[3349] = 250079
