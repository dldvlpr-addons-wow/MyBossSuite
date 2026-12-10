-- Elder Minderel — flavor vanilla (npcId 253861)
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

ns.BossTimerData[253861] = {
    name        = "Elder Minderel",
    kind        = "raid",
    encounterId = 3342,
    npcIds      = { 254160, 254161 },
    flavors     = { vanilla = true },
    zone        = "Hyjal Summit",
    timers      = {
        -- 40 log(s), sigma pull 0.67s / interval 2.35s
        {
            trigger = "PULL",
            time    = 5.4,
            spellId = 1288471,
            bar     = true,
        },
        -- 37 log(s), sigma pull 17.58s / interval 17.62s
        {
            trigger  = "PULL",
            time     = 11.8,
            spellId  = 1307848,
            bar      = true,
            variable = true,
        },
        -- 40 log(s), sigma pull 0.23s / interval 10.23s
        {
            trigger        = "PULL",
            time           = 17,
            spellId        = 1288490,
            castTime       = 1,
            repeatInterval = 31.5,
            bar            = true,
            variable       = true,
        },
        -- 40 log(s), sigma pull 0.23s / interval 10.28s
        {
            trigger  = "PULL",
            time     = 17,
            spellId  = 1300821,
            bar      = true,
            variable = true,
        },
        -- 40 log(s), sigma pull 4.93s / interval 9.64s
        {
            trigger        = "PULL",
            time           = 31.3,
            spellId        = 1306794,
            castTime       = 5,
            repeatInterval = 27.5,
            bar            = true,
            variable       = true,
        },
        -- 40 log(s), sigma pull 65.51s / interval 7.6s
        {
            trigger        = "PULL",
            time           = 160.2,
            spellId        = 1293889,
            repeatInterval = 45,
            bar            = true,
            variable       = true,
        },
        -- 40 log(s), sigma pull 66.06s / interval 2.86s
        {
            trigger        = "PULL",
            time           = 172.4,
            spellId        = 1331079,
            repeatInterval = 23.1,
            announce       = "Défensif de raid",
            bar            = true,
            variable       = true,
        },
        -- 40 log(s), sigma pull 65.48s / interval 0.85s
        -- TODO phase ? premier cast disperse (sigma 65.48s) mais cadence serree (sigma 0.85s)
        {
            trigger        = "PULL",
            time           = 172.7,
            spellId        = 1289916,
            castTime       = 2,
            repeatInterval = 23.1,
            bar            = true,
            provisional    = true,
        },
        -- 40 log(s), sigma pull 65.45s / interval 2.76s
        {
            trigger        = "PULL",
            time           = 174.6,
            spellId        = 1288561,
            repeatInterval = 31,
            bar            = true,
            variable       = true,
        },
        -- 40 log(s), sigma pull 74.1s / interval 4.5s
        {
            trigger        = "PULL",
            time           = 246.3,
            spellId        = 1286043,
            castTime       = 2,
            repeatInterval = 47.4,
            announce       = "Dispel : Bloom d'abord",
            bar            = true,
            variable       = true,
        },
    },
}

-- ENCOUNTER_START livre un encounterID, pas un npcId.
ns.BossTimerEncounter[3342] = 253861
