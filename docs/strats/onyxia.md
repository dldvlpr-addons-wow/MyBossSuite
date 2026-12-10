# Onyxia — strat WoW Forever

Source : 10 kills WCL Forever encounter 251084, date 2026-12-10. 0 wipe, 40 joueurs par log, durée médiane 539 s (414 à 596 s).
Méthode : `docs/ANALYSE-STRATS.md` sections 2 et 3. Chaque chiffre vient de `rapport.json` ou d'un calcul sur `evenements.jsonl` ; ce qui n'a pas de chiffre est marqué **hypothèse**. Aucun nom de joueur cité.

## Onyxia (raid 40)

**PV max** (mesurés sur 20 combats) : Onyxia 6 044 247 · Onyxian Lair Guard 472 079 · Onyxian Whelp 33 044 à 34 399.

### En bref
- Tout le raid, au sol (phases 1 et 3) : restez sur le flanc du boss, ni devant ni derrière ; Flame Breath et Cleave touchent le cône avant, Tail Sweep l'arrière, et un joueur non-tank touché par Flame Breath meurt presque toujours.
- Tout le raid, au pull : personne devant le boss à part le tank, Cleave et Flame Breath ont tué 9 joueurs dans les 25 premières secondes.
- Tout le raid, après chaque Bellowing Roar (peur, toutes les 19 à 23 s en phase 3) : méfiance, le boss se retourne et un Flame Breath ou un Tail Sweep suit dans les 8 s. Soigneurs, remontez les vies juste avant le Roar : Lava Eruption suit 1 s après.
- Tout le raid, en phase 2 (Fireball dès 2 min 40 environ) : restez à 10 m les uns des autres, le splash touche tout joueur à 8 m de la cible. Soigneurs, c'est la phase la plus coûteuse.
- Tout le raid pendant Deep Breath : restez bien étalés, les souffles qui n'ont touché personne avaient un raid étalé (hypothèse) ; un souffle touché tue.
- DPS : ne tirez pas les whelps avant le passage en phase 2 (hypothèse), le raid a subi 68 % de dégâts en plus quand ils étaient engagés tôt.

### Résumé

- **Ce qui tue** : 127 morts sur 10 kills. Flame Breath 39, Fireball 24, Deep Breath 14, Melee 11, Lava Eruption 11, Cleave 9, Blast Nova 2, Ignite Weapon 2, sans source 15 (mort suivant une mort de masse, probablement re-mort après résurrection : **hypothèse**). 126 morts sur 127 sont des non-tanks ; le tank meurt une fois (Melee).
- **Ce qui fait wiper** : rien, aucun wipe dans les données. Le risque réel est la mort de masse : un Flame Breath a tué jusqu'à 18 joueurs d'un coup (12 morts et 17 touchés sur un premier lot de 10 kills, 18 morts sur un second), un Deep Breath en a touché 17.
- **Meilleur kill (414 s, 8 morts)** : la phase aérienne dure 98 s contre 181 s en médiane (146 à 227 s sur les 9 autres), sans mort avant le sol. Pas de Lair Guard, 0 whelp avant 125 s, Deep Breath sans touché.

### Phases (vie du boss mesurée sur ses événements positionnés)

| Phase | Début | Fin | Durée médiane (min-max) |
|---|---|---|---|
| P1 sol | pull | Fireball, 1er cast à 159 s [138-188], boss à ~58 % de vie ; 66 % franchi à ~138 s [115-154] | ~150 s |
| P2 air | 1er Fireball | dernier Fireball à 337 s [241-396], boss à 38-40 % | 181 s (98-227) |
| P3 sol | dernier Fireball | mort du boss | 184 s (147-244) |

Dégâts subis par le raid (médiane des 10 logs, whelps compris) : P1 183k (~1,2k/s), P2 444k (~2,5k/s), P3 393k (~2,1k/s). La P2 est la phase la plus coûteuse en soins.

### Timeline (premier cast médian [min-max], cadence médiane)

| Sort | Phase | 1er cast | Cadence | Remarque |
|---|---|---|---|---|
| Cleave | P1, P3 | 5,8 s [4,0-8,3] | 9,2 s | 23 casts/log ; absent en P2 |
| Flame Breath | P1, P3 | 16,8 s [13,7-25,9] | 18,2 s | 4116 par coup (rapport), médiane mesurée 5,7k ; absent en P2 |
| Wing Buffet | P1 seul | 19,0 s [15,6-21,3] | 24,3 s | 5 casts/log, dernier à ~118 s |
| Tail Sweep | P1, P3 | 19,8 s [16,6-21,9] | 19,4 s | 603 par coup |
| Fireball | P2 | 159,3 s [137,8-188,4] | 3,0 s | 45 casts/log, incantation 3 s |
| Ignite Weapon (Lair Guard) | P2 | 158,6 s [145-178] | 23,1 s | 3 logs sur 10 |
| Blast Nova (Lair Guard) | P2 | 181,1 s [168-201] | 41,2 s | 3 logs sur 10, incantation 5 s |
| Deep Breath (+ Heated Ground) | P2 | 229,9 s [161-272] | ~20,6 s | 6 logs sur 10, 1 à 3 casts |
| Bellowing Roar | P3 | 344,9 s [247,5-404,6] | 19,4-23,1 s | 7,5 casts/log |
| Knock Away | P3 | 373,1 s [276-442] | 31,6 s | 5 casts/log, 1,2 touché par cast |

Fenêtres dangereuses : (1) le passage P1 vers P2, 120 à 165 s : vague de whelps (4 à 12) et premier Fireball ; (2) toute la P2 : Fireball toutes les 3 s plus whelps (vagues vers 220-265 s et 290-350 s, 17 à 35 whelps vus en P2) ; (3) chaque Bellowing Roar en P3 (toutes les 19 à 23 s) : un Flame Breath ou un Tail Sweep tombe dans les 8 s suivantes.

### Placement par rôle (meilleur kill, une mesure par seconde)

| Rôle | Distance médiane au centre du boss | Flanc |
|---|---|---|
| Tanks (3) | 20,0 | 65 % |
| DPS mêlée (6) | 14,1 | 71 % |
| Soigneurs (10) | 37,9 | 66 % |
| DPS distance (21) | 36,8 | 64 % |

La distance est centre à centre : le tank tenu à ~18-20 correspond au contact (grosse hitbox), donc les zones « 0-8 m » du rapport sont dans le boss et ne sont pas utilisables. Unités non vérifiées sur une carte.

- **Hors du cône avant** : Cleave, Flame Breath et Wing Buffet touchent le cône avant (angle médian 0-1°, 90 % des coups à 46-50° ou moins ; 150, 70 et 55 coups mesurés, à 18 de distance). Tout ce qui n'est pas tank reste à plus de 50° de l'axe du boss. Hors tank, ces sorts ont touché 12 joueurs sur 101 pour Cleave en P1, 9 sur 60 pour Flame Breath en P1.
- **Hors de l'arrière** : Tail Sweep touche l'arrière (angle médian 127°, 10e centile 115°, 83 coups). La mêlée se tient sur le flanc, entre 50° et 110° du boss : **hypothèse** pour les bornes exactes (déduites des centiles ci-dessus, positions échantillonnées 6 s avant le cast).
- **Fireball (P2)** : splash, touchés à 8 m les uns des autres (278 casts), 2 joueurs par cast en médiane, 14 au maximum. Se tenir à 10 m ou plus l'un de l'autre. Cible aléatoire : 1075 coups sur non-tanks contre 44 sur tank, donc aucun placement ne l'évite.
- **Mêlée en P2** : le boss vole, la mêlée lance 0,28 coup/s sur lui contre 2,3 en P1 (6 sorts de mêlée, cumul des 10 logs). La mêlée sert à tuer les whelps et les Lair Guards : **hypothèse** pour le rôle exact, les logs ne portent pas les dégâts joueurs.
- **Tail Sweep et Roar** : après un Bellowing Roar, Tail Sweep touche 4,6 joueurs en moyenne dans les 8 s (30 casts) contre 1,4 sinon (46 casts) ; 21 casts sur 30 touchent 3 joueurs ou plus. La peur ramène des joueurs derrière le boss : **hypothèse** sur la cause.
- **Blast Nova et Ignite Weapon** (Lair Guard) : touchés à 5 et 7 m du lanceur, les autres à 37-40 m. Seuls les tanks de ces adds et la mêlée au contact les prennent ; le reste à plus de 11 m (Blast Nova) et 15 m (Ignite Weapon).

### Consignes par sort

- **Flame Breath** (non-tank : 65 coups, 39 morts, soit 60 % de mortalité par coup ; médiane 5,7k contre 5,8k sur tank, le tank ne meurt jamais). Un non-tank touché meurt presque toujours : être hors du cône, voire résistance au feu, **hypothèse** (aucune donnée de buffs). Mort de masse : 12 morts sur un cast en P3 (18 dans un log d'un second lot), 5 touchés et 4 morts à 255 s dans le meilleur kill ; dans les deux cas le boss s'est tourné après un Roar (facing -1,75 puis -3,17, ~81° en 5 s). Après Roar, un Flame Breath touche 2,6 joueurs en moyenne (27 casts, 7 avec 3 touchés ou plus) contre 1,6 sinon (54 casts, 8 avec 3 ou plus).
- **Cleave** (9 morts ; médiane 4,9k sur non-tank contre 2,8k sur tank ; 21 % des 43 coups sur non-tank tuent). Un cast à 13 s a tué 3 joueurs dans un log, un autre à 4 s en a tué 1 : au pull, personne devant. 9 morts dans les 25 premières secondes sur 4 logs (Cleave 4, Flame Breath 5) ; 0 sur le meilleur kill.
- **Fireball** (24 morts, 1075 coups sur non-tank, médiane 3,3k, soit 2 % de mortalité par coup). 12 des 31 morts précédées d'un Fireball n'ont pris qu'un seul coup dans les 8 s : joueur déjà bas, **hypothèse**. Soigneurs : 2,5k/s de dégâts de raid en P2.
- **Deep Breath** (14 morts, 5,4k médiane sur non-tank, 3,6k à 6,6k, donc létal) : 8 casts dans 6 logs, 6 touchent (2 à 17 joueurs), 2 ne touchent personne ; 11 des 14 morts sont dans 3 casts (3, 4 et 4 morts). Les 2 casts sans touché avaient un raid étalé en x (écart-type 23 à 27 contre 11 à 17 sur les casts qui touchent ; 8 mesures) : **hypothèse**, le tracé du souffle n'est pas dans les logs. Engulfing Flames suit le souffle, 0 dégât mesuré : effet inconnu.
- **Bellowing Roar** (0 dégât, debuff médian 3,5 s, max 4,0 s, 24 touchés par cast sur 40 en médiane) et **Lava Eruption** (11 morts, ~3,0k par coup) : Lava Eruption suit chaque Roar de 0,8 s (10e-90e centile 0,5-1,0 s) et touche 5 joueurs par Roar en médiane. Ce n'est pas un sol persistant (1 coup par joueur et par log en médiane). Faire monter les soins juste avant le Roar : 11 morts sur 423 coups.
- **Whelps** : vagues vers 120-165 s, 220-265 s, 290-350 s. Dans les 5 logs où des whelps sont engagés avant 90 s, les dégâts subis en P1 sont de 220k en moyenne contre 131k dans les 5 autres (+68 %). Ne pas tirer les whelps avant le passage P2 : **hypothèse** pour la cause, les logs montrent seulement l'écart.
- **Knock Away** : 1,2 touché par cast, 0 mort, 8,4k de dégâts par log : ne demande pas de consigne particulière ; effet sur l'aggro inconnu.

### Assignations

- **Tank** : un tank principal prend 70 à 100 % des coups de mêlée du boss dans tous les logs (0 à 8 changements de cible, un seul log avec 2 tanks à 70/30 %) ; un second tank de réserve suffit, aucune rotation mesurée. Pour les Lair Guards (3 logs) : 2 adds, il faut 1 tank chacun.
- **Interruptions** : 443 Earth Shock sur Onyxia (10 à 113 par log), dont 48 seulement en P2. 447 Fireballs sur 454 incantations aboutissent, donc aucune interruption mesurée n'a stoppé Fireball ; les 3 Blast Nova (5 s d'incantation) vus ont tous abouti malgré 13 Earth Shock et 1 Pummel sur les Lair Guards. Ne pas assigner d'interruption sur Fireball : **hypothèse** (le log ne dit pas si le boss est immunisé).
- **Dispels** : aucun debuff d'Onyxia dispel dans les données (1 Abolish Poison seul, sans lien établi). Pas d'assignation.
- **Défensifs** : 302 Power Word: Shield, 26 Divine Shield, 13 Shield Wall, 9 Last Stand, 7 Lay on Hands, 48 Innervate dans les 10 logs. Comme Flame Breath et Deep Breath tuent en un coup un non-tank, un bouclier ne sert que s'il est posé avant le cast : **hypothèse**.
- **Peur** : Tremor Totem 179 casts, Fear Ward 38, Berserker Rage 350, Will of the Forsaken 83. Aucun lien mesuré avec le nombre de touchés par Roar (non testé log par log) : à confirmer avant d'en faire une assignation.

### Ce que ces logs ne disent pas

- Pas de dégâts joueurs ni de vie des adds (aucun événement de dégâts émis par un joueur) : le rythme de kill des whelps et des Lair Guards n'est pas mesurable. La vitesse de la P2 est un proxy : nombre de casts de joueurs sur Onyxia par seconde (8,9 sur le meilleur kill contre 5,9 en médiane ; corrélation -0,83 avec la durée de P2, n = 10) ; corrélation +0,74 entre durée de P2 et whelps de la P2.
- Pas de buffs ni de résistances (aucun `applybuff`) : résistance au feu, Fear Ward actif, potions et nourriture sont inconnus.
- Les Lair Guards (3 logs sur 10) et Deep Breath (6 sur 10) ne se produisent pas à chaque kill : condition de déclenchement inconnue.
- Le tracé de Deep Breath et le trajet du boss en vol (quatre points repérés : environ (216,25), (186,-16), (245,-15), (188,-64)) n'ont pas été cartographiés : une carte de la salle est nécessaire pour dire où ne pas se tenir.
- Aucun wipe : les mécaniques qui font perdre un essai (enrage éventuel, timer, effet d'un tank mort) ne sont pas observées.
- Aucune phase WCL (`phaseTransitions` 0/10) : les phases ci-dessus sont déduites du premier et du dernier Fireball.
- Distances en unités de carte non vérifiées (tank à ~20 du centre du boss).
- Butin, PNJ d'événement, objets et salle : hors logs.
