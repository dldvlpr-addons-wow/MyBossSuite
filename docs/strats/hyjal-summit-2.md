# Hyjal Summit (Forever) — strats, partie 2

Source = kills WCL Forever (de 18 à 40 combats distincts par boss, doublons retirés : mêmes durée et morts), date 2026-12-10. Les casts et positions des joueurs (placement, dispels, interruptions) ne sont lus que sur le premier lot (10 kills) ; tout le reste est mesuré sur tous les combats. Raid 20 joueurs, contenu propre à Forever. Méthode : `docs/ANALYSE-STRATS.md` (sections 2 et 3). Matière : `reports/forever-hyjal/<encounterID>/`.

Lecture : **0 wipe dans les données classées**. Seuls Council of Thorns, Nythus et The Wild King ont des wipes (lots 3 à 5, tirés des raids déjà connus) : pour eux, « ce qui fait wiper » compare kills et wipes. Pour les autres boss, aucun sort ne peut être déclaré « évitable » par comparaison kill/wipe ; « ce qui fait wiper » est déduit de ce qui tue pendant les kills. Les temps sont des médianes sur les kills, `[a–b]` = min–max. Ce qui est déduit sans chiffre est marqué **hypothèse**. Les logs ne portent pas d'événement d'interruption : « incantation non terminée » = `begincast` sans `cast` qui suit.

---

## Ancient of Decay (encounter 3344)

**PV max** (mesurés sur 20 combats) : Ancient of Decay 1 976 588.

### En bref
- Dispellers (maladie ou magie) : retirez Mycosis dès qu'il est posé, toutes les 12 s environ. C'est ce qui tue le plus, surtout après 2 min quand il reste trop longtemps.
- Tout le raid : à chaque vague de Spore Explosion (vers 30 s, puis toutes les 50 s), restez à plus de 9 m d'un Fungus, sinon l'explosion vous tue.
- Tout le raid sauf tanks et mêlée : à plus de 13 m du boss pour Rotting Breath (toutes les 18 s). Seuls tanks et mêlée restent au contact.
- Tanks : défensif à chaque Rotting Breath si le tank est seul dans le cône (hypothèse). Rotation entre les deux tanks (hypothèse).
- DPS mêlée : derrière le boss, au contact. DPS distance et soigneurs : derrière, à 25-35 m.


40 kills, 0 wipe, 171–338 s (médiane 220 s), 197 morts au total (1 à 15 par kill). Pas de phases (la vie du boss ne change aucun sort). Repère de placement fiable (boss nommé).

**Résumé**
- Ce qui tue : Mycosis (107 morts dans 36 kills), Spore Explosion (39 dans 27), Rotting Breath (16 dans 12), mêlée du boss (14 dans 10), Putrid Strike (13 dans 11). Mycosis est aussi la plus grosse source de dégâts du combat (172 313 par log en médiane, contre 81 731 pour la mêlée du boss).
- Ce qui ferait wiper : rien d'observé (0 wipe). Les morts s'accumulent avec la durée : Mycosis tue surtout après 120 s (90 de ses 107 morts), quand des débuffs restent plus de 10 s (2 à 4 par log).
- Meilleur kill (171 s, 1 mort) : seulement 39 applications de Mycosis (39 à 137 selon les kills, médiane 56,5, en proportion de la durée), 6 dispellers ; le pire kill (15 morts, 272 s) a 10 morts par Mycosis.

**Timeline** (médiane [min–max])

| t (s) | sort | cadence | chiffres |
|---|---|---|---|
| 1,5 | Melee (tank) | ~3,4 s | 1996 par coup, 41 coups/log |
| 8,1 [5,3–11,0] | Putrid Strike (tank) | 13,4 s | 2084 par coup, 97 % sur les tanks (340 coups sur 352), 13 morts dans 11 kills |
| 11,4 [9,7–14,3] | Mycosis (debuff sur ~3 joueurs par cast) | 12,2 s | 517 applications/10 logs, tick ~600 toutes les ~1,5 s, 52 k à 173 k de dégâts par log |
| 15,7 [15,4–16,1] | Rotting Breath | 18,2 s (σ 3,1) | 3032 par coup, 14,5 coups/log, débuff 30 s (médiane), 16 morts dans 12 kills |
| ~27 | apparition de 48 Fungus (begincast) | par vague | ~6 par seconde pendant 7 s |
| 32,5 [30,6–34,2] | Spore Explosion, vague 1 | vagues à 32, 83, 135, 186 s (écart ~51 s) | 48 explosions par vague, 2741 par coup, ~2,5 touchés par vague et par log, 39 morts dans 27 kills |
| 55,8 [27,9–135,3] | Putrefaction | irrégulier | sans dégât, 3,4 joueurs |

Fenêtres dangereuses : chaque vague de Spore Explosion (32, 83, 135, 186 s) coïncide avec un cast de Mycosis (cadence 12 s) ; morts Spore Explosion par tranche de 10 s : 30 s (5), 80 s (9), 130 s (10), 140 s (1), 180 s (9), 190 s (3), 230 s (1), 300 s (1).

**Placement et consignes**
- Tanks devant, 0–8 m (59 % du temps devant, 6,5 m, meilleur kill). Deux tanks, 2084–3521 par Putrid Strike : **hypothèse** de rotation entre eux (non mesurée).
- Mêlée derrière, 0–8 m : 4 dégâts/s mesurés (4671 s-joueur) contre 399/s devant. Mais 44 des 145 coups de Rotting Breath touchent des DPS : **hypothèse**, le souffle déborde de l'axe du boss ou une partie de la mêlée n'est pas derrière.
- Distance derrière, 25–35 m (4/s sur 3697 s-joueur) ; soigneurs 25–35 m à droite (5/s, 2067 s-joueur). Meilleur kill : distance à 32,7 m, soigneurs à 25,6 m.
- Rotting Breath : touchés à 6 m du boss, les autres à 22 m (165 mesures) : tanks et mêlée au contact seulement, le reste à plus de 13 m.
- Spore Explosion : touchés à 4 m du champignon, les autres à 20 m (81 mesures) ; 4,9 s entre l'apparition (27,6 s) et l'explosion (32,5 s) : à chaque vague, ne pas rester à moins de 9 m d'un Fungus (valeur du rapport).
- Putrefaction : sans dégât, mesures 6 casts seulement : **hypothèse**, écart de 13 m.

**Assignations**
- Dispels : Mycosis se retire par Cleanse (90), Cure Disease (88), Dispel Magic (80), Abolish Disease (48) ; durée médiane avec dispel 4–5 s, sans dispel 2,3 s mais 61 retraits sans cast ; 49 à 75 casts de dispel par log, 4 à 9 dispellers. Tout dispeller (maladie ou magie) se consacre à Mycosis dès l'application.
- Défensifs : Rotting Breath (3032, 30 s de débuff) et Putrid Strike (jusqu'à 4236) sur tanks ; 5 morts causées par le souffle : **hypothèse**, défensif tank à chaque Breath si le tank est seul dans le cône.
- Interruptions : aucune mécanique mesurée.

---

## Sylvestris Dusksong (encounter 3340)

**PV max** (mesurés sur 20 combats) : Sylvestris Dusksong 2 829 222 · Stormwraith 2 829 222.

### En bref
- Soigneurs : soignez les cibles de Shoot sans arrêt (un tir par seconde environ). Ça tue le plus, et plus le combat dure, plus il y a de morts : finissez vite.
- Dispellers malédiction : deux assignés dès 68 s sur Ruination (toutes les 24 s). Non retiré, il dure 10 s et tue (nombre de dispellers : hypothèse).
- DPS mêlée : quand Stormwraith arrive (vers 1 min), Storm Leap tape fort ceux qui sont à son contact : soins prêts.
- Tout le raid : à plus de 10 m du boss pour Shoot et Ricochet, qui tombent près du lanceur.
- Tanks : un seul tank sur Stormwraith (Rupture et coups de mêlée). L'autre tank tient Sylvestris devant.


39 kills, 0 wipe, 222–343 s (médiane 275 s), 202 morts (0 à 19 par kill ; 76 morts après 240 s). Deux ennemis : Sylvestris Dusksong et Stormwraith. Repère fiable.

**Résumé**
- Ce qui tue : Shoot (76 morts dans 29 kills, 855 par tir, ~115 tirs/log), Rain of Arrows (27 dans 15), Storm Leap (22 dans 10), Charged Shot (16 dans 12), Ruination (14 dans 8), mêlée (11 dans 7), Ricochet (10 dans 9), Lightning Aura (9 dans 9) et Rupture (5 dans 5). Plus gros dégâts par log (médiane) : Ricochet 122 761, Storm Leap 113 989, mêlée 100 463, Shoot 99 603.
- Ce qui ferait wiper : rien (0 wipe). Les kills les plus morts sont parmi les plus longs (19 morts à 296 s, 18 à 343 s ; corrélation +0,89 entre durée et coups de Shoot) : Shoot ne s'arrête jamais, 82 coups/log dans le kill le plus court, 159 dans le plus long.
- Meilleur kill (222 s, 0 mort) : 0 coup de Ruination (curses toutes dispellées), comme les 4 autres kills sans mort ; sur les 20 kills à 5 morts ou plus, 8 ont de 1 à 5 coups de Ruination et 12 n'en ont aucun : Ruination n'explique pas seul les kills à morts.

**Timeline**

| t (s) | sort | cadence | chiffres |
|---|---|---|---|
| 1,2 | Shoot (Sylvestris) | 1,2 s | 855 par tir, 1 cible, 40 % des coups sur les tanks (461), 59 % sur les DPS |
| 13,0 [10,4–14,2] | Ricochet | 11,3 s | 1319, ~5,5 touchés par cast, 90 % sur DPS (776/967), 10 morts dans 9 kills |
| 18,5 [14,8–19,7] | Charged Shot | 17,8 s | 2777, 1 cible, 53 % tank / 47 % DPS, 16 morts dans 12 kills |
| 25,4 [22,8–135,9] | Rain of Arrows (37 logs sur 39) | ~20 s | 1141, débuff 1,4 s sans dispel, 27 morts dans 15 kills |
| ~55 [52,0–63,1] | Elune's Grace (Sylvestris), vie 77–79,5 % | — | Sylvestris cesse toute action de 52–68 s jusqu'à 103–122 s |
| 58,7 [53,7–64,2] | Melee (Stormwraith) | ~2,5 s | 82 coups/log, 93 % sur le tank |
| 67,3 [63,0–75,3] | Rupture (Stormwraith, tank) | 10,9 s (σ 1,0) | tick 285, débuff 10 s, 1246 des 1625 coups sur le tank |
| 68,1 [64,0–76,5] | Storm Leap (Stormwraith) | 15,8 s (σ 1,0) | 2791 médiane par coup, ~4,6 touchés par cast, débuff 10 s, 22 morts dans 10 kills |
| 68,7 [64,2–78,0] | Ruination (Stormwraith) | 24,3 s (σ 1,3) | ~8 joueurs par cast ; 5368 si non dispel ; 14 morts dans 8 kills |
| 111,9 [95,6–127,7] | Lightning Aura (Stormwraith), vie Sylvestris ~59 % | 2,5 s | ~15 touchés, tick 162, 442 coups/log, 9 morts dans 9 kills |

Phases : P1 Sylvestris seul jusqu'à ~79 % de vie (52–68 s) ; P2 Stormwraith actif, Sylvestris absent (50 à 60 s selon les kills) ; P3 Sylvestris de retour à 96–129 s, Lightning Aura à 112 s. Les deux ennemis finissent ensemble (vie 1,0 % et 0,4 % à 210 s dans le meilleur kill). Lightning Aura marque le retour de Sylvestris : dans 38 combats sur 38, le retour de Sylvestris tombe 0 à 1,2 s après le premier Lightning Aura.

**Placement et consignes**
- Tank de Stormwraith : un seul tank prend Rupture et Melee en P2 (93 %). Tank de Sylvestris devant, 0–8 m (71 % devant, 5,6 m).
- Mêlée derrière, 0–8 m : 181 dégâts/s mesurés (5215 s-joueur), 451/s devant le boss (Shoot). Distance : zone gauche 35 m et plus (18/s sur 603 s-joueur seulement : faible mesure, **hypothèse**) ou derrière 15–25 m (49/s, 3908 s-joueur, place habituelle). Soigneurs gauche 25–35 m (25/s) ou derrière 25–35 m (39/s).
- Shoot, Ricochet : tombent près du lanceur (5 et 6 m contre 20 et 21 m ; 1060 et 1124 mesures) : distance à plus de 10 m du boss.
- Stormwraith : Rupture, Storm Leap, Lightning Aura touchent à 4–6 m du lanceur contre 20–25 m (712 à 3809 mesures) : en P2 et P3 la mêlée au contact de Stormwraith encaisse 2791 par Storm Leap.
- Ruination : touchés dispersés (écart ~20 m, 9 mesures seulement) : **hypothèse**, pas de consigne de placement.

**Assignations**
- Dispels : Ruination (malédiction) : Remove Corruption (334) et Remove Curse (234) retirent 92 % des 686 applications en 3,4–3,7 s ; les 17 non retirées durent 10 s et tuent. Ruination arrive à 68,7 s puis toutes les 24,3 s : **hypothèse**, deux dispellers malédiction assignés à partir de 68 s (le nombre n'est pas mesuré).
- Storm Leap et Rupture : non dispellables (397 retraits sur 453 sans aucun cast) : soins seulement. Rupture : 10 s de tick sur le tank.
- Défensifs : tank Stormwraith sur Rupture + Melee ; Charged Shot 2777 sur tank ou DPS une fois toutes les 17,8 s.
- Interruptions : aucune (Charged Shot 11,8 incantations pour 11,4 casts, Ricochet 17,8 pour 17,5 : rien d'interrompu).

---

## Council of Thorns (encounter 3347)

**PV max** (mesurés sur 17 combats) : Mave Whisperwind 2 500 575 · Lady Starsong 2 500 575 · Elder Sendariel 2 500 575 · Baelin Ashleaf 2 500 575 · Treant 43 650.

### En bref
- Tanks : répartissez-vous sur Baelin Ashleaf, Sendariel et les Treants. La mêlée de Sendariel et des Treants tue le plus (attribution exacte : hypothèse).
- Tout le raid : à plus de 28 m de Sendariel pendant l'incantation de Hurricane (vers 30 s, puis toutes les 34 s), sinon vous mourez.
- Soigneurs : Mass Insect Swarm touche tout le raid vers 47 s, puis toutes les 46 s. Cooldown de raid.
- Dispellers poison : retirez Mass Insect Swarm. Dispellers magie : Moonfire.
- Interrupteurs : coupez Tranquility de Whisperwind, toutes les 20 s (hypothèse).


12 kills (246–323 s, médiane 293 s, 54 morts, 1 à 12 par kill, toutes après 180 s) ; 7 wipes distincts (270–355 s, médiane 299 s, 151 morts, 19 à 27 morts chacun). Rencontre à quatre boss (Lady Starsong, Baelin Ashleaf, Elder Sendariel, Mave Whisperwind) plus des Treants. Le rapport n'a pas de vie de boss fiable : pas de phases. **Le repère de placement est supposé (Lady Starsong), les quatre boss sont à 20–68 m les uns des autres : les distances par rôle (tank 36,7 m, DPS distance 49,6 m) ne servent pas de consigne.**

**Résumé**
- Ce qui tue (kills, 54 morts) : Melee (26 morts dans 10 kills : Treants 12, Sendariel 11, Baelin 3), Hurricane (14 dans 9), Mass Insect Swarm (5 dans 3), Arcane Wrath (3). Dégât principal : Melee (528 414 par log en kill, 584 267 en wipe) ; Treants : 651 coups/log en kill, 831 en wipe.
- Ce qui fait wiper (7 wipes distincts, 151 morts, soit 21,6 par wipe contre 4,5 par kill sur 12 kills) : pas de sort propre aux wipes, tous les sorts tuent plus par combat. Melee reste la 1re cause (74/151, 49 % ; 26/54 en kill, 48 %), puis Mass Insect Swarm 24 (16 % ; 5/54 en kill), Hurricane 18 (12 % ; 14/54 en kill), Maul 13 (9 % ; 1/54 en kill), Starsurge 7, Arcane Wrath 6, Moonfire 4. Par combat : Melee 10,6 morts par wipe contre 2,2 par kill, Mass Insect Swarm 3,4 contre 0,4, Maul 1,9 contre 0,1, Hurricane 2,6 contre 1,2. Les morts sur Baelin Ashleaf (Melee, Maul, Rake) font 34/151 (23 %) contre 5/54 (9 %, Rip compris) en kill ; Mave Whisperwind tue 7 joueurs en mêlée et Lady Starsong 2, 0 en kill.
- Effondrement des wipes : première mort à 143 s (1 wipe, Mass Insect Swarm), 210 à 223 s (3 wipes) puis 277, 286 et 310 s, par Hurricane (3 wipes), Mass Insect Swarm (2), Starsurge ou Melee ; 16 à 27 des 19–27 morts tombent dans les 60 dernières secondes. Aucune mort avant 187 s en kill, avant 143 s en wipe. La mort arrive quand Hurricane et les Treants s'accumulent. Le % de vie du boss au wipe n'est pas mesuré (pas de vie de boss dans le rapport).
- Meilleur kill (246 s) a 8 morts ; le plus propre est le kill à 254 s (1 mort, 12 coups de Hurricane contre 38 à 212 dans les autres). Le kill le plus long (323 s) a 212 coups de Hurricane.

**Timeline** (médianes, boss par boss)

| t (s) | boss | sort | cadence | chiffres |
|---|---|---|---|---|
| 3,9 | Lady Starsong | Arcane Wrath | 2,4 s | 752 par coup, 89 % sur DPS (366/409), 3 morts |
| 5,1 | Mave Whisperwind | Sunfire | 6,9 s | 974, 1 cible DPS par cast (336 coups DPS sur 337) |
| 6,7 | Lady Starsong | Moonfire | 17,0 s | 1721, 14,6 débuffs/log, dispel Cleanse (32 retraits) |
| 9,3 | Lady Starsong | Arcane Weakness | 6,0 s | sans dégât, débuff 0,6 s |
| 5,9–10,9 | Baelin Ashleaf | Dire Cat Form 5,9 ; Rake 10,8 ; Ferocious Bite 12,0 | cycle de 70,4 s | tank, Rake 401 ; Bite 772 |
| 10,9 / 15,8 | Sendariel | Barkskin 20,6 s ; Force of Nature 30,4 s | — | 36 Treants (meilleur kill), mêlée des Treants dès 22,5 s |
| 12,0 / 20,6 | Whisperwind | Rejuvenation 20,6 s ; Tranquility 21,8 s | — | Tranquility : 252 incantations, 17 casts (cf. interruptions) |
| 16,9 | Baelin Ashleaf | Rip | 70,4 s | 630, tank, 21 s, 1 mort |
| 20,9 [18,8–248,9] | Lady Starsong | Starsurge | 6,1 s | 4411 par coup, 245 incantations pour 56 casts, 1 mort |
| 33,3 [33,1–33,6] | Sendariel | Hurricane | 34,0 s | 1493, 71 coups/log, ~9 touchés, débuff 2,1 s sans dispel, 14 morts dans 9 kills, 18 dans 7 wipes |
| 40,2 | Baelin Ashleaf | Maul | 6,1 s | 2532, tank, 1 mort |
| 47,2 [45,8–49,8] | Lady Starsong | Mass Insect Swarm | 46,2 s (σ 1,1) | 1454, ~19 touchés, poison, 5 morts dans 3 kills, 24 dans 6 wipes |
| 61,7–65,9 | Baelin Ashleaf | Empowering Roar, Stun | 70,4 s | sans dégât |

**Placement et consignes**
- Les tanks (2) se répartissent entre quatre boss écartés : tanks = Baelin Ashleaf (Rake, Bite, Rip, Maul : tank 232/74/118/110 coups), Sendariel (Melee 7 morts), et la mêlée des Treants (6 morts). **Hypothèse** : l'attribution tank/boss se lit dans les logs, pas dans le rapport.
- Hurricane : touche à 14 m de Sendariel contre 52 m pour les non touchés (540 mesures, mesure par rapport au lanceur) : toute l'équipe à plus de 28 m de Sendariel pendant le cast (3 s, 30,3 → 33,3 s) et ses 34 s de cadence ; l'écart entre touchés 9,9 m.
- Mass Insect Swarm : raid entier, 30 m d'écart entre touchés ; poison.
- Starsurge : touche de préférence des DPS (44 coups sur 52), 22,5 m du lanceur contre 29,4 m : **hypothèse**, cible aléatoire éloignée.
- Placement conseillé par l'outil (zone derrière 15–25 m, 71 dégâts/s ; devant 163/s) : **hypothèse**, repère supposé.

**Assignations**
- Dispels : Mass Insect Swarm (poison) : Cleanse 71, Abolish Poison 48, Cure Toxins 35 ; 239 retraits sur 377 (63 %), 138 sans dispel (durée 1,3 s). Moonfire : Cleanse 32, Dispel Magic 8. Hurricane : non dispellable.
- Interruptions : Tranquility (Whisperwind) toutes les 20,6 s : 252 incantations pour 17 casts (19 combats), dont 17 sur le premier lot avec un Shield Bash dans la seconde : **hypothèse**, interrompue ou annulée à chaque fois ; Starsurge : 78 % des incantations (466/597) ne finissent pas : **hypothèse**, ce sont des interruptions ; sans événement d'interruption dans le log, impossible de l'établir.
- Défensifs : Maul 2532 et Rip sur tanks ; Mass Insect Swarm à 47 s puis toutes les 46 s (raid).

---

## Nythus the Dreambound (encounter 3348)

**PV max** (mesurés sur 18 combats) : Nythus the Dreambound 3 332 195 · Crushing Bramble 18 333.

### En bref
- Joueurs ciblés par Crushing Brambles (5 par vague, dès 30 s puis toutes les 50 s) : tuez l'add ou faites-vous soigner (hypothèse). Les vagues tardives tuent le plus.
- Soigneurs : soin de raid constant, Rootbound Agony touche tout le monde du pull à la fin.
- DPS distance : pour Emerald Lightning, qui vise les joueurs éloignés, restez en groupe loin du boss en rotation. La cible s'écarte à plus de 15 m du groupe.
- Tanks : alternez à chaque Breath of Decay (hypothèse).
- Tout le raid : Unstable Dream vers 57 s touche tout le monde pendant 30 s. Soins prêts (hypothèse : phase de chute).


9 kills (276–350 s, médiane 310 s, 41 morts, 1 à 8 par kill) ; 11 wipes distincts (236–450 s, médiane 301 s, 237 morts, 19 à 24 par wipe). Repère fiable (boss nommé).

**Résumé**
- Ce qui tue (kills) : Crushing Brambles (22 morts dans 8 kills), Emerald Lightning (9 dans 5), Rootbound Agony (6 dans 4). Rootbound Agony est le plus gros dégât (721 072 par log en kill, 605 333 en wipe) : 236 par tick toutes les 2 s sur 20 joueurs, du pull à la mort du boss.
- Ce qui fait wiper (11 wipes, 237 morts, soit 21,5 par wipe contre 4,6 par kill sur 9 kills) : Crushing Brambles 78 (33 %, dans les 11 wipes), Emerald Lightning 53 (22 %, 11 wipes), Rootbound Agony 36 (15 %, 10 wipes), mêlée du boss 24 (10 %, 7 wipes, 0 en kill), Breath of Decay 23 (10 %, 9 wipes), Anguished Outburst 11 (5 %, 7 wipes). En kill, Brambles (22/41) et Emerald Lightning (9/41) dominent aussi, Rootbound Agony en tue 6 ; Breath of Decay, la mêlée du boss et Anguished Outburst n'y tuent personne. Écart de quantité : 7 des 11 wipes ont une 1re mort avant 45 s (Crushing Brambles 4, Emerald Lightning 2, Rootbound Agony 1), contre 2 kills sur 9 (37 s et 42 s) ; à 240–269 s (vague 5 de Brambles, 234–241 s) : 46 morts en 11 wipes (4,2 par wipe) contre 7 en 9 kills (0,8 par kill).
- Les 22 morts de Brambles en kill se répartissent par vague : 1 à la vague 1, 1 à la 2, 1 à la 3, 4 à la 4, 4 à la 5, 11 à la 6 (286 s et après) ; en wipe (78 morts) : 6, 3, 9, 9, 17 et 34 : plus la vague est tardive, plus elle tue.
- Meilleur kill (276 s, 6 morts) : le plus court, mais pas le plus propre ; le kill de 349 s (1 mort) a le plus de coups de Brambles (346 contre 216 à 270) et d'Emerald Lightning (52 contre 31–47).

**Timeline**

| t (s) | sort | cadence | chiffres |
|---|---|---|---|
| 0 | Rootbound Agony | 2 s, tout le combat | 236 par tick, 20 joueurs, 2951 coups/log |
| 0,8 | Melee (tank) | 3,0 s | 1955 |
| 11,3 [10,3–12,1] | Emerald Lightning | 15,8 s | 2648, cibles éloignées (52 m contre 31 m), 2 touchés par cast (33 coups pour 18 casts), 9 morts dans 5 kills, 53 dans 11 wipes |
| 16,5 [15,5–17,4] | Breath of Decay (tank) | 18,2 s | 3810 (4466 à 5136 en pointe), débuff 30 s, tanks en alternance observée (meilleur kill) |
| 30,7 [30,1–34,4] | Crushing Brambles | 51 s | 5 joueurs par vague, 1237 par tick toutes les 1,5 s, 15 s médiane [4,5–30], 22 morts dans 8 kills, 78 dans 11 wipes |
| 33,3 | Crushing Bramble (5 adds) → Crushing Embrace | 51 s | débuff 3 s, 87 applications/log |
| 57,0 [52,3–58,4] | Unstable Dream (cast 5 s, begincast 52,0) | une fois | tout le raid, jusqu'à 87 s, 16 coups de Falling vers 59 s |
| 87,0 [82,3–88,4] | Dreamless Waking | une fois | fin d'Unstable Dream |
| 292,2 [41–411] (vie du boss 14 à 36 % dans 10 wipes sur 11) | Anguished Outburst | 1,2 s | 1655 par coup, ~2 touchés, 11 morts dans 7 wipes ; coups dans 9 wipes sur 11, 0 coup dans les 9 kills |

Vagues de Brambles : 30–34, 81–88, 132–137, 183–190, 234–241, 286–291 s (pas de vague pendant 56–86 s). Phases : 0–56 s, 56–87 s (Unstable Dream), 87 s jusqu'à la mort.

**Placement et consignes**
- Tank devant, 0–8 m : alternance de deux tanks sur Breath of Decay (3810 à 4466, 30 s de débuff) : **hypothèse** (observé sur un log), swap à chaque Breath.
- Emerald Lightning : vise les joueurs éloignés du boss (touchés à 52 m, les autres à 31 m, 271 mesures) et touche un voisin à 12 m de sa cible : un groupe à 35 m et plus en rotation, cible à plus de 15 m du groupe.
- Crushing Brambles : 5 joueurs ciblés à chaque vague ; les 5 adds apparaissent à 33, 84, 137, 187 s (un par ciblé). Le débuff dure 4,5–30 s (médiane 15 s) ; les vagues tardives tuent davantage : **hypothèse**, l'add doit être tué ou le ciblé soigné ; les logs ne portent pas les dégâts reçus par les adds.
- Unstable Dream : le raid entier est touché à 56 s pendant 30 s ; Falling (352 en médiane) 16 fois autour de 59 s. **Hypothèse** : phase de chute/transport.
- Placement raid : meilleur kill, mêlée non mesurée (rapport) ; DPS distance 35 m et plus à gauche, soigneurs derrière 25–35 m (rapport).

**Assignations**
- Dispels : aucun mesuré (Brambles, Breath et Embrace ne sont jamais retirés par un cast).
- Défensifs : Breath of Decay sur le tank en alternance ; Rootbound Agony : raid heal constant 118 dégâts/s par joueur.
- Interruptions : aucune (Emerald Lightning 18,5 incantations pour 18,3 casts).

---

## Time-Lost Battalion (encounter 3339)

**PV max** (mesurés sur 18 combats) : Basaltus 881 155 · Vaelorian 809 710 · Astraea 714 450 · Druid of the Claw 23 145 · Huntress 18 516 · Dryad 18 516.

### En bref
- Joueurs ciblés par Boulder Toss (3 joueurs, dès 58 s) : écartez-vous du groupe dès le début de l'incantation (hypothèse). Ça tue fort.
- Tout le raid : pour Chaotic Attack (dès 40 s), écartez-vous les uns des autres d'une douzaine de mètres.
- Tanks : défensif sur Chaos Brand, Phasic Rend et Curse of the Mountain.
- Dispellers : Fel Kindling (Dispel Magic) dès 12 s, Curse of the Mountain (malédiction) dès 47 s.
- Soigneurs : cooldown de raid sur Avalanche Wave (vers 70 s et 100 s) et sur Phasic Rend raid dès 2 min. Prismatic Aegis (dès 136 s) vise les joueurs éloignés : rotation.


36 kills, 0 wipe, 246–473 s (médiane 318 s), 159 morts (1 à 18 par kill). Rencontre en vagues : Vaelorian, Huntress et Archers, Basaltus, Druid of the Claw et Treant Sapling, Astraea, Dryad. Le repère est supposé (Vaelorian, seul acteur positionné) : **les distances sont des hypothèses**.

**Résumé**
- Ce qui tue (159 morts sur 36 kills) : Melee (46 morts dans 23 kills : Vaelorian 16, Basaltus 15, Astraea 5, Huntress 3, Treant Sapling 3, Druid of the Claw 2, Dryad 2), Boulder Toss (43 dans 23), Prismatic Aegis (24 dans 10, dont 10 dans un seul kill, la plupart entre 290 et 305 s), Chaotic Attack (14 dans 11), Phasic Rend (8 dans 7), Arcane Bloom (5 dans 4).
- Ce qui ferait wiper : rien (0 wipe) ; les morts sont étalées sur tout le combat (de 1 à 25 par tranche de 30 s) : 32 des 43 morts de Boulder Toss tombent entre 56 et 120 s, le pic est la tranche 210–239 s (25 morts), puis 60–89 s (17), 300–329 s (16) et 30–59 s et 150–179 s (15 chacune).
- Meilleur kill (246 s, 1 mort) : Vaelorian revient à 162 s (de 145 à 231 s sur les 36 kills, 145 s dans le kill de 251 s) ; 3 coups de Boulder Toss (11 dans un kill à 10 morts, 19 dans un kill à 9 morts). Un kill à 268 s n'a aucun coup de Chaotic Attack.

**Timeline**

| t (s) | ennemi | sort | cadence | chiffres |
|---|---|---|---|---|
| 1 | Vaelorian | Melee | 1,7 s | 51 coups/log |
| 8,4 [5,7–19,4] | Vaelorian | Chaos Brand (tank) | 21,8 s | 575, débuff 8 s sans dispel |
| 10,0 | Vaelorian | Fel Fire | 2,8 s | 779, ~7 touchés, 1 mort |
| 12,6 | Vaelorian | Fel Kindling | recast ~175 s | magique, 297, dispel Dispel Magic 62 + Cleanse 19 sur 95 |
| 21,6 | Huntress | Glaive | 8,5 s | 525, ~11 touchés |
| 25,4 | Archers | Time-Lost Arrow | 2,4 s | 290, ~13 touchés, 1 mort |
| 34,6 [33,4–43,1] | Vaelorian | Metamorphosis | ~171 s | puis Chaotic Attack |
| 39,7 [36,7–46,0] | Vaelorian | Chaotic Attack | 1,7 s | 1757, 47 coups/log, ~18 touchés, 14 morts dans 11 kills |
| 43–63 | Vaelorian | s'arrête (vie 29–58 %) | — | revient à 162–188 s, vie 27–39 % |
| 42,0 | Basaltus | Melee | 3,0 s | |
| 47,3 | Basaltus | Curse of the Mountain | 14,6 s | tank, malédiction, dispel 49 sur 116 |
| 58,4 | Basaltus | Boulder Toss | 19,4–21,8 s | 3607, 43 morts dans 23 kills (Boulders) |
| 71,2 / 99,2 | Basaltus | Avalanche Wave | 35 s | raid, 537 puis 828, ~20 touchés |
| 86 | Druid of the Claw, Treant Sapling | Melee, Bear Form 92 | — | 34 et 32 coups/log |
| 110,9 | Astraea | Phasic Rend (tank) | 8,2 s | 747 ; raid variante 1264 (120 s, 18 s), 8 morts dans 7 kills |
| 116,2 | Astraea | Arcane Bloom | 35 s | 534 à 2754, 5 morts dans 4 kills |
| 135,9 | Astraea | Prismatic Aegis | 46,8 s | 2445 sur joueurs éloignés (32 m contre 19 m), 24 morts dans 10 kills |
| 145,8 | Dryad | Poison Spear | 15,0 s | 894, 2,5 touchés |

**Placement et consignes**
- Tanks devant (rapport). Mêlée derrière, 0–8 m : 114 dégâts/s (1124 s-joueur) contre 285/s devant (Fel Fire). Distance et soigneurs derrière 25–35 m (45/s). **Hypothèse** (repère unique Vaelorian, absent de 60 à 170 s).
- Fel Fire : à 5 m du lanceur : plus de 10 m. Glaive : 8 m contre 27 m : mêlée au contact de Huntress seulement.
- Chaotic Attack : les touchés sont à 9 m les uns des autres (93 casts) : s'écarter de 12 m.
- Fel Kindling : vise les éloignés (26 m contre 17 m), recast à ~175 s : rotation, écart de 9 m (77 casts).
- Prismatic Aegis : vise les éloignés : rotation.
- Poison Spear, Arcane Bloom (1291143) : touchés groupés à 9 m : écart de 11 m (8 et 4 casts : **hypothèse**).
- Boulder Toss : 3 joueurs, 3607 par coup ; aucun placement mesuré : **hypothèse**, s'écarter du groupe dès le begincast (58,4 s).

**Assignations**
- Dispels : Fel Kindling (Dispel Magic 62, Cleanse 19) ; Curse of the Mountain (Remove Corruption 38, Remove Curse 11).
- Défensifs : tanks sur Chaos Brand (575), Phasic Rend (747), Curse of the Mountain ; raid sur Avalanche Wave (71 s, 99 s) et Phasic Rend raid (1264, toutes les 18 s dès 120 s).
- Interruptions : aucune mesurée (Time-Lost Arrow 24 incantations pour 20,7 casts : **hypothèse** pour une coupure).

---

## The Wild King (encounter 3349)

**PV max** (mesurés sur 17 combats) : Valdrus Blackthorne 3 981 868 · Wild Spirit 25 317.

### En bref
- Interrupteurs : coupez Dreamfall vers 55 s (deux kills l'ont lancée à 91 s et 94 s : surveillez l'incantation), avant 2,5 s d'incantation (elle dure 3 s). Sinon tout le raid subit des dégâts jusqu'à la fin : c'est la plus grosse source de dégâts.
- Soigneurs : soin de raid continu sur Dreamfall.
- Joueurs fixés par un Wild Spirit (dès 150 s, un toutes les 8 s) : éloignez-vous du raid, le Detonate tue.
- Tanks : défensif sur Cosmic Wrath, Chain Lightning et Dire Laceration. Rotation à deux tanks (hypothèse).
- Dispellers poison : retirez Malignancy (dès 36 s, toutes les 20 s).


**6 kills seulement** (402, 411, 420, 496, 509 et 528 s, 18 morts : 5, 0, 0, 1, 0 et 12) : signaux faibles, pas des médianes. Wipes : 12 combats distincts, 310–702 s (médiane 404 s), 257 morts, 19 à 26 morts chacun. Repère supposé mais correct (Valdrus Blackthorne, le boss).

**Résumé**
- Ce qui tue (kills, 18 morts) : Chain Lightning (4 morts, dans 1 kill), Detonate (3 dans 2), Dire Laceration (3 dans 2), Melee (3 dans 2), Dreamfall (3 dans 1), Malignancy (1). Dreamfall est la plus grosse source de dégâts (1 066 093 par log en médiane dans les 14 combats où elle aboutit, 323 par tick toutes les 2 s sur 20 joueurs, jusqu'à la fin).
- Ce qui fait wiper (12 wipes distincts, 257 morts, soit 21,4 par wipe contre 3,0 par kill sur 6 kills) : Detonate 68 (26 %, 11 wipes), Melee 63 (25 %, 12 wipes, dont 25 par des Wild Spirits et 38 par le boss), Chain Lightning 50 (19 %, 12 wipes), Dreamfall 34 (13 %, 10 wipes), Malignancy 17 (7 %), Dire Laceration 15 (6 %), Assimilation 2, Cosmic Wrath 1. Detonate : 8,6 coups par wipe (0 à 22), 0 coup dans 4 kills sur 6 (411, 420, 496 et 509 s, 1 mort au plus), 1 et 2 coups dans les deux autres (402 s, 5 morts ; 528 s, 12 morts) ; Detonate et Melee des Wild Spirits font 93/257 (36 %) des morts des wipes.
- Effondrement des wipes : 11 wipes sur 12 ont leur 1re mort entre 214 et 534 s (une à 99 s, par Cosmic Wrath) ; 16 à 22 des 19–26 morts tombent dans les 60 dernières secondes. Le % de vie du boss au wipe n'est pas mesuré.
- Kills : toutes les morts tombent après 240 s (1re mort à 243, 320 et 422 s ; 3 kills sans mort).
- Meilleur kill (402 s, 5 morts) : le plus court ; les kills à 411, 420 et 509 s n'ont aucune mort. Les kills de 411 s et 496 s n'ont pas de Dreamfall abouti (0 coup contre 3266 à 4582 dans les 4 autres kills), 1 mort et 684 k de dégâts subis (contre 1,56 M et 2,17 M) : l'incantation de 3,0 s (begincast 56,9 s) a été coupée à +2,5 s (Earth Shock) ; dans le log à 402 s, le même sort lancé à +2,9 s n'a pas suffi. Dreamfall n'aboutit pas (begincast sans cast, 0 dégât) dans 4 combats sur 18 (kills de 411 et 496 s, wipes de 642 et 702 s) : **hypothèse** qu'elle y a été interrompue, les logs ne contiennent pas l'interruption elle-même hors du premier lot.

**Timeline**

| t (s) | sort | cadence | chiffres |
|---|---|---|---|
| 2,0 | Cosmic Wrath (tank) | 2,4 s | 4280, 15 coups/log, 100 % tank |
| 23 | forme : Spider ou Thunder Lizard | change toutes les 35–48 s (76 changements, médiane 38 s) | formes aux logs : 23, 60, 105, 143, 188, 224 s ; l'ordre varie : un kill ouvre en Thunder Lizard (Chain Lightning dès 31 s, Spider à 60 s, Malignancy dès 70 s) |
| 36,2 | Malignancy (forme Spider) | 20,7 s | poison, 1023, ~19 touchés, dispel Cleanse 65, Abolish Poison 44, Cure Toxins 12, 1 mort |
| 54,5 → 57,4 (un kill : begincast 90,6 → cast 93,6) | Dreamfall (begincast 3,0 s) | une fois | débuff sur le raid jusqu'à la fin (médiane 256 s) |
| 68,8 | Chain Lightning (forme Thunder Lizard) | 13,4 s | 2845, tank (57 coups sur 61), ~3 touchés, 4 morts |
| 74,5 | Savage Slam (Thunder Lizard) | 11,0 s | 1855, 3,7 touchés |
| 140,0 [139–175] | Convoke the Spirits (vie ~63 %) | une fois | Wild Spirits dès 150 s, un toutes les ~8 s (32 à 48 par log) |
| 151,1 | Fixate (Wild Spirit) | 7,8 s | 17,9 s médiane, Detonate 4283 : 3 morts (2 logs), 0 dans le kill sans Detonate |
| 143–188 | forme Dread Raven | — | Dire Laceration dès 118–203 s, 647 par tick, tank, débuff 30 s, 3 morts ; Dreadful Screech 44,9 s |
| 235 [195–333] | Wild Form puis Assimilation (vie ~45 %) | une fois | à partir de là, Malignancy, Chain Lightning et Dire Laceration en même temps |

Sur les 18 combats : Dread Raven Form, 1er cast médian 60,1 s [23–188], puis toutes les 85 s ; Dire Laceration, 1er cast médian 71,4 s [34–203] : Dread Raven n'est pas toujours une forme tardive. L'ordre des formes varie (au moins 12 ordres différents sur 18 combats, par exemple Dread Raven, Spider, Thunder Lizard, Dread Raven, Spider ; ou Spider, Thunder Lizard, Spider, Dread Raven) : ce n'est pas une rotation fixe des trois formes.

Phases : P1 formes Spider/Thunder Lizard (0–~140 s) ; Convoke ~140 s (Wild Spirits) ; P3 Dread Raven ; Wild Form ~219 s (vie ~45 %) jusqu'à la mort (toutes les formes ensemble).

**Placement et consignes**
- Tanks devant, 0–8 m (55 % devant, 6 m) ; Dire Laceration : 536 dégâts/s devant (639 coups sur tank) ; Cosmic Wrath 4280 toutes les 2,4 s : 2 tanks en rotation : **hypothèse** (pas de mesure de swap).
- Mêlée derrière, 0–8 m (26/s sur 4346 s-joueur). Distance et soigneurs derrière, 15–25 m (23/s). Meilleur kill : 24 m et 22 m.
- Chain Lightning : touche à 5 m du lanceur contre 14 m, touchés écartés de 1 m : cible = tank ; le reste à plus de 11 m (81 mesures).
- Wild Spirits : un Fixate toutes les ~8 s à partir de 150 s ; Detonate à l'arrivée : chaque ciblé s'éloigne du raid. **Hypothèse** : le kill sans Detonate (496 s) tuait ou kitait les esprits.

**Assignations**
- Interruption : Dreamfall (begincast à 54,2–56,9 s, 3,0 s d'incantation) : un coup d'interruption avant +2,5 s après le début de l'incantation (+2,9 s trop tard dans un log).
- Dispels : Malignancy (poison) ; Dreamfall ne se retire pas par dispel : 25 retraits sur 53 applications, 18 sans cast, durée médiane 256 s.
- Défensifs : tanks sur Cosmic Wrath (4280), Chain Lightning (2845), Dire Laceration ; raid sur Dreamfall en continu (~160 dégâts/s par joueur).
