# Évolutions — chaîne de logs WarcraftLogs

Axe : donnée fiable, parsing propre, rapports sur les boss sortis à la demande
par des commandes Python. Outils sous `tools/wcl-ingest/`, bibliothèque
standard Python seulement. Ordre de réalisation : celui de la liste (chaque
étape sert la suivante).

**État (2026-12-07)** : les 8 réalisées. Écart : l'export JSONL (2) est porté
par `wcl_report.py --jsonl` et non par un `--dump` de `wcl_ingest`. Les
fixtures (7) sont synthétiques ; une vraie réponse se fige en lançant une
commande avec `--cache-dir` vers un dossier de `tests/fixtures/`.

## 1. Cache disque des réponses GraphQL et `--offline`

- **Pourquoi** : chaque lancement refait toutes les requêtes ; `graphql()`
  (`wcl_api.py`) ne garde rien. `wcl_alerts --mode both` refait `fetch_fight`
  par mode.
- **Valeur** : un rapport terminé ne change plus. Analyse rejouable sans
  réseau, sans points d'API, résultats reproductibles.
- **Coût** : S. **Risque** : log encore en cours servi périmé ; ne pas mettre
  `fightRankings` en cache (ou lui donner une durée de vie).
- **Fichiers** : `wcl_api.py` (`graphql`), options des trois CLI, `.gitignore`.

## 2. Export normalisé des événements (`--dump`, JSONL)

- **Pourquoi** : les événements bruts ne vivent que le temps d'un combat dans
  `collect` ; seuls les agrégats survivent.
- **Valeur** : une ligne par événement (temps depuis le pull, phase, npcId
  source, spellId et nom, type, cible, montant). Base propre pour tout script
  ou pour Claude, sans retoucher le parsing.
- **Coût** : S/M. **Risque** : faible, sortie en plus ; le chemin Lua ne change
  pas.
- **Fichiers** : `wcl_ingest.py` (`collect`), `wcl_alerts.py`, module de
  normalisation commun.

## 3. `wcl_report.py` : rapport boss lisible

- **Pourquoi** : aucune commande ne dit « ce boss : sorts, cadence, cibles,
  dégâts, par phase ». Le résumé console de `wcl_ingest` n'affiche même pas
  le nom des sorts.
- **Valeur** : par sort : nom, casts par log, premier cast (médiane, min, max),
  intervalle, cibles les plus touchées, dégâts moyens, phase, dispersion.
  Sorties markdown, CSV, JSON. Lit le cache (1) ou le JSONL (2).
- **Coût** : M. **Risque** : faible (lecture seule).
- **Fichiers** : nouveau `tools/wcl-ingest/wcl_report.py`.

## 4. Rate limit : retry sur 429, points restants

- **Pourquoi** : toute `HTTPError` devient `WCLError("HTTP %s")`, sans backoff
  ni `Retry-After` ; `rateLimitData` n'est jamais demandé.
- **Valeur** : une ingestion de 20 logs ne meurt plus à mi-chemin ; points
  dépensés et restants affichés.
- **Coût** : S. **Risque** : faible, essais plafonnés.
- **Fichiers** : `wcl_api.py`.

## 5. Afficher ce qui est écarté, et les noms de sorts

- **Pourquoi** : écartés sans compte : événements à source inconnue,
  `abilityGameID` nul, sorts vus dans moins de `min_reports` logs, échec de
  `phaseTransitions` (avalé en `([], {})`). `wcl_ingest` jette
  `masterData.abilities`.
- **Valeur** : savoir si la donnée est complète ou trouée avant de lui faire
  confiance.
- **Coût** : S. **Risque** : nul.
- **Fichiers** : `wcl_ingest.py`, `wcl_api.py` (`fetch_phases`).

## 6. Validateur de la data Lua générée

- **Pourquoi** : aucun contrôle de schéma ; `tests/run.sh` ne fait que
  `loadfile`.
- **Valeur** : attrape spellId en double, phase référencée absente, timer
  négatif ou nul, champ inconnu, npcId en double entre fichiers.
- **Coût** : S/M. **Risque** : faux positifs sur la data écrite à la main ;
  démarrer en avertissement.
- **Fichiers** : nouveau `tools/wcl-ingest/validate_data.py`, `tests/run.sh`.

## 7. Fixtures WCL réelles et test golden de bout en bout

- **Pourquoi** : `tests/fixtures/` n'a aucune réponse WCL ; les tests injectent
  un faux `graphql` écrit à la main ; ni `collect` ni `main` n'est testé de
  bout en bout.
- **Valeur** : une vraie réponse figée verrouille le parsing ; un changement
  d'heuristique montre son effet exact sur le Lua produit.
- **Coût** : M, dépend de 1. **Risque** : taille des fixtures (un combat).
- **Fichiers** : `tests/fixtures/wcl/`, tests Python.

## 8. Sélection des logs moins biaisée

- **Pourquoi** : la découverte passe uniquement par
  `fightRankings(metric: speed)` puis `[:limit]`. Les kills les plus rapides
  biaisent les timers (skips, burst, phases écourtées).
- **Valeur** : médianes représentatives : échantillon au-delà du haut du
  classement, liste de rapports fournie à la main.
- **Coût** : M. **Risque** : arguments de `fightRankings` acceptés sur les
  partitions Classic à vérifier en réseau.
- **Fichiers** : `wcl_api.py` (`discover_reports`), CLI.

## Dette remboursée (2026-12-07)

- `castStart` : la duree d'incantation (begincast -> cast) est mesuree ; un
  timer `castStart` recoit `time` = fin d'incantation - duree mediane.
- Boucle de collecte : `wcl_api.iter_fights` (combat + evenements, log en
  echec signale puis saute) pour `wcl_ingest`, `wcl_alerts`, `wcl_report` ;
  test du PNJ vise : `wcl_api.matches_npc`.
- Echappement des chaines Lua : une seule definition, `lua_table.lua_string`,
  partagee par `wcl_ingest` et `bossmod_extract` (ce dernier gardait un `\r`
  supprime et aucun controle des caracteres de controle).
- `fetch_events` : plafond de 500 pages et arret si le curseur n'avance pas.
- CI : `python3 -m compileall -q tools` compile tous les outils.
- Cache : un rapport dont l'envoi date de moins de 30 min (live logging) ne
  s'ecrit pas dans le cache, ni son combat ni ses evenements.
- `read_existing` en deux exemplaires : pas un doublon. `wcl_ingest` relit une
  table Lua (parseur), `wcl_alerts` des lignes `ns.X[id] = true -- commentaire`
  dont le commentaire est une donnee que le parseur jetterait.
- Rendu Lua de `wcl_alerts` : format ligne a ligne sans chaine Lua, rien a
  partager.

## Écartées

- pandas ou SQLite : dépendance inutile, `json`/`csv` suffisent.
- Analyse en jeu : valeurs secrètes et pas de COMBAT_LOG sur Forever.
- `WoWCombatLog.txt` local : à reconsidérer une fois vérifié en jeu que
  `/combatlog` écrit un fichier sur Forever.
