# Scripts WoW Forever (Onyxia, Hyjal Summit, Barrow Deeps)

Ils se lancent depuis n'importe quel dossier : chaque script se place à la racine du dépôt.
Les identifiants WarcraftLogs sont lus dans `.env`, comme pour `wcl_report.py`.
Les sorties vont dans `reports/` et `.wcl-cache/`, deux dossiers non versionnés.

| Script | Rôle | Réseau |
|---|---|---|
| `recuperer_lot_suivant.sh` | Télécharge 10 nouveaux kills classés par boss (`LIMIT`), sans aucun combat déjà analysé. Sortie dans `<id>-lotN/`. | oui |
| `chercher_boss_sans_classement.py <zone> <id>...` | Cherche, dans les raids déjà connus, les kills non classés et les wipes avancés. Écrit `boss-<id>.txt`. | oui |
| `recuperer_boss_sans_classement.sh <zone> <id>...` | Télécharge les combats listés dans `boss-<id>.txt`. | oui |
| `recuperer_complet.sh [zone...]` | Retélécharge en mode complet (`--positions`) les lots 2 et suivants, récupérés en mode allégé. On obtient ainsi les casts des joueurs : dispels, interruptions, défensifs, placement par rôle. Les listes de combats sont dans `combats/`. | oui |
| `generer_data_addon.sh` | Régénère la data BossTimer des 19 boss depuis `reports/`, hors ligne. Avec `ONLINE=1`, il récupère les combats absents du cache. | `ONLINE=1` seulement |
| `extraire_plans.py <racine> <sortie.json>` | Génère `docs/plans/data.json` à partir de `reports/` et `docs/strats/`. | non |

Budget de l'API : 3 600 points par heure. Les scripts s'arrêtent avant `MAX_POINTS` avec le code 3 : relancez-les plus tard, le cache garde ce qui a déjà été lu.

Sur un poste neuf, sans `reports/` : `recuperer_complet.sh` ne retélécharge que les lots 2 et suivants. Le lot 1 de chaque boss (`<id>/`) se relance à partir des listes `combats/<zone>-<id>.txt`, avec `wcl_report.py --report CODE:FIGHT ... --positions --bundle reports/forever-<zone>/<id>`.
