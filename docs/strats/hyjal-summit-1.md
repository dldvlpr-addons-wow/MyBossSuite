# Hyjal Summit (Forever) — strats, partie 1

Source : kills WarcraftLogs Forever par boss (25 à 39 combats uniques selon le boss, doublons retirés, 0 wipe), date 2026-12-10. Raid de 20. Seuls les 10 premiers combats de chaque boss portent les casts et positions des joueurs : tout chiffre de placement vient d'eux, les autres chiffres sont mesurés sur tous les combats. Chaque chiffre vient de `reports/forever-hyjal/<encounterID>/` (rapport.json et evenements.jsonl), recalculé sur les événements. Ce qui est déduit sans chiffre est marqué **hypothèse**. Limites communes : aucun wipe dans les données, donc aucune comparaison kill/wipe ; les sorts « à éviter » se lisent par la comparaison entre kills propres et kills avec morts. Les logs ne contiennent aucun événement d'interruption : les assignations d'interruption restent donc **hypothèse**. Distances en unités de carte (environ des mètres, non vérifié). Les noms de joueurs sont volontairement absents.

## Bandalar, Summit Guardian (encounter 3337)

**PV max** (mesurés sur 20 combats) : Bandalar, Summit Guardian 1 881 385.

### En bref
- Les 3 joueurs marqués par Heaven's Wrath (dès 50 s environ, puis chaque minute) : éloignez-vous à 11 m de tout le monde dès la marque, l'explosion tue ceux qui sont collés (un marqué isolé ne touche que 3 joueurs).
- DPS : AoE sur les Treants dès leur arrivée (vers 20 s, 1 min 20 et 2 min 20), ils tuent surtout en fin de combat.
- Dispels : à Entangling Roots (vers 50 s), retirez d'abord le joueur immobilisé qui porte la marque.
- DPS distance et soigneurs : restez derrière le boss à plus de 10 m, vous évitez Thorns Aura ; soigneurs, soins soutenus sur la mêlée qui la subit.
- Tanks : défensif ou swap sur Wild Slash (gros coup toutes les 20 s) (hypothèse).

**Résumé**
- Ce qui tue (51 morts sur 37 kills) : Heaven's Wrath (explosion, 2 777 par coup, 16 morts dans 9 kills), les Treants et la mêlée (21 morts : Treants 15 dans 7 kills, mêlée du boss 6 dans 3 kills ; 2 kills à 8 morts chacun), Thorns Aura (8 morts dans 4 kills, 274 k dégâts par combat, première source de dégâts), Wild Slash (5 morts dans 4 kills).
- Ce qui fait wiper : rien ne le montre, 0 wipe sur 37. Les 2 kills à 8 morts (186 s et 193 s) perdent des joueurs dans les 70 dernières secondes, quand la 3e vague de Treants (vers 142 s) et la 3e Heaven's Wrath (179 s) arrivent.
- Meilleur kill (147,4 s, 0 mort) : sur ses 2 explosions de Heaven's Wrath, les 3 joueurs marqués sont les seuls touchés (3 touchés par cast) ; dans les autres kills la médiane est 10 touchés. Les kills les plus propres sont ceux où la marque est portée à l'écart du raid.

**Timeline (médiane du premier cast, min–max sur 37 kills)**

| temps | sort | ce qu'il fait | dispersion |
|---|---|---|---|
| 0,7 s | Thorns Aura | aura passive : 154 par tick, 1 777 ticks par combat, 11,7 touchés par cast. Presque tout sur la mêlée DPS (15 613 ticks DPS contre 2 101 tank et 55 soigneur) | 0,3–1,3 s |
| 14,8 s puis /20,6 s | Wild Slash | 5 060 par coup sur le tank (85 positions sur 101 touchent un tank), 8,6 casts par combat ; 6 casts sur 86 touchent 2 ou 3 joueurs | 11,7–15,9 s, σ 1,5 s |
| 20,6 s puis /60,7 s | Force of Nature | 3 vagues (20,6 / 81,3 / 142 s environ), 762 Treants vus sur 37 combats (environ 21 par combat), vie observée 27 s | 20,4–21,0 s |
| 49,0 s puis /60,7 s | Entangling Roots | 5 joueurs immobilisés par cast (max 5), 3,1 s d'incantation (début à 45,9 s), durée de l'immobilisation 4,3 s en médiane (0,7–9,0) | 48,2–49,1 s |
| 51,6 s puis /60,7 s | Heaven's Wrath | 3 joueurs marqués (debuff exactement 6,0 s), explosion à 57,6 / 118,3 / 179 s | 50,8–51,8 s |

Fenêtre dangereuse : 49–58 s (puis +60,7 s et +121,4 s). Roots à 49,0 s, marque de Wrath à 51,6 s, explosion à 57,6 s, avec la vague de Treants déjà en mêlée (spawn à 20,6 s, 81 s, 142 s).

**Placement par rôle et consignes**
- Tanks : devant le boss, 0–8 m (distance médiane 4,1 m). Wild Slash arrive sur eux toutes les 20,6 s : 5 060 par coup toutes les 20,6 s, premier à 14,8 s ; prévoir un défensif ou un swap sur les 2 tanks en rotation **hypothèse** (17 joueurs différents l'ont encaissé sur 10 combats, 95 coups).
- DPS mêlée : derrière le boss, 0–8 m (98 % du temps derrière, distance 4,6 m). C'est la zone qui encaisse Thorns Aura (228 dégâts/s mesurés sur 5 474 s-joueur) : prévoir des soins soutenus sur eux, pas de la dispersion.
- DPS distance : derrière, 20 m en médiane aujourd'hui ; la zone 25–35 m derrière est la moins chère (29 dégâts/s mesurés sur 1 427 s-joueur contre 42/s à 15–25 m). Au-delà de 10 m, ils ne reçoivent pas Thorns Aura (touchés à 4,9 m en moyenne, les autres à 19,3 m).
- Soigneurs : derrière, 15 m en médiane. Place conseillée : derrière, 25–35 m (29 dégâts/s).
- Heaven's Wrath : les 3 joueurs marqués s'éloignent du raid et des autres marqués dès la pose (51,6 s). Les joueurs touchés par l'explosion étaient à 6,8 m (médiane) et au plus 9,9 m du marqué (108 mesures) ; les non touchés étaient à 11,5 m ou plus (10e centile, minimum 8,0 m). Consigne : au moins 11 m entre un marqué et tout autre joueur. Un marqué dans la mêlée touche en moyenne 10 joueurs, un marqué isolé touche 3.
- Entangling Roots : 5 joueurs par cast, 4,3 s d'immobilisation en médiane. 69 des 140 Roots ont été dispel (Dispel Magic 48, Cleanse 19, Purify 2), soit environ 50 %. Les Roots (49,0 s) précèdent la marque de Wrath (51,6 s) de 2,6 s : en 15 casts échantillonnés, un marqué était immobilisé dans 3 cas seulement, donc ne pas surcharger la dispersion des marqués, mais dispel en priorité un joueur immobilisé qui porte la marque.
- Treants : 3 vagues d'environ 7 (20 par combat). Ils frappent 120 joueurs différents au total (pas de ciblage tank) et font 117 611 dégâts par combat (252 coups, environ 466 par coup) ; 7 kills sur 37 ont des morts causées par un Treant (15 morts au total, 10 d'entre elles entre 155 s et 190 s). Consigne : AoE ou cleave dès le spawn, sans les laisser à la mêlée plus de 27 s.

**Assignations**
- Dispels : Roots à 49,0 / 109,7 / 170,4 s sur 5 joueurs ; 69 dispels sur 140 Roots dans les 10 combats (Dispel Magic, Cleanse, Purify). Prioriser le joueur immobilisé qui porte la marque de Wrath.
- Interruptions : aucune interruption observable (sorts du boss : les begincast et casts concordent, par exemple Heaven's Wrath 2,7 et 2,7 par combat). **Hypothèse** : Wrath non interruptible.
- Défensifs : tank sur Wild Slash (cadence 20,6 s, premier à 14,8 s) ; raid sur Wrath si un marqué est collé à la mêlée (explosion à 57,6 s, 2 777 par coup, jusqu'à 17 touchés).
- Les 4 PNJ d'événement (Lady Starsong, Elder Sendariel, Mave Whisperwind, Baelin Ashleaf) lancent Savage Guidance / Lunar Guidance sur eux-mêmes, sans cible joueur : rien à gérer.

## Old Gloomlurker (encounter 3338)

**PV max** (mesurés sur 18 combats) : Old Gloomlurker 1 428 900 · Mist-Forgotten Horror 75 078.

### En bref
- DPS : un groupe de 5 bascule sur chaque Mist-Forgotten Horror dès son apparition (vers 30 s, 1 min 20, 2 min, 2 min 45) et le tue en moins de 48 s (maximum observé sur les kills à 0 mort de 149 s ou plus) ; Writhing Agony touche tout le raid toutes les 2 s et ne s'évite pas. Tuer les Horror vaut plus que la vitesse.
- Soigneurs : soin de raid constant dès 30 s ; le pire arrive après 2 min, quand 2 ou 3 Horror vivent.
- Tout le raid : défensif avant chaque Gruesome Wail (toutes les 18 s, il touche les 20 joueurs).
- Tank : stabilisez l'aggro avant le DPS à pleine puissance, des joueurs sont morts sous les coups du boss avant 11 s (5 morts dans 4 kills sur 37). Un seul tank prend Mournful Blow : taunt de sécurité (hypothèse).

**Résumé**
- Ce qui tue (93 morts sur 37 kills) : Writhing Agony des Mist-Forgotten Horror (54 morts dans 13 kills, 264 k dégâts par combat), puis la mêlée (15 morts : boss 12 dans 7 kills, Foglurker 3 dans 2 kills), Gruesome Wail (19 morts dans 8 kills, 1 451 par coup sur les 20 joueurs) et Mournful Blow (2 morts).
- Ce qui fait wiper : pas de wipe sur 37. Les 7 kills à 6 morts ou plus (6 à 19 morts, de 121 s à 167 s) ont tous un Horror qui a survécu 86 à 112 s ; les 18 kills à 0 mort de 149 s ou plus ont tué chaque Horror en 2 à 48 s.
- Meilleur kill (113,6 s, 2 morts) : il brûle le boss en laissant 2 Horror en vie jusqu'à la fin (spans de 34 s et 78 s) ; le kill à 117 s sans mort fait de même (38 et 82 s) ; le plus propre à durée raisonnable (149 s, 0 mort) tue ses 3 Horror en 22, 26 et 32 s. Tuer les Horror vite vaut plus que la vitesse.

**Timeline**

| temps | sort | ce qu'il fait | dispersion |
|---|---|---|---|
| 1,2 s | Melee | 1 220 par coup sur 1 tank (pas d'alternance de tank observée) | 0,5–1,9 s |
| 17,0 s puis /18,2 s | Gruesome Wail | 1 400 par coup (médiane), 20 joueurs touchés (médiane 20, max 20), 7,2 casts par combat | 15,8–19,4 s, σ 5,4 s |
| 33,3 s puis /43,7 s | Beseech the Mists | invoque 1 Mist-Forgotten Horror par cast (33,3 / 77,1 / 120,8 / 164 s), cadence très stable | 33,3–33,4 s |
| 33,3 s puis /43,7 s | Writhing Agony | chaque Horror vivant tique toutes les 2,0 s sur les 20 joueurs : 250 à 310 par tick et par Horror | 33,3–33,4 s |
| 35,2 s puis /35,2 s | Mournful Blow | 2 969 par coup (médiane du premier lot, 4 159 max ; moyenne 2 285 sur le premier lot et 1 661 sur le second) sur le tank, 3,7 par combat | 35,1–36,4 s |
| 35,7 s (médiane, 29 combats sur 37) | Renewing Fog | lancé par le boss sur un Horror, 51 casts sur 29 combats : **hypothèse** soin ou protection du Horror (aucun événement de soin ou d'aura dans les logs) | 33,3–164,3 s |

Foglurker (add, 28 combats sur 37) : arrive à 7,6 s en médiane, vit tout le combat, 1 666 coups sur les 28 combats, 3 morts. Sur les 7 combats du premier lot : arrivée à 5,5 s, 36 696 dégâts par combat, 363 coups répartis sur 19 joueurs.
Fenêtre dangereuse : tout ce qui suit 77 s, car 2 Horror vivants ou plus ajoutent 500+ de dégâts de raid toutes les 2 s, plus un Wail toutes les 18 s (1 400).

**Placement par rôle et consignes**
- Tanks : devant le boss ; un seul tank encaisse Mournful Blow (3 coups sur 3 sur le même joueur) : pas de swap sur la mécanique, un taunt de sécurité suffit **hypothèse**. Mêlée du boss : 5 morts avant 11 s dans 4 kills (à 0,8, 1,2, 2,6, 9,2 et 10,4 s), donc un tank qui perd l'aggro au pull : stabiliser l'aggro avant le DPS à pleine puissance.
- DPS mêlée : derrière, 0–8 m (138 dégâts/s mesurés sur 4 101 s-joueur, la zone la moins chère de la mêlée).
- DPS distance et soigneurs : le raid entier encaisse Wail et Writhing Agony, donc la position change peu ; Wail touche 20 joueurs sur 20 (médiane) à toute distance (1 400 par coup en médiane, 77 coups-clusters sur 10 combats). Zone la moins chère mesurée : derrière, 25–35 m (111 dégâts/s sur 132 s-joueur : trop peu mesuré, **hypothèse**).
- Writhing Agony : ne se dodge pas (20 touchés par tick). La parade est de supprimer la source : un groupe DPS dédié aux Horror dès leur apparition (33,3 / 77,1 / 120,8 / 164 s). Cible : kill en moins de 48 s ; les kills à 0 mort de 149 s ou plus étaient à 2–48 s.

**Assignations**
- Kill des Horror : au moins 1 groupe de 5 DPS (casters et mêlée) basculé sur chaque Horror à l'invocation ; les gagnants (0 mort, 149 s ou plus) en tuent un en 2 à 48 s.
- Soigneurs : 4 soigneurs ; le soin de raid est constant dès 33 s (environ 125 dégâts/s par Horror) ; les morts de masse arrivent après 120 s (47 morts entre 120 et 149 s, 17 entre 150 et 179 s, 18 entre 90 et 119 s, 5 avant 30 s) quand 2 à 3 Horror vivent.
- Dispels : 1 Cleanse sur Foul Disease dans 10 combats, sans enjeu.
- Interruptions : aucune interruption observable (Beseech the Mists : 30 begincast pour 31 casts). **Hypothèse** : pas d'interruption sur ce boss.
- Défensifs : tank sur Mournful Blow (35,2 s puis toutes les 35,2 s), raid sur Wail (17,0 / 36,4 / 54,6 s environ).

## Gharalis the Abyssal (encounter 3345)

**PV max** (mesurés sur 20 combats) : Gharalis the Abyssal 600 138 · Kathris 619 190.

### En bref
- Tout le raid : tuez Gharalis avant 1 min 25 à 1 min 30 (hypothèse), sinon Unstable Possession lui rend sa vie et le combat dure environ 1 min de plus.
- Soigneurs et raid : défensif avant chaque Boiling Scream (vers 14 s, 50 s, 1 min 30 et 2 min), DoT de raid qui ne s'évite pas ; les morts s'accumulent après 2 min.
- Tank : défensif sur Vicious Bite (vers 20 s, puis toutes les 22 s) ; le debuff ne se cumule pas (0 stack sur 40 logs), un swap n'est donc pas justifié ; 8 morts dans 7 kills.
- Tout le raid : ne vous groupez pas sur la cible de Rotting Spit (hypothèse), il touche ceux qui sont autour.
- Tank ou DPS : le second PNJ, Kathris, frappe en mêlée de 1 s à 100 s environ (surtout 60 à 100 s) puis de 140 à 180 s, et a fait 31 morts dans 18 kills sur 39 : tanker ou tuer tôt (hypothèse).

Le combat réunit deux acteurs : Gharalis the Abyssal (barre de vie principale) et un second PNJ nommé Kathris (npc 254472, différent du boss 3346 Kathris the Haunted) qui frappe en mêlée puis lance Piercing Wail. Il n'y a pas de phase WCL (0 transition sur 39 combats) : les phases ci-dessous viennent des événements.

**Résumé**
- Ce qui tue (106 morts sur 39 kills) : la mêlée du second PNJ Kathris et de Gharalis (35 morts, dont 31 de Kathris : 19 entre 8 et 64 s, 12 entre 137 et 171 s), Boiling Scream (28 morts dans 15 kills, 16 après 124 s), Rotting Spit (13 dans 10 kills), Reeking Miasma (10 dans 8 kills, 7 après 100 s), Vicious Bite (8 dans 7 kills, tank ou joueur ciblé) et Boiling Water (7 dans 5 kills : dégâts que le joueur s'inflige à lui-même, environ 2 000 par coup, origine inconnue).
- Ce qui fait wiper : rien ne le montre, 0 wipe sur 39. Les morts sont étalées (0 à 11 par combat, 8 kills sans mort) et se concentrent dans la seconde barre de vie (45 morts sur 106 entre 120 et 149 s, dont 16 de Boiling Scream).
- Meilleur kill (93,3 s, 1 mort) : le seul de son lot à finir avant le sort Unstable Possession (premier cast observé dans les 37 autres : 83,1 s, médiane 91,1 s, max 103,3 s). Le second lot a aussi un kill sans Possession (104,3 s de combat, 1 mort, dernier événement de Gharalis à 86,9 s) alors que Possession y est lancé entre 83,1 s et 103,3 s dans les 37 autres : le seuil n'est pas strictement 85 s. Dans ces 37 combats, la vie de Gharalis revient à 80–100 % dans les 3 s qui suivent le cast (95 % ou plus dans 36 cas sur 37) et le combat dure 138–234 s (médiane 170 s). Dans le meilleur kill, le dernier événement de Gharalis est à 76,7 s. **Hypothèse** : un kill de Gharalis avant 85 à 90 s évite la seconde barre (2 kills sur 39 en sont la preuve).

**Timeline**

| temps | sort | ce qu'il fait | dispersion |
|---|---|---|---|
| 1 s | Melee (Gharalis) | 1 518 par coup, tank | 0,9 s |
| 11,4 s puis /18,2 s | Rotting Spit (1263726 puis 1263733) | cast puis dégâts : 1 861 par coup (médiane, 2 579 max), 3 touchés en médiane (max 11), 6,2 casts par combat, s'arrête vers 16 % | 11,1–11,7 s |
| 14,0 s puis /32,8 s | Boiling Scream | DoT de raid : coup initial environ 890 puis 200–230 toutes les 2 s pendant 30,0 s (médiane de la durée), 19 touchés en médiane sur 20, 4 casts par combat (14,0 / 50,6 / 90,9 / 123,6 s dans le combat de référence) | 13,7–14,3 s |
| 14,3 s puis /19,4 s | Reeking Miasma | 3 joueurs touchés par cast (max 3), debuff de 5,7 s en médiane, aucun dégât sur le debuff posé par le boss ; le sort de dégâts périodiques porté par les joueurs (1298630) fait 298 en médiane par tick, 66 k par combat en médiane sur 19 joueurs, 10 morts dans 8 kills ; s'arrête vers 16 % | 14,2–14,6 s |
| 20,5 s puis /21,8 s | Vicious Bite | 553 par coup sur le tank, debuff de 20,0 s, s'arrête vers 28 % | 20,2–20,8 s |
| 34,7 s puis /5,5 s | Rotting Spit (1263738) | petits coups 784, 3 touchés, 9 debuffs par combat (0,8 s en médiane) | 16,7–122,4 s |
| 83,1–103,3 s | Unstable Possession | 1 cast par combat (37 combats sur 39) ; vie du boss de 0–12 % à 80–100 % dans les 3 s | 83,1–103,3 s |
| 83,6–222,6 s | Piercing Wail (Kathris) | 20 joueurs debuff 8,0 s (692 debuffs sur 38 combats), 1 cast | 83,6–222,6 s |

La vie de Gharalis passe sous 20 % vers 48 s (médiane) ; elle passe sous 10 % entre 46 s et 64 s dans 31 combats, entre 137 s et 161 s dans 8.
Fenêtre dangereuse : 90–100 s (Possession + Boiling Scream du 3e cycle à 90,9 s), puis 120–150 s (seconde barre de vie : 4 morts de Boiling Scream et 2 de Rotting Spit).

**Placement par rôle et consignes**
- Tanks : devant le boss. Vicious Bite et la mêlée visent le même joueur (log de 158 s : 1 seul joueur touché par Vicious Bite sur 4 casts) ; 8 morts de Vicious Bite dans 7 kills (à 21, 21, 41, 96, 118, 138, 138 et 155 s) : swap de tank sur le debuff de 20,0 s **hypothèse** ; Vicious Bite touche 2 joueurs dans 20 combats sur 39 et 3 dans 1, un seul dans 18, mais les logs ne disent pas si c'est un swap de tank.
- Raid : Boiling Scream touche 19 à 20 joueurs quelle que soit la distance (distance moyenne des touchés au centre : 17,5 m) : pas de placement qui l'évite ; coût mesuré 142–220 dégâts/s dans presque toutes les zones, sauf devant 8–15 m (355/s, Vicious Bite sur le tank). Les soigneurs doivent anticiper 4 DoT de 30 s qui se superposent partiellement à partir de 14 s, puis 50,6 s, 90,9 s et 123,6 s.
- Rotting Spit : 1 861 par coup, médiane 3 touchés (11 au plus) ; les joueurs touchés étaient à 3,3 m en médiane du centre du groupe touché (p90 14,2 m) et les non touchés à plus de 10,7 m (10e centile) : ne pas se grouper sur la cible. **Hypothèse** (45 casts mesurés, signal partiel).
- DPS mêlée et distance, soigneurs : aucune zone ne se détache nettement (le rapport propose DPS mêlée à droite 8–15 m, distance et soigneurs à gauche 25–35 m, à 142–158 dégâts/s mesurés, contre 176–220 ailleurs) : choisir la zone la moins chère, soit 25–35 m à gauche pour les distances et soigneurs.
- Kathris (PNJ) : 954 coups de mêlée sur 39 combats, 2 218 par coup en médiane, 31 morts ; il frappe de 1 s à 100 s environ, surtout entre 60 et 100 s (575 coups sur 954), puis de 140 à 180 s (222 coups). **Hypothèse** : à tanker ou tuer tôt ; aucun tank n'est identifié dans les données.

**Assignations**
- Interruptions : 59 begincast pour 148 casts de Rotting Spit, 44 pour 42 de Boiling Scream : rien d'interrompu observable (casts répétés de Rotting Spit). **Hypothèse** : pas d'interruption.
- Dispels : 3 casts de dispel dans 10 combats (Abolish Disease 2, Dispel Magic 1), aucun lié à Reeking Miasma ou Boiling Scream : pas d'assignation chiffrée.
- Défensifs : raid avant le coup initial de Boiling Scream (890) à 14,0 s, 50,6 s, 90,9 s, 123,6 s ; tank sur Vicious Bite (20,5 s puis /21,8 s).

## Kathris the Haunted (encounter 3346)

**PV max** (mesurés sur 19 combats) : Kathris 4 488 750 · Fragmented Soul 34 023.

### En bref
- DPS : tuez chaque vague de Fragmented Soul en moins de 20 s après sa naissance (vers 50 s, 1 min 50 et 2 min 50) ; une vague qui survit lance Malady, un DoT de raid qui a tué jusqu'à 17 joueurs en 1 s.
- Interrupteurs : un joueur prêt sur Shriek dès 7 s puis toutes les 14 s, il est presque toujours interrompu.
- Soigneurs : défensifs sur Tortured Mind (vers 16 s puis toutes les 70 s, 7 joueurs touchés) et dans les 20 s après chaque naissance d'âmes.
- DPS mêlée : restez sur le côté du boss, pas devant, Shrouding Bolt y touche tout le groupe.

Limite : le repère de placement est supposé (aucun acteur ne porte le nom du combat), la vie du boss n'est pas exploitable (6,6 s à 90–40 % puis valeurs peu fiables) : pas de phases par % de vie, les phases ci-dessous viennent des événements (Soul Tether).

**Résumé**
- Ce qui tue (293 morts sur 39 kills) : Malady, lancé par les Fragmented Soul (227 morts dans 19 kills, de 1 à 17 par kill), loin devant Shrouding Bolt (16 dans 13 kills), Tortured Mind (15 dans 6), Shriek (8 dans 2), Fractured Soul (7 dans 6 : dégâts qui touchent les joueurs marqués par Soul Rip, 602 des 603 marqués, 1 806 en médiane par coup), Shadow Vent (5 dans 5) et Haunt (5 dans 3).
- Ce qui fait wiper : 0 wipe sur 39. Le sort qui peut en faire un est Malady : DoT de raid de 1 078 par coup en moyenne (premier lot : 949, 16,2 joueurs touchés ; médiane de tous les coups 550, 7 142 au maximum ; tick toutes les 1,2 s, debuff cumulé) qui tue jusqu'à 17 joueurs en 1 s ; un kill de 221 s a fini à 20 morts. Il n'apparaît que quand une vague d'âmes survit.
- Meilleur kill (147,8 s, 4 morts) : plus court de 17 s que le suivant ; ses 4 morts sont de Malady dans les 3 dernières secondes (145–147 s) sur la vague de la 3e Soul Tether. Les 11 kills à 0 mort (183, 184, 185, 206, 212, 213, 216, 218, 222, 253 et 253 s) : 5 sans aucun dégât de Malady (183, 213, 222, 253 et 253 s), 6 avec 26 170 à 55 445 de dégâts de Malady mais 0 mort.

**Timeline (médiane du premier cast, min–max)**

| temps | sort | ce qu'il fait | dispersion |
|---|---|---|---|
| 5,1–6,6 s puis /41,9 s | Shrouding Bolt | 1 361 (médiane, 8 026 max), 3 touchés, 210 casts achevés sur 215 incantés (39 combats), incantation 1,5 s, 16 morts dans 13 kills | 6,0–7,8 s |
| 7,3 s | Shriek | incantation 2,0 s, 328 incantés pour 7 achevés dans 6 combats (97,9 % interrompus), cadence 14,3 s (7,5 / 17,2 / 30,1 s dans un log) ; achevé : 3 516, 5 touchés, 8 morts dans 2 kills | 6,4–220,7 s |
| 15,8 s puis /69,6 s | Tortured Mind | dégâts instantanés environ 1 700 par coup (max 2 898) sur 7 joueurs (3 casts par combat), 15 morts dans 6 kills ; le debuff dure 2,9 s en médiane | 15,0–71,9 s |
| 24,6 s puis /53,4 s | Haunt | 3 casts (24 / 81 / 133 s dans un log), ticks de 538 (médiane) sur 10 joueurs à la fois, 19 clusters de ticks par combat, environ 5 s de ticks par cast | 22,1–27,3 s |
| 44,9 s puis /62,5 s | Soul Tether | 3 casts (37–49 s, 95–122 s, 155–193 s) ; Soul Rip pose 5 / 8 / 10 debuffs, soit 23 joueurs au total | 37,2–49,1 s |
| 50,8 s (+5 s après Soul Tether) | Birth / Soul Vigor | naissance des Fragmented Soul : 23 par combat (5 + 8 + 10) | 46,7–54,2 s |
| 52,9 s puis /2,1 s | Shadow Vent | 649 par coup sur 1 joueur (médiane, jusqu'à 11), 40 casts par combat | 45,3–57,1 s |
| 201,9 s (147,2–222,3 s), 17 logs sur 39 | Malady | une vague d'âmes survivante + 8 à 25 s ; 4,5 casts par combat | 147,2–222,3 s |

Les 3 Soul Tether définissent 3 vagues d'âmes (environ 50 s, 110 s, 170 s). Malady commence 8 à 25 s après le début d'une vague (30 combats, médiane 20 s, mesuré au premier Soul Vigor de la vague, 26 fois sur 30 après la 3e vague), et 8 s après dans le meilleur kill. Les kills à 0 mort sans dégât de Malady (183, 213, 222, 253 et 253 s) tuent leurs vagues avant ce délai **hypothèse** (la mort des âmes n'est pas dans les événements). Fenêtre dangereuse : 20 s après chaque Birth (surtout la 3e vague, 172–198 s), où Haunt, Shadow Vent et Shrouding Bolt continuent.

**Placement par rôle et consignes**
- Tanks : devant, 7,3 m (65 % du temps devant). Mêlée du boss 1 343 par coup, 1,7 joueur par combat ; Shrouding Bolt touche des joueurs à 1,3 m en médiane du centre (3 touchés, p90 6,6 m) : mêlée groupée.
- DPS mêlée : à gauche, 0–8 m (135 dégâts/s mesurés sur 998 s-joueur, le plus bas de la zone proche). Devant 0–8 m est le pire (268/s, Shrouding Bolt).
- DPS distance et soigneurs : places habituelles 25 m (distance) et 23 m (soigneurs) ; zone la moins chère : 35 m et plus (32–74 dégâts/s, Shadow Vent) pour les distance, derrière 15–25 m (71/s) pour les soigneurs. Haunt, Tortured Mind et Shadow Vent ne se dodge pas par le placement : Haunt touche 10 joueurs sur 20 en permanence, médiane à 10,7 m du centre des touchés (p90 21,1 m), Tortured Mind frappe 7 joueurs répartis (médiane 9,7 m, p90 21,5 m).
- Fragmented Soul : une vague de 5, 8 puis 10 âmes ; les tuer en moins de 20 s après Birth. **Hypothèse** : chaque joueur Soul Rip a produit une âme (23 = 5 + 8 + 10), à confirmer en jeu.

**Assignations**
- Interruptions : Shriek en priorité (incantation 2,0 s, 7,2 casts par combat ; 80 des 82 incantations ont un coup de Kick, Pummel, Earth Shock, Shield Bash, Counterspell ou Silence dans les 3 s : Pummel 25, Earth Shock 23, Kick 21, Shield Bash 7, Counterspell 3, Silence 1). Un interrupteur prêt à 7,5 s puis toutes les 14,3 s. Shrouding Bolt : 5 interrompus sur 215 (210 achevés), incantation 1,5 s, **hypothèse** non fiable avec les cooldowns actuels.
- Dispels : Tortured Mind, Remove Curse : 107 casts, 91 retirent le debuff (85 %) en 2,9 s en médiane ; les dégâts sont instantanés au cast, donc le dispel ne les évite pas. Aucun dégât supplémentaire à l'expiration n'a été mesuré (0 sur 112 expirations et 0 sur 91 dispels).
- Défensifs : Tortured Mind (15,8 s puis /69,6 s : 7 joueurs, 1 700 par coup), Haunt, et la fenêtre 20 s après chaque Birth.

## Anara Chillwind (encounter 3341)

**PV max** (mesurés sur 17 combats) : Anara Chillwind 1 606 846.

### En bref
- Tout le raid : tuez le boss avant 2 min 20 ; Singularity démarre à heure fixe, touche 19 joueurs sur 20 toutes les 1,5 s et ne s'évite pas, 296 morts sur 338 viennent après.
- Tout le raid après 2 min 20 : ne restez pas empilés, Gravity Well touche les joueurs groupés (hypothèse).
- DPS distance et soigneurs : soyez à 20 m ou plus du boss avant Lunar Venting (vers 16 s) et Umbral Venting (vers 1 min 37), il touche tout ce qui est à moins de 17 m.
- Soigneurs : défensifs de raid à 16 s, vers 1 min 05 (Lunar Cascade, 3 impacts), vers 1 min 37 et dès 2 min 20.
- Tanks : défensif ou swap sur Lunar Fire (vers 12 s) et Umbral Fire (vers 1 min 30) (hypothèse).

**Résumé**
- Ce qui tue (338 morts sur 36 kills) : Singularity (92 morts dans 30 kills), Lunar Mark (57 dans 24), Gravity Well (48 dans 22), Starfall (34 dans 21), Lunar Venting (32 dans 11), Lunar Expulsion (30 dans 9) et Umbral Collapse (19 dans 13) ; 296 des 338 morts tombent après 141,4 s, quand Singularity démarre. Après 141,4 s : Lunar Mark 55 morts sur 57, Gravity Well 47 sur 48, Lunar Venting 32 sur 32, Lunar Expulsion 27 sur 30, Starfall 21 sur 34. Lunar Venting, Lunar Expulsion et Starfall reviennent dans la phase finale (vers 158 s, 158 s et 163 s) et y tuent.
- Ce qui fait wiper : rien (0 wipe sur 36), mais la phase finale est un compte à rebours : Singularity est lancé à 141,5 s (141,0–141,8 s sur 33 logs), donc à heure fixe et pas à un seuil de vie (vie du boss à ce cast : 1,8 à 22,6 % sur 32 logs). Dégâts : 324 par tick sur 19 joueurs en médiane (max 20), 25 casts par combat, 1,5 s entre deux. Plus le combat dépasse 141,5 s, plus il y a de morts en tendance (4 morts à 143,9 s, 9 à 149,8 s, 15 à 157,2 s, 21 à 179,5 s ; corrélation +0,28 entre durée et morts sur les 33 kills avec Singularity, donc faible) avec de fortes exceptions (0 mort à 151,6 s, 4 morts à 175,8 s).
- Meilleur kill (129,6 s, 0 mort) : l'un des 3 kills qui finissent avant Singularity (129,6 s et 131,3 s sans mort, 137,0 s avec 2 morts ; aucun cast Singularity). Il n'a ni Singularity, ni Gravity Well final. Le moment critique est de tuer le boss avant 141,5 s.

**Timeline (médiane du premier cast, min–max)**

| temps | sort | ce qu'il fait | dispersion |
|---|---|---|---|
| 1,2 s | Melee | 1 273 par coup, tank | 0,8–2,3 s |
| 7,5 s puis /21,9 s | Lunar Mark | 6 joueurs par cast, tick d'environ 820 par seconde, debuff 3,2 s en médiane (dispel ou non) ; 4,3 casts par combat ; 57 morts (55 après 141 s) | 6,5–7,6 s |
| 9,3 s puis /2,1 s | Collapsing Star | lancé par un add du nom du boss (npc 265464) : 394 par tick sur 8 joueurs (médiane des cibles à 1,7 m du centre des touchés), debuff 0,6 s ; 7 morts dans 7 kills (13 combats sur 36 en portent le cast) | 8,1–11,1 s |
| 12,3 s puis /31,6 s | Lunar Fire | 2 230 par coup sur le tank (3 casts par combat, cadence 31,6 s), debuff 5,6 s | 12,0–12,4 s |
| 16,4 s (puis vers 48 s dans 15 combats sur 28, vers 158 s dans 8) | Lunar Venting | 32 morts dans 11 kills, toutes après 158 s ; 2 301 par coup sur 15 joueurs en médiane au premier passage (max touché à 33 m, p90 19,1 m) ; les non touchés étaient à 17,2 m ou plus du boss (10e centile, médiane 25,1 m) | 16,3–16,4 s |
| 18,2 s puis /18,2 s (3 casts : 18 / 36 / 55 s) | Starfall | impact 3 s après le cast : 4 906 par coup, 2,9 touchés, distance au boss des touchés 17,9 m contre 17,1 m pour les autres : ciblage aléatoire, 34 morts dans 21 kills (21 après 141 s, vers 163 s) | 17,9–18,3 s |
| 18,7 s puis 49 s | Lunar Expulsion | 3 203 par coup sur 3 joueurs près du boss (6,4 m en médiane contre 15,0 m pour les autres) ; 30 morts dans 9 kills, dont 27 après 141 s (vers 156 s) | 15,9–50,1 s |
| 62,6 s | Astral Bulwark | aucun dégât, cast fixe (62,3–62,6 s) ; **hypothèse** bouclier du boss (vie à 60 % à ce moment) | 62,3–62,6 s |
| 65,2 s (impacts 69,3 / 72 / 75 s) | Lunar Cascade | 3 impacts de 1 688 sur 15,9 joueurs (raid) à 3 s d'écart, distance au boss des touchés 23,8 m en médiane ; 5 morts dans 4 kills | 64,9–65,4 s |
| 82,7 s puis /31,6 s | Umbral Mark | 6 debuffs par combat, 1 698 par coup, 4,6 touchés, cible à 20,9 m du boss (médiane) contre 14,4 m pour les autres | 82,4–82,9 s |
| 86,5 s puis /1,7 s | Umbral Collapse | lancé par Umbral Void (6 par combat sur 2 logs) : 521 par tick sur 8,5 joueurs, 19 morts dans 13 kills | 86,3–86,7 s |
| 92,4 s puis /31,6 s | Umbral Fire | 1 960 par coup sur le tank (2 par combat, 92 et 124 s) | 91,9–92,6 s |
| 96,7 s, 114,5 s | Umbral Venting | 2 037 par coup sur 15 joueurs du raid, touchés à 3,9 m du boss en médiane, les autres à 20,1 m ou plus (3 mesures) | 95,9–128,1 s |
| 101 s | Umbral Expulsion | 2 860 par coup sur 2,2 joueurs près du boss (3,6 m) | 93,7–131,6 s |
| 141,5 s | Singularity | voir résumé ; debuff de 14,9 s en médiane ; 92 morts | 141,0–141,8 s |
| 152,0 s (premiers dégâts, 27 combats) | Gravity Well | 2 422 par coup, 5 touchés par cast, 48 morts dans 22 kills ; les touchés étaient à 2,4 m en médiane du centre du groupe touché (8 casts) | 91–168 s |

Phases (vie du boss à l'instant du premier cast, médiane) : Lunar, 100 à environ 59 % (0–69 s) ; Umbral, de 59 à 10 % (69–142 s) ; Singularity à partir de 10 % de vie vers 142 s selon le rapport. Le cast de Singularity à 141,5 s (141,0–141,8 s) dans 33 logs sur 36 est un déclencheur horaire et non de vie : la vie du boss à ce cast va de 1,8 % à 22,6 % (32 logs, dernière valeur connue) pour une heure qui varie de moins d'une seconde ; les 3 kills sans Singularity finissent avant 141,0 s (129,6, 131,3 et 137,0 s).
Fenêtre dangereuse : 16–19 s (Venting + Starfall + Expulsion), 65–75 s (Cascade), 86–101 s (Umbral Collapse, Fire, Venting, Expulsion), puis tout ce qui suit 141,5 s.

**Placement par rôle et consignes**
- Tanks : devant, 3,2 m (92 % devant), 2 tanks. Lunar Fire (12,3 s) et Umbral Fire (92,4 s) : 2 230 et 1 960, un défensif ou un swap sur chacun (aucun swap observé : **hypothèse**).
- DPS mêlée : derrière, 0–8 m (3,6 m, 173 dégâts/s mesurés sur 2 623 s-joueur). Lunar Expulsion (3 203) et Umbral Expulsion (2 860) touchent des joueurs à 3–6 m du boss : 3 joueurs en tout par cast, donc 1 à 2 de la mêlée.
- Distance : place habituelle 14 m ; Lunar Venting (16,4 s) et Umbral Venting (96,7 s) touchent tout joueur à moins de 17 m du boss (non touchés : 17,2 m au moins) : les distance et soigneurs doivent être à 20 m ou plus à ces moments. Zone conseillée : derrière, 25–35 m (66 dégâts/s mesurés sur 1 082 s-joueur).
- Soigneurs : 6,8 m en médiane (23 % devant, 54 % derrière) dans le meilleur kill. Un soigneur à 6,8 m prend Venting (2 301) : à reculer à 20 m avant 16,4 s et 96,7 s. Zone conseillée : derrière 25–35 m.
- Starfall : ciblage aléatoire (distance des touchés 17,9 m contre 17,1 m) : pas de placement ; 4 906 par coup, prévoir des soins sur 3 joueurs à 21 s, 39 s, 58 s (3 casts).
- Gravity Well : les joueurs touchés étaient groupés (2,4 m du centre, p90 5,3 m) : ne pas rester empilés après 141,5 s ; **hypothèse** (8 casts mesurés).
- Singularity : débuffe 19 joueurs sur 20 toutes les 1,5 s ; ne se dodge pas (touchés à 10,0 m du centre en médiane, p90 21 m) : seule parade, tuer le boss avant 141,5 s.

**Assignations**
- Dispels : 428 casts de Dispel Magic (216) et Cleanse (212) ; 222 retirent Lunar Mark (Magic 121, Cleanse 101), 61 Umbral Mark, 33 Collapsing Star, 22 Lunar Fire, 15 Umbral Fire. Latence de dispel : 3,2 s en médiane, et le debuff dure 3,2 s en médiane dispel ou non (2,6 s non dispel) : le dispel ne raccourcit pas la marque de façon mesurable. **Hypothèse** : dispel de Lunar Mark peu utile ; garder 2 dispelleurs pour Umbral Mark (82,7 s, 6 debuffs) et Lunar Fire / Umbral Fire sur le tank.
- Interruptions : 1 Pummel et 149 Earth Shock dans les logs, aucun lien avec un cast du boss (tous les begincast aboutissent : Lunar Mark 45/45, Starfall 41/41) : rien à interrompre.
- Défensifs : raid à 16,4 s (Venting), 65–75 s (Cascade, 3 impacts de 1 688), 96,7 s (Umbral Venting), puis dès 141,5 s ; tank à 12,3 s et 92,4 s.

## Elder Minderel (encounter 3342)

**PV max** (mesurés sur 16 combats) : Elder Minderel 1 586 079 · Huntress Sylandris 314 358 · Huntress Aelandra 314 358.

### En bref
- Soigneurs : défensifs de raid sur chaque Moonfire (toutes les 23 s en phase 2, 7 joueurs touchés pour environ 7 000 chacun), il ne s'évite pas et ne se dispel presque pas.
- Dispels : après chaque Prismatic Affliction, Bloom d'abord (DoT fort, jusqu'à 30 s), puis Wither, puis Enfeeble.
- DPS : finissez vite la phase 1 (council et adds), c'est elle qui fait varier la durée du combat, de 2 à 8 min (hypothèse).
- Tanks : au moins 2, les Huntresses, l'Elder, Druid of the Claw et les Sentinels frappent en mêlée (38 morts).
- DPS mêlée et distance : restez à plus de 6 m des Huntresses sauf au contact, Glaive ne touche que le contact ; Lucent Beam vise les éloignés, prévoyez 2 soigneurs pour eux (hypothèse).

Combat de conseil : le repère de placement est Elder Minderel (présent dès le pull), mais d'autres acteurs agissent en parallèle (Huntress Aelandra, Huntress Sylandris, Druid of the Talon, Druid of the Claw, Blackthorne Sentinel). Combat long et très variable : 287 à 724 s (médiane 365 s). Les phases ci-dessous sont déduites des événements, la vie du boss n'est pas une phase WCL.

**Résumé**
- Ce qui tue (154 morts sur 33 kills) : Moonfire (96 morts dans 21 kills), la mêlée des PNJ (38 morts dans 19 kills, dont Druid of the Claw 14, Blackthorne Sentinel 9), Bloom (8 dans 6 kills), Lunar Rage (3), Enfeeble (2) et Glaive (1). 143 morts sur 154 tombent après le premier Moonfire (phase 2).
- Ce qui fait wiper : 0 wipe sur 33. La durée est ce qui varie : la phase 1 (council et adds) dure de 113 à 476 s (Elder Minderel reste à 100 % de vie pendant toute cette phase dans les 29 logs où sa vie est mesurée avant la phase 2), la phase 2 (Elder, 100 à 0 % en 139–294 s, médiane 192 s) varie moins. Les deux kills les plus longs (552 s et 724 s) ont 6 et 16 morts ; le kill de 466 s a 15 morts.
- Meilleur kill (286,9 s, 1 mort) : phase 1 en 122 s (Crystallize à 109 s ; 101 s et 103 s dans deux autres kills de 294 s et 302 s), phase 2 en 165 s. Les 2 Huntresses y meurent à 59 et 77 s (dernier événement), contre jusqu'à 124 s dans le kill de 724 s. **Hypothèse** : vitesse de la phase 1 = vitesse du kill ; le déclencheur de la phase 2 (Crystallize puis Moonfire 13 s plus tard) n'est pas identifiable dans les données.

**Timeline**

| temps | sort | ce qu'il fait | dispersion |
|---|---|---|---|
| 1,1 s | Thorns Aura (Elder) | 86 par tick, 167 ticks par combat, 7,4 joueurs ; mêlée et soigneurs au contact | 0,4–28,7 s |
| 5,4 s puis /2,4 s | Glaive (Huntress Aelandra et Sylandris) | 596 par coup, 15,4 joueurs touchés par combat ; touchés à 4,9 m en médiane des Huntresses, les autres à plus de 6,0 m (10e centile) : cleave mêlée | 5,2–9,7 s |
| 16,9 s puis /7,0 s | Lucent Beam (Huntresses) | 999 par coup, 11,2 joueurs touchés par combat, debuff court (1,5 s) ; touchés à 33,5 m des Huntresses en médiane contre 23,9 m pour les autres : cible les éloignés | 16,5–17,5 s |
| 24,6 s | Blackthorne Sentinel (adds) | environ 30 instances par combat, 198 coups de mêlée par combat, 1 mort | 23,0–25,6 s |
| 31,5 s (23,2–64,8) | Lunar Rage (Huntresses) | 2 235 par coup sur 1,9 joueur (médiane), casts uniques : 28 s à 65 s, 1 mort | 28,1–70,6 s |
| 36,7 s puis /29,5 s | Debilitate (Druid of the Talon) | 9,6 casts par combat (11,6 sur le premier lot), 10,2 debuffs par combat sur le premier lot, durée 11,6 s en médiane | 36,3–37,5 s |
| 71,1 s puis /59,0 s | Berserk (Druid of the Claw) | 6,8 casts par combat ; **hypothèse** : enrage de l'add | 70,0–191,1 s |
| 101–463 s (158 s en médiane) | Crystallize (Elder + Sentinels) | début de la phase 2, 4,7 casts par combat de l'Elder, /45 s | 100,6–462,6 s |
| +13 s après Crystallize (113–476 s, 171 s en médiane) | Moonfire | 7 joueurs par cast, 1 445 par tick, 5 ticks sur 12,0 s, soit environ 7 200 par joueur et par cast ; cast toutes les 23,1 s (0 / 23,1 / 46,1 / 70,4 / 92,3 s depuis le début de la phase 2) ; Cyclone (1,8 s) et Faerie Fire (31,0 s) en parallèle | 113,2–476,0 s |
| +85 s après le début de la phase 2 (7–136 s) | Prismatic Affliction | 3,0 casts par combat, /47,4 s, pose 3 debuffs : Enfeeble (malédiction), Wither (maladie), Bloom (poison) | 181,5–607,6 s |
| après Prismatic | Bloom | DoT d'environ 680 par seconde jusqu'à 30 s, 8,5 joueurs touchés, 12,5 debuffs par combat, 8 morts dans 6 kills | 190,7–608,6 s |
| 511,6 s (2 logs) | Enfeeble (1290040) | 3 424 par coup sur le tank, 1 mort | 358–665 s |

Fenêtre dangereuse : chaque Moonfire (+0 s, 3 s, 6 s, 9 s, 12 s de ticks sur 7 joueurs), et la phase 2 au-delà de 100 s quand Prismatic Affliction s'ajoute (Bloom + Moonfire sur des joueurs différents).

**Placement par rôle et consignes**
- Tanks : devant, 7,2 m. Il faut au moins 2 tanks : Huntresses, Elder, Druid of the Claw et Sentinels frappent en mêlée (Melee de l'Elder 602 par coup, 13,3 joueurs touchés par combat ; 12 morts de mêlée sur le premier lot, 38 sur les 33 kills tous PNJ confondus).
- DPS mêlée : derrière le boss, 5,1 m. Zone la moins chère : derrière 0–8 m (149 dégâts/s mesurés sur 2 607 s-joueur) ; Thorns Aura est la source des dégâts de contact (167 ticks de 86 par combat).
- DPS distance et soigneurs : la différence entre zones est faible (115 à 215 dégâts/s dans presque toutes les zones, moins de 100/s seulement à 35 m et plus : 37 à 193 s-joueur mesurés). Place suggérée : derrière, 15–25 m pour les distance (145/s sur 2 826 s-joueur), 25–35 m pour les soigneurs (115/s). Lucent Beam vise les éloignés : prévoir 2 soigneurs pour eux, jamais le même joueur d'un cast à l'autre **hypothèse**.
- Glaive : joueurs touchés à 4,9 m en médiane (417 casts mesurés) : seule la mêlée au contact des Huntresses ; tout le reste à plus de 6 m.
- Moonfire : touche 7 joueurs par cast (7 cibles, 8,3 casts par combat), 19,3 joueurs différents touchés par combat : la cible tourne dans tout le raid ; pas de placement qui l'évite.

**Assignations**
- Dispels par Prismatic Affliction (2,5 casts, /47,3 s) : Bloom (poison) : Abolish Poison 26 et Cleanse 29 retirent 55 des 118 debuffs ; Wither (maladie) : Abolish Disease 47, Cleanse 21, Cure Disease 7 sur 108 ; Enfeeble (malédiction) : Remove Curse 27 sur 103. Prioriser Bloom (680 par seconde, jusqu'à 30 s) puis Wither puis Enfeeble. Le Moonfire se dispel très peu (2 Cure Disease), donc se soigne plutôt qu'il ne se dispel.
- Interruptions : Cyclone (88 casts, 8,8 par combat, 1,8 s d'incantation) et Lucent Beam (2,7 begincast par Huntress, tous suivis de cast) : aucun begincast interrompu observable. **Hypothèse** : pas d'interruption.
- Défensifs : raid sur chaque Moonfire (cast à +0 s, puis /23,1 s : 7 joueurs à 1 445 par tick), tank sur Enfeeble (1290040), Lunar Rage (2 235 sur 1,9 joueur, cible à 12 m en médiane du lanceur).

## Tracker Stillwind (encounter 3343)

**PV max** (mesurés sur 11 combats) : Tracker Stillwind 2 305 292.

### En bref
- Tout le raid : Enrage tombe quand le boss passe à environ 15 % de vie (entre 2 min 55 et 3 min 56 selon la vitesse du DPS), et le raid meurt après ; DPS à fond, le kill doit suivre en 30 à 40 s.
- Soigneurs : soins dédiés aux 6 joueurs visés par Serrated Barb (vers 11 s, puis toutes les 30 s), environ 8 700 chacun sur 15 s ; les joueurs visés prennent un défensif perso.
- DPS distance : tenez-vous à 7 m du joueur visé par Freezing Arrow, et à plus de 8 m les uns des autres pour Multi-Shot (hypothèse).
- Tout le raid : contournez les pièges de Freezing Trap à partir de 62 s ; Howling Wind juste avant pourrait pousser dans les pièges (hypothèse).
- Tanks : swap à chaque Pierce Armor (vers 1 min, puis toutes les 24 s) (hypothèse).
- DPS mêlée : restez derrière le boss, jamais devant, Burning Blade y fait le plus de dégâts.

**Résumé**
- Ce qui tue (125 morts sur 25 kills) : Serrated Barb (45 morts dans 18 kills, première source de dégâts : 329 k par combat en médiane), Burning Blade (19 dans 15), Multi-Shot (17 dans 10), Biting Chill (14 dans 11), la mêlée (10 dans 7), Freezing Trap (7 dans 6) et Chilling Blade (4 dans 3). Les morts sont en fin de combat : 82 sur 125 tombent après 180 s (44 entre 180 et 209 s, 17 entre 210 et 239 s, 19 entre 240 et 269 s, 2 après 270 s) ; 29 entre 90 et 119 s.
- Ce qui fait wiper : 0 wipe sur 25, mais la phase qui suit Enrage (cast unique entre 175 et 236 s) est celle où le raid meurt. Le kill se termine 30 à 38 s après Enrage dans 21 combats sur 25 (0 à 8 morts) ; il se termine 47 s (trois combats, 8, 8 et 12 morts) et 51 s (un combat, 19 morts) après Enrage dans les 4 autres.
- Meilleur kill (204,8 s, 0 mort) : Enrage à 175 s, kill 30 s plus tard, le plus court des 10. Un seul autre kill est sans mort (270 s). Enrage n'est pas à heure fixe (175–236 s sur 25 kills) mais à un seuil de vie : le boss est à 12,3–15,0 % de vie au cast dans les 24 kills où sa vie est lue (14,7 % en médiane).

**Timeline (médiane du premier cast, min–max)**

| temps | sort | ce qu'il fait | dispersion |
|---|---|---|---|
| 0 s puis /2,3 s | Biting Chill | aura de raid constante : 146 par tick, 280 ticks-clusters par combat, 20 joueurs ; 214 k dégâts par combat ; aucune montée de dégâts (146 à 876 max sur tout le combat) | 0,0–0,1 s |
| 1,3 s | Melee | 607 par coup, tank | 0,7–2,2 s |
| 2,4 s | Burning Blade | 2 880–2 903 par coup, 1 cible en médiane (9 au plus), 14,9 clusters par combat, touchés à 4,1 m du boss (p90 7,0 m), 19 morts dans 15 kills | 1,2–5,6 s |
| 11,5 s puis /31,6 s (log de 205 s : /20,7 s après 71 s) | Serrated Barb | 6 joueurs par cast ; coup initial d'environ 2 700 puis 5 ticks de 1 200 toutes les 3 s sur 15 s (environ 8 700 par joueur) ; 7,9 casts par combat ; 45 morts dans 18 kills | 7,1–17,0 s |
| 11,4 s puis /20,7 s | Multi-Shot | 1 155 en médiane, 2 touchés (jusqu'à 10) ; les touchés étaient à 15,1 m du boss contre 9,4 m pour les autres ; voisins de la cible touchés à 5,1 m du centre (p90 14,9 m), non touchés à 7,5 m ou plus ; 17 morts dans 10 kills | 10,5–12,8 s |
| 46,0 s puis /92,3 s | Frosted Armaments | passe en posture froid : Chilling Blade (758 par coup sur le tank, 52,9 clusters par combat) à 46–92 s, 138–184 s, 230–276 s | 45,1–46,2 s |
| 92,1 s puis /92,3 s | Fiery Armaments | posture feu : Burning Blade à 0–46 s, 92–138 s, 184–230 s | 91,3–92,3 s |
| 49,4 s | Chilling Blade | 758 par coup, 2,1 joueurs, debuff 6,1 par combat (durée 19,8 s en médiane) ; 4 morts dans 3 kills | 48,6–51,3 s |
| 55,4 s puis /17,0 s | Freezing Arrow | 1 joueur visé, puis explosion de 1 041 sur 2 joueurs en médiane (9 au plus), touchés à 3,2 m du centre (p90 18,5 m), non touchés à plus de 6,0 m ; 6,6 casts par combat | 53,4–61,7 s |
| 59,9 s puis /29,2 s | Howling Wind | cast de 3,0 s (56,9 s de début), 4,4 casts ; crée 4 instances d'un PNJ « Wind » (effet inconnu, **hypothèse** : poussée) | 59,1–60,1 s |
| 61,8 s puis /24,3 s | Pierce Armor | sur le tank, debuff 15,0 s, 271 par coup ; s'arrête vers 23 % de vie ; alterne 2 tanks dans le combat à 205 s (62 s, 83 s, 153 s, 174 s) | 60,9–62,7 s |
| 62,5 s puis /1,9 s | Freezing Trap (zone) | 5,5 pièges par combat, 169 par tick sur 1 joueur (médiane), jusqu'à 16 ; coup de déclenchement 1 933 sur 1 joueur, 7 morts dans 6 kills | 57,6–159,3 s |
| 175–236 s | Enrage | cast unique, quand le boss passe à environ 15 % de vie | 175,2–236,3 s |

Phases : posture feu 0–46 s, froid 46–92 s, feu 92–138 s, froid 138–184 s, feu 184–230 s ; cette alternance est régulière à 0,1 s près dans les 10 combats. Le rapport propose aussi des seuils de vie (77 % à 54 s : Freezing Arrow, Pierce Armor, Freezing Trap), qui coïncident avec le cycle de postures **hypothèse**.
Fenêtre dangereuse : 62–110 s (Freezing Trap + Serrated Barb à 71,0 s et 91,6 s + Multi-Shot), puis après Enrage, où Serrated Barb se répète toutes les 20,7 s.

**Placement par rôle et consignes**
- Tanks : devant, 4,0 m (62 % du temps devant), 2 tanks en alternance sur Pierce Armor (debuff 15,0 s, 24,3 s entre deux casts : swap à chaque cast **hypothèse**).
- DPS mêlée : derrière, 0–8 m (148 dégâts/s mesurés sur 6 024 s-joueur, la zone la moins chère de la mêlée) ; devant 0–8 m est le pire coût (430/s, Burning Blade). Burning Blade touche des joueurs à 4,1 m du boss : à tenir dans la posture feu, la mêlée est exposée dans le dos ou sur le flanc selon l'orientation **hypothèse**.
- DPS distance et soigneurs : places habituelles devant à environ 20–22 m ; zone la moins chère : gauche 15–25 m (139 dégâts/s sur 1 780 s-joueur contre 144/s devant). Écart faible : tous les emplacements à 15 m et plus coûtent 130 à 177 dégâts/s.
- Serrated Barb : 6 joueurs par cast, quelle que soit la position (touchés à 10,9 m du boss, les autres à 10,3 m) : pas de placement ; les 6 reçoivent environ 8 700 sur 15 s, donc soins dédiés.
- Multi-Shot : vise les éloignés (15,1 m contre 9,4 m) ; les voisins de la cible à moins de 7,5 m sont touchés : les distance restent à plus de 8 m l'un de l'autre ; **hypothèse** (73 casts mesurés).
- Freezing Arrow : tenir 7 m d'écart avec le joueur visé (non touchés à 6,0 m ou plus, 59 casts).
- Freezing Trap : coup de déclenchement 1 933 sur 1 joueur (touchés à 0,8 m du centre), puis 169 par tick ; contourner les pièges (5,5 par combat à partir de 62 s) ; Howling Wind arrive à 59,9 s juste avant : **hypothèse** poussée qui envoie des joueurs dans les pièges (aucune donnée de position des joueurs poussés).

**Assignations**
- Dispels : très peu utilisés (Cleanse 6 casts sur 10 combats : Rapid Poison 2, Foul Disease 2, Freezing Trap 1), aucun sur Serrated Barb ; pas d'assignation chiffrée. Serrated Barb dure 15,0 s (mesuré sur 417 debuffs) et n'est pas retiré avant son expiration.
- Interruptions : Multi-Shot 59 begincast pour 116 casts et Serrated Barb 79 pour 79 : rien d'interrompu observable (339 Earth Shock lancés, aucun lien mesuré avec un begincast). **Hypothèse** : pas d'interruption.
- Défensifs : raid et soigneurs sur Serrated Barb (11,5 s, 31,6 s puis 20,7 s ; 8 700 par joueur sur 6 joueurs) ; les 6 joueurs ciblés prévoient un défensif personnel ; tank sur Pierce Armor et Chilling Blade (2 tanks en alternance) ; raid après Enrage.
