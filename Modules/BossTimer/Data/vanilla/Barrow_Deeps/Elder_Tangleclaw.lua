-- Elder Tangleclaw — flavor vanilla (npcId 259904)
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

ns.BossTimerData[259904] = {
    name        = "Elder Tangleclaw",
    kind        = "raid",
    encounterId = 3486,
    flavors     = { vanilla = true },
    zone        = "Barrow Deeps",
    timers      = {
        -- 40 log(s), sigma pull 0.63s / interval 0.94s
        {
            trigger        = "PULL",
            time           = 8.2,
            spellId        = 1302131,
            castTime       = 3,
            repeatInterval = 14.5,
            warnBefore     = 5,
            announce       = "Écartez-vous de 12 m",
            bar            = true,
        },
        -- 40 log(s), sigma pull 0.63s / interval 21.92s
        {
            trigger        = "PULL",
            time           = 13.6,
            spellId        = 1298801,
            repeatInterval = 46.2,
            bar            = true,
            variable       = true,
        },
        -- 40 log(s), sigma pull 31.31s / interval 0.0s
        {
            trigger  = "PULL",
            time     = 164.3,
            spellId  = 1302496,
            announce = "Défensif de raid",
            bar      = true,
            variable = true,
        },
    },
}

-- ENCOUNTER_START livre un encounterID, pas un npcId.
ns.BossTimerEncounter[3486] = 259904
