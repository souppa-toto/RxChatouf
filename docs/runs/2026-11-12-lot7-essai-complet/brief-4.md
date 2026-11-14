# Brief Codex — Lot 7A, tâche 4 : sols calculés à partir des voiles posés (C#)

Tu es Codex, exécuté dans le cadre du workflow : Claude a écrit ce brief et vérifiera. Aucun skill à charger. **Ne lance pas Python.** Claude exécutera les six compilations, les tests console et les tests Python.

## Objectif

Exécuter la **tâche 4** de `docs/runs/2026-11-12-lot7-essai-complet/plan-implementation-7a-v2.md` (section « Tâche 4 (nouvelle) »), avec les précisions ci-dessous, qui priment. Décisions : D-051 à D-061 dans `docs/decisions.md` (surtout D-051, D-053, D-055, D-060, D-061). Règle de généralité : aucune valeur du bâtiment A dans le code, les défauts, les tests ou le README. Tu pars de la tâche 3, commitée (`creer_lot`, `FicheValidee`, `TraiteurLot7`, `ControleLot.Manquants`).

## Fichiers

- Créer : `Chatouf.Revit.Core/ContoursSols.cs` ; tests dans `tests/revit_addin/Chatouf.Revit.Tests/Lot7Sols.cs`.
- Modifier : `FicheValidee.cs`, `ValidationLot.cs` (`SolLot`), `DepotLots.cs`, `ControleLot.cs` (Core) ; `TraiteurLot7.cs`, `TraiteurLot4.cs` (`PreparerSol` partagé), `TraiteurLot5.cs`, `CatalogueLot7.cs` (Addin) ; `Program.cs` des tests ; `src/revit_addin/README.md`.
- Rien d'autre. Ne rien commiter.

## Précisions (priment sur le plan)

1. **Cœur sans Revit, `ContoursSols.Calculer(segments, zones, reglages)`.** Entrée : segments `{id_fiche, debut, fin, epaisseur, classe}` en mètres, classes `exterieur`, `joint`, `cage` (les `interieur` sont ignorés) ; zones `{id, contour, decalage_m}`. Sortie : sols `{contour, tremies, surface, decalage, voiles_bord, zone}` en sens trigonométrique, trémies en sens inverse, et `extremites_libres`. Algorithme du plan : graphe planaire des axes `exterieur` + `joint`, coupure aux intersections, sommets fusionnés à la plus grande demi-épaisseur près, extrémité libre prolongée jusqu'à l'axe le plus proche si l'écart est inférieur à son épaisseur, faces bornées minimales, face écartée si aire < `aire_min_sol` (réglage, défaut 1 m²) ou largeur < 0,50 m (espace d'un joint), contour décalé vers l'intérieur de la demi-épaisseur de chaque voile (sommets = intersections des droites décalées voisines ; droites parallèles voisines : sommet sur la perpendiculaire commune).
2. **Trémies** : même calcul sur les voiles `cage` (anneau fermé), au **nu intérieur** des voiles de cage (D-053), rattachées à la face qui les contient. Une cage dont l'anneau ne ferme pas est signalée, sans trémie inventée.
3. **Zones (D-055, D-056)** : seulement pour un lot de sols dont le niveau est `niveaux.bas` de la fiche. Les bords de chaque zone entrent dans le graphe comme arêtes d'épaisseur 0 ; une face dont un point intérieur est dans une zone prend `decalage_m` de la zone (valeur absolue, pas ajoutée) ; les autres prennent `decalage_m` du sol de la fiche.
4. **Contour ouvert (D-061)** : les faces fermées donnent des sols ; chaque extrémité libre restante est listée (`id_fiche`, point) dans la réponse et dans la trace ; jamais de géométrie inventée pour fermer.
5. **Add-in, lot `sols-<…>` de `creer_lot`** : le lot doit figurer dans `sols` de la fiche (niveau, type, décalage). Refus (EF-11) tant que `voiles-essai`, `voiles-reste`, `joints`, et `cages` s'il n'est pas vide, ne sont pas chacun à l'état `cree` avec un `DernierControle` à `nb_erreur == 0`, sur le même document et la même empreinte. Segments relus **dans la maquette** par `UniqueId` depuis ces traces (axe de `LocationCurve`, épaisseur du type), pas depuis la fiche ; un voile absent ou modifié fait refuser le lot en le nommant. Un sol par face, type et décalage de la fiche ou de la zone, structurel, un `TransactionGroup` par lot, une sous-transaction par sol, refus par sol comme pour les voiles, trace complète (`Demande` = sols calculés avec contours, trémies et décalage ; `extremites_libres`). `SolLot` gagne `Decalage` (0 par défaut, appels du lot 4 inchangés) ; `PreparerSol` (rendu `internal static`) pose le décalage par rapport au niveau.
6. **Contrôle** : `controler_lot` sur une trace de sols issue d'une fiche compare chaque sol à sa demande (`ControleLot.Sol`, plus le décalage), compte les sols demandés absents (`Manquants`) et ajoute un constat `a_verifier` par extrémité libre (règle `SOL-OUVERT`). `DernierControle` écrit comme pour les voiles.

## Tests (d'abord, cœur seul, valeurs synthétiques, tolérance 1 mm)

Les cas du plan : rectangle, plan en L, plan en U, deux ailes séparées par un joint en double mur (deux sols, aucun sol dans l'espace du joint), cage intérieure (une trémie au nu intérieur), cage contre une façade, zone traversante (deux sols, décalages différents), zone ignorée pour un sol d'un autre niveau, voile intérieur ignoré, extrémité libre de 5 cm prolongée, extrémité libre de 2 m signalée avec la face fermée restante créée, épaisseurs différentes sur deux façades. Plus : EF-11 des sols (chaque lot manquant ou contrôlé avec erreur refuse ; `cages` vide n'est pas exigé), `SolLot` ancien relu, contrôle d'un sol décalé à tort.

## Critères d'acceptation

1. Les 136 contrôles console existants et les nouveaux passent ; les tests Python restent réussis.
2. Six compilations sans avertissement.
3. Aucune valeur du bâtiment A ; aucun sol créé sans les lots de voiles contrôlés sans erreur ; aucune géométrie inventée.

Ne lis pas et n'affiche pas `.env`. Termine par un résumé, les modifications, les résultats de tests et les problèmes rencontrés.
