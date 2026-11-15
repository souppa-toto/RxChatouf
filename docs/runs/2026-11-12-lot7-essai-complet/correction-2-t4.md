# Brief Codex — Lot 7A, tâche 4, correction 2 : trémie rattachée à sa cage (C#)

Tu es Codex, exécuté dans le cadre du workflow : Claude a écrit ce brief et vérifiera. Aucun skill à charger. **Ne lance pas Python.** Claude exécutera les six compilations, les tests console et les tests Python.

## Contexte

Tâche 4 commitée (`c7d52c1`). Revue limitée : `docs/runs/2026-11-12-lot7-essai-complet/revue-t4-codex.md` (constat 1, haut). Dans `ContoursSols.Tremies` (`src/revit_addin/Chatouf.Revit.Core/ContoursSols.cs`, lignes 123-130), la face qui contient le repère d'une cage est retenue comme trémie dès qu'un de ses bords appartient à **n'importe quelle** cage. Une cage ouverte voisine d'une cage fermée contre la façade (D-063) fait alors de presque toute la dalle une trémie, sans `SOL-CAGE`.

## Objectif

Une face n'est retenue comme trémie d'une cage de la fiche que si elle correspond à **cette** cage :

1. Tous les sommets de la face sont dans le contour de la cage de la fiche, ou à moins d'une tolérance de ce contour (tolérance = plus grande épaisseur des voiles bordant la face + 0,05 m) ;
2. et l'aire de la face ne dépasse pas l'aire du contour de la cage de la fiche (même tolérance appliquée au périmètre, ou marge équivalente explicite et commentée) ;
3. et au moins un de ses bords est un voile de cage (règle actuelle conservée).

Sinon : constat `SOL-CAGE` à vérifier pour cette cage, aucune trémie. Le cas sans `cagesFiche` (repères tirés des anneaux de voiles de cage seuls) reste inchangé. Choisis la mise en œuvre la plus simple qui respecte ces trois conditions ; commente la tolérance.

## Fichiers

Modifier : `src/revit_addin/Chatouf.Revit.Core/ContoursSols.cs`, `tests/revit_addin/Chatouf.Revit.Tests/Lot7Sols.cs` (et `Program.cs` seulement si l'enregistrement des tests l'exige). Rien d'autre. Ne rien commiter. Aucune valeur du bâtiment A.

## Tests (sans Revit, valeurs synthétiques)

1. **Contre-exemple de la revue** : enveloppe 12 × 8 m, épaisseurs 0,24 m ; cage B fermée contre la façade entre (0,1) et (2,3) ; cage A intérieure entre (6,3) et (8,5) avec une ouverture d'1 m sur son côté gauche. Attendu : une seule trémie (B), `SOL-CAGE` pour A, surface de dalle proche de l'aire attendue (enveloppe au nu intérieur moins la trémie B), en aucun cas une dalle presque vide.
2. Les tests existants (dont `cage fermée par une façade (D-063)`) passent toujours.
3. Cage dont le contour de fiche est nettement plus petit que la face fermée trouvée : `SOL-CAGE`, aucune trémie.

## Critères d'acceptation

1. Les 158 contrôles console existants et les nouveaux passent.
2. Six compilations sans avertissement.
3. Aucune trémie retenue pour une face qui ne correspond pas au contour de sa cage.

Ne lis pas et n'affiche pas `.env`. Termine par un résumé, les modifications, les résultats de tests et les problèmes rencontrés.
