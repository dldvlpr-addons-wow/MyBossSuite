# Analyse de strats depuis WarcraftLogs

Deux temps : la commande Python récupère et prépare les données, Claude les
lit boss par boss et en tire une strat.

## 1. Récupérer le raid (dans le terminal de Claude Code, préfixe `!`)

```
! python3 tools/wcl-ingest/wcl_report.py --site <hôte du rapport> --report <CODE> --positions --bundle reports/<CODE>
```

- `<hôte du rapport>` : le domaine de l'URL du rapport (ex.
  `classic.warcraftlogs.com`). `<CODE>` : la partie après `/reports/`.
- `--report <CODE>` sans numéro : tous les boss du rapport, kills **et** wipes.
  Garder les wipes : c'est la comparaison kill / wipe qui montre les sorts à
  éviter. Plusieurs soirs : répéter `--report`.
- `--positions` : placement des joueurs. Plus de requêtes (casts des joueurs),
  donc plus de points d'API ; tout est mis en cache, la relance est gratuite.
- Lot supplémentaire d'un boss déjà analysé : `--encounter <id> --exclude CODE:FIGHT`
  (répétable, les combats déjà lus) avec `--positions-lite`. Ce mode garde les
  positions mais pas les casts des joueurs (deux tiers des événements, donc des
  points) : timeline, morts et dégâts restent justes, le placement n'est pas
  mesuré et le rapport le dit. `--max-points N` refuse de lancer si N points
  sont déjà dépensés dans l'heure (code de sortie 3).
- Sortie dans `reports/<CODE>/` (non versionné, il contient des noms de
  joueurs) :
  - `rapport.md` : lisible, une section par boss ;
  - `rapport.json` : les mêmes chiffres, complets ;
  - `evenements.jsonl` : chaque événement normalisé (temps depuis le pull,
    phase, sort, source, cible, montant, position, % de vie).

Ensuite, demander à Claude : « analyse reports/<CODE> ».

## 2. Méthode d'analyse (ce que Claude fait, boss par boss)

Lire `rapport.json` d'abord, puis interroger `evenements.jsonl` par script
pour vérifier chaque hypothèse avant de l'écrire.

1. **Combats.** Kills et wipes, durée, morts, dégâts subis, meilleur kill
   (le plus court, puis le moins de morts). Ce qui distingue le meilleur kill
   des autres : morts, sorts subis, durée des phases.
2. **Chronologie.** Pour chaque sort du boss : premier cast (médiane, min,
   max), cadence, phases. En tirer la timeline du combat et les fenêtres
   dangereuses (plusieurs sorts qui se chevauchent).
3. **Ce que fait chaque sort.**
   - Joueurs touchés par cast : 1 = ciblé (tank ou aléatoire), tout le raid =
     dégât de raid inévitable, entre les deux = zone ou ciblage multiple.
   - Part de ticks élevée : DoT ou zone au sol.
   - Debuffs posés : mécanique à dispel ou à gérer.
4. **Évitable ou non.** `coups/wipe` nettement au-dessus de `coups/kill`, ou
   des morts causées : sort à éviter, la strat doit dire comment.
5. **Placement** (avec `--positions`).
   - `dist. boss touches` bien sous `dist. boss autres` : sort à portée du
     boss (souffle, cleave, explosion) : s'en éloigner, ou seul le tank devant.
   - Touchés loin et autres près : sort qui vise les joueurs éloignés.
   - `ecart entre touches` faible : les touchés étaient groupés, donc sort qui
     se partage ou rebondit : s'écarter (ou se grouper exprès s'il se partage,
     à confirmer par les dégâts par joueur).
   - `mesures placement` : nombre de positions derrière ces médianes. Sous
     une dizaine, la consigne de placement reste une **hypothèse**.
   - Mesure : lanceur et joueurs non touchés au premier coup du cast, chaque
     touché à l'instant de son coup ; un add est situé par son instance.
   - Vérifier sur le meilleur kill : où étaient les joueurs (`x`, `y` dans
     `evenements.jsonl`) au moment des casts dangereux.
   - **Placement du raid** (section du rapport, meilleur kill, sinon le plus
     long combat) : une mesure par seconde, dans le repère du boss.
     - Rôles déduits des événements : tank = au moins 15 % des coups de mêlée
       ennemis ; soigneur = la moitié de ses sorts ou plus sur un autre
       joueur ; le reste est DPS, mêlée jusqu'à la distance du tank principal
       + 5 m (entre 10 et 15 m), distance au-delà. Sans `--positions`, les
       casts des joueurs manquent : hors tanks, rôle `unknown`.
     - Repère : l'ennemi au nom du combat ; sans lui (conseil, boss qui ne
       lance rien), l'ennemi le plus positionné, marqué « supposé » : un add
       peut alors servir de repère, à vérifier.
     - Avant du boss : direction du tank du moment (dernière cible de sa
       mêlée), sinon son orientation
       (`facing`, avant = (cos f, -sin f), vérifié sur un vrai rapport).
     - Par rôle : distance médiane, part du temps devant (< 60°), sur le flanc,
       derrière (> 120°). Carte texte : `B` le boss, avant vers le haut,
       `T`/`H`/`M`/`D` à la position médiane de chaque joueur.
     - Colonne `touches par role` : qui prend chaque sort (tank, soin, dps).
     - **Placement conseillé** (tous les combats du boss) : zones autour du
       boss (0-8, 8-15, 15-25, 25-35, 35 m et + × devant, gauche, droite,
       derrière). Risque d'une zone = dégâts ennemis reçus par seconde passée
       dedans ; la mêlée du boss sur son tank n'y entre pas, ni les sorts qui
       visent les plus éloignés (consigne de rotation à part).
       - Mesure seulement quand la position du boss est connue (5 s après
         chacun de ses événements) : les dégâts/s classent les zones, ce ne
         sont pas des taux du combat.
       - Risque prudent : tiré vers le taux moyen des zones candidates tant
         que la zone est peu mesurée (a priori de 300 s-joueur).
       - Par rôle, la zone mesurée (60 s-joueur au moins) la moins chère,
         jamais devant le boss hors tank ; la mêlée reste dans sa bande de
         portée habituelle. La place habituelle est gardée si elle est à moins
         de 20 % (ou 10 dégâts/s) de la meilleure.
       - Consignes : sort qui vise les éloignés (rotation), sort qui touche
         près du lanceur (hors de sa portée), éclaboussure (écart à tenir :
         90e centile de la distance entre touchés + 2 m), dégât partagé (coup
         plus faible quand plus de joueurs sont touchés, total du cast constant :
         se grouper ; un rebond dégressif, dont le total grossit, reste une
         consigne d'écart). Le lanceur est nommé quand ce n'est pas le boss.
       - Une zone où personne ne s'est tenu n'est jamais conseillée : ajouter
         des soirs élargit ce que l'outil peut juger.
     - Limite : sans phases WCL, la médiane couvre tout le combat ; un boss
       qui change de position ou de forme (Illidan) se lit dans
       `evenements.jsonl`, par tranche de temps.
6. **Morts.** Par sort et par phase : la cause la plus fréquente est la
   priorité de la strat.

## 3. Ce que Claude rend, par boss

Le rapport ouvre chaque boss par une section **Strat (deduite des logs)**, au
format des guides Icy Veins et Wowhead, a reprendre et completer :

- resume : combats, sorts qui tuent, sort qui fait le plus de degats, et ce
  qu'un log ne dit pas (resistances, objets et PNJ d'evenement, salle, butin) ;
- par role : zone conseillee, sorts qui visent les tanks, degats de raid pour
  les soigneurs ;
- sorts par phase, une ligne chacun (mecaniques sans degat comprises : debuff
  pose ou coup a 0, comme Shear ou Fear) : badges `tank` (70 % des coups sur
  les tanks), `raid` (60 % du raid touche par un meme cast, en mediane : une
  trainee de feu qui touche les joueurs l'un apres l'autre n'en est pas),
  `evitable` (coups/wipe > 1,5 x coups/kill), `mortel` (au moins une mort) ;
  degats par coup, joueurs touches par combat ou le sort frappe, debuffs,
  premier cast et cadence ; « s'arrete vers X % » pour un sort repete qui
  cesse bien avant la fin (plus rien apres 30 s et 1,5 recharge ; les kills
  font foi devant les wipes ; rien sous 8 %) ; parade tiree des consignes de
  placement. Deux sorts du meme nom portent leur id.
- phases : la vie du boss vient de ses evenements positionnes, donc de
  `--positions` ; sans elles, tout reste « des le pull ». Sur un repere
  suppose (conseil, Reliquaire), pas de phase : la vie serait celle d'un add.
  Un sort caste dont le premier usage est tardif (30 s au moins et plus d'une
  recharge et demie) ouvre une phase a la vie du boss a cet instant ; deux
  seuils a moins de 8 % fusionnent. Un effet sans cast (zone au sol, mele
  d'un add) n'en ouvre pas : il va dans la derniere phase ouverte a sa vie
  d'apparition. Une famille de sorts du meme prefixe (« Prismatic Aura: Fire »,
  « ...: Frost ») est une rotation : seul son premier membre peut ouvrir une
  phase. La recharge qui sert a dire qu'un sort s'arrete se mesure sur ses
  casts (sinon ses debuts d'incantation, sinon ses coups). Un sort rare
  ou en rotation peut ouvrir une fausse phase : a confirmer. Une alternance a
  heure fixe (Illidan P3/P4) ne se voit pas.
- sort a cible lointaine qui touche aussi les voisins de sa cible : rayon
  mesure autour du touche le plus central (Air Burst : 14 m, 13 yards selon
  les guides), ecart = rayon + 2 m ; au-dela de 20 m, ou si la plupart des
  casts ne touchent que leur cible, pas de rayon.

Puis Claude rend :

- Résumé en trois lignes : ce qui tue, ce qui fait wiper, ce que fait le
  meilleur kill de différent.
- Timeline : temps des sorts dangereux (pull et phases), avec la dispersion.
- Placement : tank, mêlée, distance, soigneurs ; consignes par sort.
- Assignations : interruptions, dispels, défensifs, aux moments mesurés.
- Pour chaque consigne, le chiffre qui la fonde. Ce qui est déduit sans
  chiffre est marqué **hypothèse**.

## Limites

- Les données ne disent que ce qui s'est passé dans **ces** logs : une
  mécanique jamais déclenchée n'y figure pas.
- Unité des positions : centièmes d'unité de carte ramenés en unités, environ
  des mètres. Non vérifié sur une carte de raid.
- Les positions dépendent du journal de combat avancé. Si le log ne les porte
  pas, les colonnes de placement restent à `-`.
- Les sites Classic de WarcraftLogs n'ont pas été vérifiés pour `kill`,
  `encounterID` et les morts. Un champ absent se voit dans le rapport : pas de
  meilleur kill, ou aucune mort.
