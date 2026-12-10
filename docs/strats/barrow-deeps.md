# Barrow Deeps (Forever) — strats

Source : de 38 à 40 kills distincts WCL Forever par boss (doublons retirés : mêmes durée et morts), 0 wipe, date 2026-12-10. Casts joueurs, placement, dispels, défensifs et interruptions sont lus sur les 10 premiers kills seulement : les mentions « dans les 10 logs » renvoient à ce premier lot ; durées, morts et timings des PNJ sont mesurés sur tous les kills. Méthode : `docs/ANALYSE-STRATS.md` (sections 2 et 3), `reports/forever-barrow-deeps/<encounterID>/`.

Lecture : chaque consigne porte le chiffre qui la fonde. Ce qui est déduit sans chiffre solide est marqué **hypothèse**. Aucun wipe dans les 190 kills : « ce qui fait wiper » n'est jamais observé, seulement ce qui tue dans un kill. Les logs ne contiennent aucun événement d'interruption ni de dispel : ces deux assignations se déduisent des casts joueurs.

---

## Khalith the Dreadspinner (encounter 3489)

**PV max** (mesurés sur 19 combats) : Broodweaver Arrax 571 560 · Khalith the Dreadspinner 381 040.

### En bref
- Tout le DPS : tuez Arrax d'abord, puis Khalith. Le meilleur kill a fait ça et n'a eu aucun dégât après la mort d'Arrax.
- Soigneurs : Ruinous Blight touche tout le raid toutes les 25 s, dès 20 s, à la seconde près. Cooldown de soin calé dessus (hypothèse).
- Dispellers poison ou maladie : retirez Ruinous Blight sur le raid (utile : hypothèse).
- Joueur fixé par Khalith : kitez environ 20 s, loin du raid et de la mêlée (hypothèse). Coiled Gallows peut tuer.
- Tank : seul devant. DPS distance et soigneurs : derrière à 25-35 m, jamais à 8-15 m devant.


**Deux PNJ, pas un.** Khalith the Dreadspinner (Fixate, Coiled Gallows, Enrage) et Broodweaver Arrax (tous les dégâts) ont chacun une barre de vie dans les 10 logs. Le repère de placement du rapport est Arrax, marqué « supposé ». Khalith ne fait aucun dégât direct : 0 dégât de Khalith dans les 10 logs.

**Résumé**
- Ce qui tue (38 kills de 131 à 288 s, médiane 219 s, 27 morts dans 14 kills, 4 au plus par kill) : Ruinous Blight de Arrax (18 morts dans 11 kills, dont 16 après 150 s et 3 au plus dans un kill ; 194 916 dégâts/combat, 26 055 sur le raid par cast en médiane), mort sans source (4, à 195-270 s), mêlée de Arrax (3 morts : 2 non-tanks à 10 s et 29 s, 1 tank à 211 s qui a reçu les 61 coups du log) et Dreadful Pierce (2 morts, à 182 s et 203 s ; celle de 203 s est sur le tank qui a reçu les 7 coups du log).
- Ce qui fait wiper : non observé (0 wipe). 24 kills sur 38 sans aucune mort.
- Meilleur kill (130,8 s, 0 mort, 130 166 dégâts subis contre 255 k à 395 k ailleurs) : Arrax tombe en premier, à ~85 s (82 % des casts joueurs sur Arrax avant sa mort : 268 contre 57), puis Khalith seul pendant ~45 s sans aucun dégât subi après (0 dégât de sort non-joueur après la mort d'Arrax). Dans 32 kills sur 37 Arrax agit encore à moins de 8 s de la fin : le raid a brûlé les deux ensemble et subi les dégâts d'Arrax jusqu'au bout (un log n'a aucun événement d'Arrax). Même schéma dans 2 autres kills (Arrax cesse d'agir à 164 s pour un kill à 225,6 s ; à 169 s pour un kill à 203,7 s).

**Timeline** (secondes depuis le pull ; dispersion = min-max des premiers casts)

| Sort | Premier cast | Cadence | Impact mesuré |
|---|---|---|---|
| Fixate (Khalith) | 1,0 s (1,0-1,5) | 21 s (σ 4,7) | débuff ~20 s sur un joueur, 102 cibles non-tank sur 108 |
| Dreadful Pierce (Arrax) | 12,7 s (12,6-13,0) | 15,4 s (σ 1,4) | 2 249/coup, 121 touches sur 123 sur le tank |
| Ruinous Blight (Arrax) | 20,4 s (20,3-20,7) | 25,5 s (σ 0,6) | raid entier (10 touchés sur 57 casts sur 73, 9 sur 15), 1 740/coup, ticks de 3 s |
| Coiled Gallows (Khalith) | 79 s en médiane (14,5 à 199 s ; 20 logs sur 38, 44 casts) | 21,2 s quand il y en a plusieurs | 0 dégât, tombe sur le joueur fixé |
| Enrage (Khalith) | 96 à 225 s (5 logs sur 38, médiane 180 s) | une fois | 4 à 12 s après que Arrax cesse d'agir ; dans les 5 logs où Arrax cesse d'agir plus de 8 s avant la fin (hors le log sans événement d'Arrax) |

Fenêtre dangereuse : Ruinous Blight (26 k raid sur 25 s) tombe toutes les 25,5 s avec une précision de 0,6 s (σ), donc prévisible à la seconde ; le Dreadful Pierce du tank (15,4 s) s'y superpose par intermittence. **Hypothèse** : cooldown de soin calé sur Ruinous Blight, non mesuré.

**Placement et consignes**
- Tank : devant, 0-8 m ; 4,8 m médian, 100 % devant sur le meilleur kill (33 mesures). Un seul tank suffit dans les 10 logs (121 Pierce sur lui).
- Soigneurs et DPS distance : derrière, 25-35 m ; 219 dégâts/s mesurés (646 s-joueur), 26 m médian sur le meilleur kill, 77-78 % derrière. Zone devant 8-15 m : 494 dégâts/s (730 s-joueur), la pire : ne pas s'y tenir.
- Mêlée : droite, 0-8 m, 191 dégâts/s mais 76 s-joueur seulement : **hypothèse**. Le meilleur kill n'avait aucun DPS mêlée (7 distance, 2 soigneurs, 1 tank).
- Ruinous Blight : ne se fuit pas (touchés à 18,4 m, non touchés à 16,5 m, 1 163 mesures). Se gère au soin.
- Fixate : le joueur fixé est suivi par Khalith ; Gallows tombe sur lui 1 à 21 s après (12 casts : 12 fois sur le joueur fixé) et lève le Fixate dans la seconde. Sur les 2 mesures de distance, Khalith est à 6-7 m du joueur au Gallows. 18 des 38 logs n'ont aucun Gallows : kiter 20 s suffit. **Hypothèse** : le joueur fixé kite loin du raid et de la mêlée ; sur les 27 morts des 38 kills, aucune n'est attribuée au Gallows, et aucune des 4 morts sans source n'a de Fixate actif au moment de la mort : le Gallows tue n'est pas démontré.
- Mêlée d'Arrax : 2 morts de non-tanks (à 10 s et 29 s, 7 et 2 coups de mêlée reçus) ; seul le tank se tient devant.

**Assignations**
- Interruptions : aucune (aucun cast de boss interrompu dans les 10 logs, aucune consigne à fonder).
- Dispels : Ruinous Blight se retire (714 retraits de débuff, durée médiane 2,0 s). 292 dispels joueurs (Cleanse 145, Cure Toxins 82, Abolish Poison 57, Cure Poison 10 en 10 logs), dont 239 suivis d'un retrait de Ruinous Blight sur la même cible dans les 0,4 s. À assigner : soigneurs avec dispel poison/maladie sur le raid. Effet sur les dégâts non mesuré : **hypothèse** que c'est utile.
- Défensifs : Last Stand 4, Barkskin 10, Taunt 6 en 10 logs. Cooldown tank : 1 coup de Pierce toutes les 15,4 s, 2 249 par coup, 1 mort de tank sur 38 kills (203 s) ; pas de consigne chiffrée. Priorité cible : tuer Arrax d'abord, puis Khalith.

---

## Elder Tangleclaw (encounter 3486)

**PV max** (mesurés sur 19 combats) : Elder Tangleclaw 714 450 · Wind Totem 30 555 · Earth Totem 30 555.

### En bref
- Tout le DPS : tuez le Fire Totem en priorité. Son Flame Nova touche tout le raid toutes les 3 s tant qu'il vit.
- Soigneurs : cooldown de raid au Totemic Resurgence, quand le boss est vers 30 % de vie : 4 totems d'un coup, dont un Fire Totem.
- DPS distance : Chain Lightning vise les joueurs éloignés. Restez à plus de 12 m les uns des autres, pour qu'il ne rebondisse pas.
- Tanks : deux tanks devant. Un tank dédié aux Rumblers du Earth Totem (hypothèse).
- Soigneurs : Crushing Waters frappe un seul joueur à la fois, soin ciblé.


**Résumé**
- Ce qui tue (38 kills de 147 à 403 s, médiane 257 s, 22 morts dans 13 kills, 5 au plus par kill) : mêlée (11 morts dans 8 kills : 8 du boss, dont 4 à 187-188 s, et 3 de Raging Rumbler), Chain Lightning du boss (6 morts dans 5 kills, dont 2 dans la même seconde à 146 s dans le kill de 153 s, et 3 à partir de 213 s), Crushing Waters du Water Totem (2, à 141 s et 176 s), Flame Nova du Fire Totem (2, à 143 s et 144 s) et Shadow Bolt (1). Dégâts subis surtout : Melee (175 409/combat, dont 90 % sur les tanks en médiane).
- Ce qui fait wiper : non observé (0 wipe). Plus le combat dure, plus il y a de totems : 2 Summon Totem au meilleur kill (147 s) contre 5-6 sur les combats de 255-306 s.
- Meilleur kill (147,3 s, 2 morts en fin de combat) : le plus court, donc le moins de cycles de totems. Les 2 morts tombent à 141 s et 144 s, 30 s après le Resurgence de 110 s (4 totems d'un coup). Les 37 autres kills durent 153-403 s (médiane 258 s).

**Timeline**

| Sort | Premier cast | Cadence | Impact mesuré |
|---|---|---|---|
| Chain Lightning (boss) | 8,3 s (7,7-9,4) | 14,5 s (σ 1,0) | 2 170/coup, cast de 3,0 s, 1 touché dans 139 casts sur 176 |
| Summon Totem (boss) | 13,9 s (13,3-14,9) | ~44 s (médiane 46,1, σ 22,2) | 2 totems par cast (Water, Wind, Fire ou Earth) |
| Furious Assault (Wind Totem) | 15,9 s (14,5-149,9) | 56,6 s | 0 dégât, 0 débuff dans le log |
| Crushing Waters (Water Totem) | 63,5 s (15,5-153,0) | ticks de 3 s | 650-687/tick sur 1 joueur (147 ticks sur 152) ; cesse vers 24 % de vie du boss |
| Call of the Earth (Earth Totem) | 16,9 à 118,7 s (62,0 médiane) | 60,7 s | Raging Rumbler 3,0 s plus tard (médiane, 52 vagues), 2 à 5 par vague |
| Flame Nova (Fire Totem) | 63,9 s (15 à 117) | pulses de 3 s | raid entier (9-10 touchés), 549/coup, ~5 100 par pulse sur le raid, totem tué en 11 s médiane |
| Totemic Resurgence | 164 s (103-294) | une fois | 37 logs sur 38, et dans les 19 logs où la vie du boss est mesurée, toujours entre 28,6 et 30,0 % : les 4 totems en ~3 s |

Fenêtre dangereuse : le Resurgence à 30 % de vie (103 s au plus tôt, 294 s au plus tard) : 4 totems en ~3 s, donc un Fire Totem (raid) et un Earth Totem (Rumblers) en même temps que Water et Wind.

**Placement et consignes**
- Tanks (2) : devant, 0-8 m ; 4,5 m médian (128 mesures). 88 % de la mêlée ennemie (Elder et Rumblers) tombe sur les tanks (3 904 coups sur 4 436).
- Mêlée : derrière, 0-8 m ; 15 dégâts/s mesurés (1 570 s-joueur), contre 52/s devant. Place la plus sûre de la salle.
- DPS distance et soigneurs : derrière, 15-25 m, 32 dégâts/s (861 s-joueur).
- Chain Lightning : vise des joueurs loin du boss (touchés à 20,9 m médiane, non touchés à 10,6 m, 316 mesures). 12 % des casts (21 sur 176) rebondissent sur 5 joueurs, avec 10,2 m entre touchés. Consigne : garder les distance à plus de 12 m les uns des autres (10,2 + 2) ; les soigneurs sont touchés 68 fois, les DPS 186 fois.
- Flame Nova : raid, ne se fuit pas. Tuer le Fire Totem en priorité : il fait ~5 100 par pulse sur le raid toutes les 3 s tant qu'il vit.
- Crushing Waters : sur un seul joueur à la fois, tick de 3 s, 650-687/tick, 2 morts en 38 kills (141 s et 176 s). Soin ciblé.
- Earth Totem : vit 24 s en médiane et lance Call of the Earth ; les Rumblers arrivent 3 s après (médiane, 52 vagues). **Hypothèse** : un tank dédié aux Rumblers dès la vague, à confirmer (la part de mêlée sur les tanks est mesurée, pas leur répartition).

**Assignations**
- Interruptions : ne pas assigner. Chain Lightning, cast de 3,0 s : 21 casts avec un Earth Shock ou un Kick du boss dans la fenêtre, 0 interrompu (3 incantations s'arrêtent, toutes à la mort du boss).
- Dispels : aucun dispel joueur dans le top des sorts.
- Défensifs : Shield Wall 7, Last Stand 6, Divine Shield 7, Lay on Hands 4 en 10 logs. 4 morts de mêlée à 187-188 s (4 kills différents) dont la cause n'est pas établie. Cooldown de soin : le Resurgence à 30 % de vie, et chaque Fire Totem (3 s, ~5 100 raid).

---

## Chillhowl (encounter 3491)

**PV max** (mesurés sur 20 combats) : Chillhowl 781 132.

### En bref
- Joueurs ciblés par Stalagmite Upheaval : bougez dès l'incantation et restez à plus de 25 m des autres ciblés. C'est ce qui tue le plus.
- Tout le raid hors tanks : après chaque Frigid Squall (vers 39 s, de 31 à 46 s selon le combat, puis toutes les 51 s), sortez à plus de 20 m du boss avant 11 s, sinon Furious Smash peut tuer trois joueurs d'un coup (hypothèse sur le timing).
- Soigneurs : cooldown de raid à chaque Frigid Squall. Soignez vite le joueur visé par Snowlder Toss, il ne se fuit pas.
- Tanks : alternez avant 20 stacks de Bitter Cold, car Rime Slam frappe plus fort à chaque stack (hypothèse sur la cause). Taunt à chaque échange.


**Résumé**
- Ce qui tue (40 kills de 129 à 336 s, médiane 184 s, 86 morts dans 30 kills, 8 au plus par kill) : Stalagmite Upheaval (49 morts dans 25 kills, 5 au plus dans un kill ; 1 471 + 1 695 par joueur), Snowlder Toss (10 morts dans 9 kills ; 3 535 sur un seul joueur), Melee (9 dans 7), Blizzard (5 dans 4), Furious Smash (4 dans 2 kills sur 127 casts : 3 morts dans un seul cast à 146 s, 1 à 208 s), Rime Slam (4 dans 4 kills, toutes sur un tank), 4 morts sans source. Dégâts subis surtout : Blizzard (83 k/combat en médiane, de 51 k à 142 k).
- Ce qui fait wiper : non observé (0 wipe). 76 morts sur 86 sont des non-tanks (les 10 morts de tank : Melee 5, Rime Slam 4, Stalagmite Upheaval 1) ; première mort à 125 s en médiane (de 15 s à 210 s), 75 morts sur 86 après 100 s.
- Meilleur kill (129,1 s, 3 morts) : 75 % de vie à 29 s (44-57 s ailleurs), 50 % à 66 s (76-111 s ailleurs). Il passe par 2 cycles Squall/Smash, les autres par 3 et plus. 8 changements de cible de Rime Slam, contre 0 à 4 ailleurs : le meilleur kill est celui qui a le plus alterné les tanks. **Hypothèse** : l'alternance est liée à la vitesse.

**Timeline**

| Sort | Premier cast | Cadence | Impact mesuré |
|---|---|---|---|
| Rime Slam | 9,3 s (9,1-9,7) | 9,7 s (σ 4,4) | 2 215/coup sur le tank, 139 touches sur 139 sur un seul joueur |
| Stalagmite Upheaval | 11,9 s (10,7-13,4) | 9,8 s (σ 4,3) | 2-3 joueurs par cast, dégâts 2,2 s plus tard (0,9-5,3 s) |
| Snowlder Toss | 15,6 s puis 17,1 s (15,4-17,5) | 24,3 s (σ 5,0) | dégâts 1,9 s après le 2e cast, 3 535 sur 1 joueur, 56 % des tosses touchent |
| Frigid Squall | 39,2 s (31,3-46,0) | 51,0 s (σ 0,3) | Blizzard sur tout le raid au cast (0,0 s), 10 s de DoT, 26 k raid par cast |
| Furious Smash | 50,2 s (42,3-57,0) | 51,0 s (σ 0,3) | 11,0 s après chaque Squall (127 casts : de 10,9 à 11,1 s), cast de 1,0 s, 2 336/coup |
| Snowdrift | 74,6 s (42,3-205,5 ; 28 logs sur 40) | 8,8 s | 2 085 par log, 2,3 joueurs touchés par combat : mineur |

Cycle de 51 s à ~39, 90, 141 s : Squall, puis Smash 11 s plus tard, tout le raid en DoT de 10 s pendant le Smash. C'est la fenêtre où 3 joueurs sont morts d'un coup (3 morts à 146 s, dans le même kill ; la seule autre mort de Smash est à 208 s). **Hypothèse** : sortir de la zone du Smash avant 11 s.

**Placement et consignes**
- Tanks : devant, 0-8 m ; Rime Slam est le sort le plus coûteux devant (328/s en 0-8 m, 337/s en 8-15 m, 976 s-joueur). 10,1 m médian sur le meilleur kill.
- Bitter Cold : débuff d'empilement sur le tank (15 tanks sur 16 applications, jusqu'à 42 stacks, médiane de pic 17). Rime Slam monte avec les stacks : 2 128 (0-9 stacks) → 2 244 (10-19) → 2 701 (20-29) → ~2 716 (30+), soit +27 % (échantillons de 59, 50, 19, 8). Consigne : alterner les tanks avant 20 stacks. **Hypothèse** sur la causalité, les chiffres sont mesurés.
- Furious Smash : touche à moins de 20 m du boss (touchés de 10,4 à 19,8 m, n = 23 ; non touchés à 13,6 m au plus près, médiane 34,7 m). Au Squall + 10 s : tous les non-tanks à plus de 20 m. Le tank est touché 7 fois sur 23.
- Stalagmite Upheaval : 2 composantes sur chaque touché, ~3,3 k par joueur ; touchés à 13,1 m médian, non touchés à 24,8 m ; écart entre touchés 9,0 m (15,4 m pour la 2e composante). Bouger dès le cast (2,2 s de délai en médiane) et rester à plus de 25 m des autres joueurs ciblés.
- Snowlder Toss : vise des joueurs lointains (touchés à 28,1 m, non touchés à 17,4 m ; rang de distance 1 à 6 sur 10, 28 des 37 dans les 4 plus éloignés). Dégâts 3 535, 10 morts dans 9 kills sur les 40 kills. Ne se fuit pas en restant loin ; soigneurs touchés 19 fois, DPS 18 fois, tank jamais.
- Mêlée : derrière, 8-15 m ; 106 dégâts/s (1 725 s-joueur).
- Distance et soigneurs : derrière, 25-35 m, 69 dégâts/s (1 259 s-joueur), et non 35 m et plus (60/s, 829 s-joueur) qui coïncide avec les cibles de Toss. **Hypothèse** : 25-35 m derrière en réserve des Toss, à confirmer.

**Assignations**
- Interruptions : aucune (toutes les incantations non terminées tombent à la mort du boss).
- Dispels : aucun dispel joueur dans le top des sorts.
- Défensifs : Shield Wall 10, Last Stand 9, Taunt 16, Evasion 3 en 10 logs. Cooldown de raid à chaque Squall (26 k raid sur 10 s). Cooldown tank aux Rime Slam à 20+ stacks. Alternance de tank : Taunt 16 casts dans les 10 logs.

---

## Well of Sorrow (encounter 3483)

**PV max** (mesurés sur 17 combats) : Well of Sorrow 1 052 623 · Corrupted Tear 13 887.

### En bref
- Les 3 joueurs porteurs de Power Overwhelming (nouveaux porteurs toutes les 30 s dès 14 s) : écartez-vous à plus de 10 m du raid. Les stacks s'accumulent et tuent après environ une minute. Soigneurs : gardez les porteurs en vie.
- Second tank : tenez les Corrupted Tears de chaque vague (dès 30 s, toutes les 40 s). La 5e vague (vers 190 s) tue le plus : défensif à chaque vague. Finir avant elle est le mieux.
- Soigneurs : cooldown de raid sur Merciless Flood (toutes les 28 s), surtout après 160 s. Il ne se fuit pas.
- Tank principal : seul sur Hydraulic Press, sans échange.


**Un PNJ unique dans les données.** « Well of Sorrow » est un acteur propre (994 événements médians/log) : il lance Power Overwhelming, Hydraulic Press, Merciless Flood, Summon Tears, et a une barre de vie. Le repère de placement n'est donc pas « supposé » (le rapport l'indique ainsi). Le tank se tient à 12,1 m médian (contre 4,5-5 m ailleurs) : l'ennemi est probablement de grande taille. **Hypothèse** : devant/derrière peu fiable.

**Résumé**
- Ce qui tue (38 kills de 187 à 246 s, médiane 224 s, 67 morts dans 26 kills, 7 au plus par kill) : Power Overwhelming (30 morts dans 22 kills, de 80 à 240 s ; sur les 10 premières, 14 à 28 stacks sauf un à 56, 39 à 81 s après la pose), Melee (17 morts dans 9 kills : 13 par les Corrupted Tear, 4 par le boss à 176 s et 242-245 s), Merciless Flood (16 morts dans 10 kills), Hydraulic Press (3 morts dans 3 kills, à 186, 239 et 244 s), 1 mort sans source.
- Ce qui fait wiper : non observé (0 wipe). Morts de Tear : 11 sur 13 à 192-234 s, c'est-à-dire la 5e vague (spawn ~192 s) ; les 2 autres à 44 s (1re vague, spawn ~31 s) et 74 s. Morts de Flood : 14 sur 16 après 168 s (les 2 autres à 137 s et 158 s).
- Meilleur kill (187,4 s, 1 mort) : le seul des 38 à finir avant 192 s, donc avant la 5e vague de Tears (25 kills voient 5 vagues, 10 en voient 6, 2 n'en voient que 4). 50 % de vie à 105 s (105 à 135 s ailleurs), 25 % à 153 s (158 à 192 s).

**Timeline**

| Sort | Premier cast | Cadence | Impact mesuré |
|---|---|---|---|
| Power Overwhelming | 13,9 s (13,6-14,2) | 30,4 s (σ 0,3) | 3 joueurs au hasard (72 casts sur 74), tick de 3 s, escalade ~+60 par stack |
| Hydraulic Press | 17,2 s (15,7-20,6) | 19,2 s (σ 1,7) | 2 470/coup sur le tank principal, 113 touches sur 114 |
| Merciless Flood | 25,1 s (23,6-27,5) | 27,8 s (σ 3,2) | raid entier (70 casts sur 77), 1 486/coup médian, 10 touchés à 10-46 m |
| Summon Tears | 30,2 s (30,1-30,6) | 40,2 s (σ 0,9) | 3 Corrupted Tear par vague : 31, 72, 112, 152, 192 s |
| Fel Drenched (Tear) | 45,6 s (38,4-51,8) | 15 à 20 s après chaque vague | 0 dégât, 0 débuff dans le log |
| Curative Spores | 0,2 à 141,6 s (30 logs sur 38) | — | PNJ d'ambiance, aucun lien trouvé avec Power Overwhelming |

Fenêtre dangereuse : toutes les 30 s un Power Overwhelming ajoute 3 stacks sur 3 joueurs, qui s'ajoutent aux précédents. Tick maximal mesuré : 3 380 (le porteur à 56 stacks). Sur les 16 morts de Flood, 14 tombent après 168 s (137 s et 158 s pour les 2 autres).

**Placement et consignes**
- Power Overwhelming : tick du porteur + dégâts de 468 médians sur les voisins (779 coups) à 6,9 m médian du porteur (p90 9,6 m, 779 mesures, positions parfois décalées de 4 s). Consigne : les 3 porteurs s'écartent à plus de 10 m du reste du raid. 150 débuffs sur 219 sont retirés avant la fin du combat (durée médiane 53 s, 18 stacks au retrait) ; aucune cause visible (0 dispel, aucun lien avec les soins du log) : **hypothèse** qu'un soin ou un effet de la salle les retire.
- Porteurs : tanks 44, soigneurs 45, DPS 130 des 219 cibles : choix aléatoire. Un tank porteur est le pire cas (le Press s'ajoute).
- Hydraulic Press : tank principal seul, jamais échangé (0 à 5 changements de cible sur 9-13 coups). 3 morts dans 3 kills sur 38 (186, 239 et 244 s).
- Corrupted Tear : un second tank les tient (115 mêlées sur 131 sur 1 joueur dans un log). 13 morts de Tear dans 8 kills : 11 à 192-234 s, les 2 autres à 44 s (1re vague) et 74 s. Dans le seul log où l'on voit la suite, la mort de ce tank précède 3 morts de Tear (le tank meurt à 175 s, les morts à 192, 197, 206 s) : **hypothèse** que les Tears courent sur le raid sans leur tank. Chaque Tear vit 7 à 41 s.
- Merciless Flood : raid, ne se fuit pas (touchés de 10,1 à 35,3 m, 754 mesures). Aucun non-touché.
- Placement : tanks devant 0-8 m (devant 328-342 dégâts/s en 0-15 m, Hydraulic Press) ; mêlée derrière 8-15 m, 115/s (1 451 s-joueur) ; distance et soigneurs à droite, 25-35 m et 35 m et plus, ~104/s (1 710 et 762 s-joueur). 15-25 m : 160-214/s (Melee) sur toutes les faces.

**Assignations**
- Interruptions : aucune (le seul cast non terminé tombe 2 s avant la mort du boss).
- Dispels : aucun lien mesuré (aucun cast de dispel dans les 10 logs). Power Overwhelming : **hypothèse** qu'un dispel ou un soin de décharge ferait chuter les 10 morts, non démontré.
- Défensifs : Shield Wall 7, Last Stand 6, Divine Shield 4, Lay on Hands 4, Rebirth 4 en 10 logs. Cooldown de raid sur Merciless Flood (14,5 k raid par cast : 111 362 / 7,7 casts), surtout après 160 s ; défensif du second tank à chaque vague de Tears, surtout la 5e (192 s).

---

## Amethrax (encounter 3484)

**PV max** (mesurés sur 20 combats) : Amethrax 857 340.

### En bref
- Tanks : alternez sur les 3 Crystal Breaker de chaque cycle (tank A, B, A, dès 41 s). Posez la menace du tank suivant avant que le sortant lâche, sinon le boss tue un non-tank (hypothèse). Cooldown tank dessus.
- DPS et soigneurs : pendant Crystal Breaker, personne d'autre que les tanks à moins de 10 m du boss.
- Tout le raid : sortez de la zone d'Unstable Amethyst 4 s après Amethyst Attunement (vers 33 s) et après Amethyst Expulsion (vers 64 s). Expulsion touche plus de monde.
- Soigneurs : cooldown de raid sur les paires de Geode Pulse (72 s et 84 s, puis 133 s et 145 s). Il ne se fuit pas.
- DPS mêlée : derrière le boss, à 8-15 m.


**Résumé**
- Ce qui tue (38 kills de 151 à 283 s, médiane 200 s, 59 morts dans 22 kills, 8 au plus par kill) : la mêlée du boss (20 morts dans 14 kills, dont 19 sur un non-tank ; 1 180/coup sur les 10 premiers kills), Crystal Breaker (26 morts dans 16 kills : 14 sur un non-tank, 12 sur un tank, un tank étant un joueur qui reçoit au moins 15 % des coups de mêlée du boss ; 4 118/coup sur les 10 premiers kills), Geode Pulse (6 dans 4 kills, à 132-267 s), Unstable Amethyst (6 dans 5 kills, à 194-268 s), 1 mort sans source. 52 des 59 morts tombent dans les fenêtres de Crystal Breaker (41-81 s, puis +60,7 s par cycle), qui couvrent 57 % du temps de combat des 38 kills ; 19 des 20 morts de mêlée y tombent.
- Ce qui fait wiper : non observé (0 wipe). Première mort à 10,7 s (mêlée, non-tank), la suivante à 40,7 s. Dégâts subis surtout : Geode Pulse (140 391/combat en médiane, raid).
- Meilleur kill (150,9 s, 0 mort, 222 536 dégâts subis) : le plus court, donc 2 fenêtres de Crystal Breaker (41-81 s et 101-141 s) au lieu de 3 (la 3e commence à ~161 s).

**Timeline** (cycle de 60,7 s, σ 0,0-0,2)

| Sort | Premier cast | Cadence | Impact mesuré |
|---|---|---|---|
| Geode Pulse | 7,7 s (7,4-8,0) puis 19,9 s | paires à 12 s, une paire par cycle (72, 84 ; 133, 145 ; 193 s) | raid entier, DoT de 5 s, ~19,6 k par cast sur le raid, 351/coup moyen |
| Amethyst Attunement | 33,2 s (33,0-35,4) | 60,7 s (σ 0,2) | cast de 3 s, ouvre les Crystal Breaker ; Unstable Amethyst 4,1 s plus tard sur 3 joueurs |
| Crystal Breaker | 41,2 s (40,0-43,2) | 9,7 s, 3 par cycle (41, 51, 61 puis 101, 111, 121 s) | 4 118/coup, 2,2 joueurs par combat, 77 touches sur 79 sur un tank |
| Amethyst Expulsion | 63,6 s (63,2-64,0) | 60,7 s (σ 0,0) | cast de 3 s ; Unstable Amethyst 4,1 s plus tard sur 5 joueurs, 5 910 par fenêtre de 20 s |

Crystal Breaker est cadencé (premier à 40,0-43,5 s dans les 38 kills), pas déclenché par la vie : le « ~82 % de vie » du rapport est un artefact. Enchaînement du cycle : Attunement, 3 Crystal Breaker, Expulsion, 2 Geode Pulse, Attunement.

**Placement et consignes**
- Tanks (2, alternance) : devant, 0-8 m. Crystal Breaker alterne : 49 changements de cible pour 69 coups sur 10 logs. Il pose Jagged Wounds sur la cible (20 s médiane, 51 poses). Les 3 coups d'un cycle : tank A, tank B, tank A. Zone devant : 385-431 dégâts/s (252 et 777 s-joueur), la pire, sinon 127-189/s ailleurs.
- Crystal Breaker : touche 2,2 joueurs par combat ; non-tank touché 2 fois sur 79, 14 morts de non-tank sur 26 morts de Crystal Breaker (38 kills). Touchés à 9,5 m, non touchés à 22,8 m : rien de non-tank dans les 10 m du boss au Crystal Breaker.
- Mêlée : derrière, 8-15 m ; 189 dégâts/s (692 s-joueur). 19 des 20 morts de mêlée sont des non-tanks touchés par la mêlée du boss (1 à 6 coups avant la mort, 1 180 par coup sur les 10 premiers kills ; le 20e mort est un tank, à 201 s après 38 coups) pendant les fenêtres de swap : à chaque Crystal Breaker, la menace du tank suivant doit être posée avant que le tank sortant ne lâche. **Hypothèse** : cause de la mort = perte de menace au swap, non mesurée.
- Geode Pulse : raid, DoT de 5 s (3,1-5,0 s, 659 débuffs), ne se fuit pas (touchés à 23,4 m, non touchés à 28,8 m, 2 804 mesures).
- Unstable Amethyst : zone au sol, 575/coup, 6,5 joueurs touchés par combat, écart entre touchés 12,7 m. Sortir de la zone 4 s après Attunement et Expulsion (premier dégât 4,1 s médiane). Expulsion en touche 5 (5 910 par 20 s) contre 3 pour Attunement (1 887).
- Distance : droite, 35 m et plus, 98/s (295 s-joueur, faible : **hypothèse**) ; place habituelle derrière 35 m et plus, 267/s. Soigneurs : droite, 25-35 m, 161/s (548 s-joueur).

**Assignations**
- Interruptions : aucune (casts non terminés = mort du boss).
- Dispels : aucun dispel joueur dans le top des sorts.
- Défensifs : Taunt 38 et Growl 33 en 10 logs (le plus de tous les boss : le swap tank est la mécanique). Shield Wall 5, Last Stand 6, Evasion 5 en 10 logs. Cooldown tank sur les 3 Crystal Breaker (4 118/coup, 3 par cycle). Cooldown de raid sur les paires de Geode Pulse (72 s, 84 s, 133 s, 145 s, 193 s) : ~19,6 k par cast.

---

## Ravus and Darlissa (encounter 3485)

Aucun log disponible : aucun kill au classement, pas de données.

## Del'lynar Songwood (encounter 3487)

Aucun log disponible : aucun kill au classement, pas de données.

## Sonya Darkhollow (encounter 3490)

Aucun log disponible : aucun kill au classement, pas de données.
