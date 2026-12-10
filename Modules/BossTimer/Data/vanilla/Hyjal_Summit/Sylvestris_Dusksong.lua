-- Sylvestris Dusksong — flavor vanilla (npcId 257638)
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

ns.BossTimerData[257638] = {
    name        = "Sylvestris Dusksong",
    kind        = "raid",
    encounterId = 3340,
    npcIds      = { 250071 },
    flavors     = { vanilla = true },
    zone        = "Hyjal Summit",
    timers      = {
        -- 40 log(s), sigma pull 1.83s / interval 15.48s
        {
            trigger  = "PULL",
            time     = 12.8,
            spellId  = 1272758,
            castTime = 2,
            announce = "Restez à 10 m du boss",
            bar      = true,
            variable = true,
        },
        -- 40 log(s), sigma pull 1.48s / interval 19.0s
        {
            trigger  = "PULL",
            time     = 17.6,
            spellId  = 1272771,
            castTime = 4,
            bar      = true,
            variable = true,
        },
        -- 39 log(s), sigma pull 25.04s / interval 28.37s
        {
            trigger  = "PULL",
            time     = 25.4,
            spellId  = 1272606,
            bar      = true,
            variable = true,
        },
        -- 40 log(s), sigma pull 3.75s / interval 0.0s
        {
            trigger  = "PULL",
            time     = 55.1,
            spellId  = 1272794,
            bar      = true,
            variable = true,
        },
        -- 40 log(s), sigma pull 4.11s / interval 1.03s
        -- TODO phase ? premier cast disperse (sigma 4.11s) mais cadence serree (sigma 1.03s)
        {
            trigger        = "PULL",
            time           = 67.3,
            spellId        = 1272982,
            repeatInterval = 10.9,
            bar            = true,
            provisional    = true,
        },
        -- 40 log(s), sigma pull 4.1s / interval 0.97s
        -- TODO phase ? premier cast disperse (sigma 4.1s) mais cadence serree (sigma 0.97s)
        {
            trigger        = "PULL",
            time           = 67.8,
            spellId        = 1272959,
            repeatInterval = 15.8,
            bar            = true,
            provisional    = true,
        },
        -- 40 log(s), sigma pull 4.19s / interval 1.47s
        -- TODO phase ? premier cast disperse (sigma 4.19s) mais cadence serree (sigma 1.47s)
        {
            trigger        = "PULL",
            time           = 68.3,
            spellId        = 1272962,
            repeatInterval = 16.1,
            bar            = true,
            provisional    = true,
        },
        -- 40 log(s), sigma pull 4.23s / interval 1.3s
        -- TODO phase ? premier cast disperse (sigma 4.23s) mais cadence serree (sigma 1.3s)
        {
            trigger        = "PULL",
            time           = 69.8,
            spellId        = 1272973,
            repeatInterval = 24.3,
            warnBefore     = 5,
            announce       = "Dispel malédiction",
            countdown      = 3,
            flash          = true,
            bar            = true,
            provisional    = true,
        },
        -- 40 log(s), sigma pull 6.74s / interval 0.0s
        {
            trigger  = "PULL",
            time     = 111.9,
            spellId  = 1307007,
            bar      = true,
            variable = true,
        },
    },
}

-- ENCOUNTER_START livre un encounterID, pas un npcId.
ns.BossTimerEncounter[3340] = 257638
