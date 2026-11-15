# Correction 2b — tâche 4 : assertion du test « cage ouverte voisine »

Tu es Codex ; Claude vérifiera. **Ne lance pas Python.** Ne modifie que `tests/revit_addin/Chatouf.Revit.Tests/Lot7Sols.cs`. Ne touche pas à `ContoursSols.cs` : son comportement est correct.

## Constat de Claude

`verifier_lot5.ps1` : le test `sols : cage ouverte voisine d'une cage fermée par façade` échoue (`Une seule trémie attendue (B)`). Rejeu hors dépôt du même cas : un seul sol, **0 trémie**, surface 88,16 m², contour `(0.12,0.12) (11.88,0.12) (11.88,7.88) (0.12,7.88) (0.12,2.88) (1.88,2.88) (1.88,1.12) (0.12,1.12)`, un seul `SOL-CAGE` (objet `A`), extrémités libres `a3` et `a4`. Une cage fermée contre la façade n'est pas une boucle intérieure : elle entaille le contour de la dalle (D-063). Le test se trompait d'attente.

## À faire

Dans ce test seulement, remplacer les attentes sur la trémie par :
- un seul sol, aucune trémie ;
- surface 11,76 × 7,76 − 1,76 × 1,76 (inchangé) ;
- le contour du sol ne contient aucun point strictement à l'intérieur de B au nu intérieur (par exemple : le point (1, 2) n'est pas dans le contour) ;
- un seul `SOL-CAGE`, objet `A`, classé à vérifier (inchangé).

Ne lis pas et n'affiche pas `.env`. Termine par un résumé, les modifications, les résultats de tests et les problèmes rencontrés.
