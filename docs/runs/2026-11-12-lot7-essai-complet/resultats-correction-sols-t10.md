# Correction des sols — exécution Codex du 2026-11-21

Consigne : `correction-sols-t10.md` et demande explicite de l'utilisateur. Décision D-069. Claude orchestre et vérifie ; aucune revue par Codex.

- `ContoursSols.cs` : réseau des sols incluant les intérieurs, suppression des séparations exclusivement intérieures entre faces bornées avant les traitements existants, conservation des vrais bords et de leurs épaisseurs. Les anneaux intérieurs disjoints inclus dans une face sont également fusionnés. Réseau des cages conservé ; extrémités signalées filtrées dans le graphe complet.
- `ReglagesContoursSols.FacteurProlongement` : défaut 1,75, fini et ≥ 1, limite incluse appliquée à chaque voile pour les prolongements en T et mutuels. `Construire` conserve son découpage des intersections et sa remise en graphe planaire. `TraiteurLot7.cs` et `Program.cs` inchangés.
- `Lot7Sols.cs` : 14 tests ajoutés, couvrant les critères demandés, les épaisseurs de bord différentes, les intérieurs superposés aux séparations extérieures/de joint, les cycles intérieurs disjoints, les seuils après fusion, les cages et zones, les contacts avec les intérieurs et les bornes du réglage.
- Test existant « angles ouverts refermés par prolongement mutuel » : retrait refusé passé de 0,30 à 0,45 m, car 0,30 m est désormais dans la limite de 1,75 × 0,24 = 0,42 m. Test « intérieur ignoré » renommé pour décrire la fusion, sans changer son résultat attendu.

## Vérifications exécutées

SDK utilisé : `%LOCALAPPDATA%\Microsoft\dotnet\dotnet.exe`, sans installation ni restauration de dépendances (`--no-restore`).

- Compilation du projet de tests .NET 10 : 0 avertissement, 0 erreur.
- Compilation du cœur .NET 8 et .NET 10 : 0 avertissement, 0 erreur.
- Suite C# complète : **293/293 contrôles réussis, 0 échec**. Journal : `tests-csharp-sols-t10.log`. Exécution par `dotnet run --project tests/revit_addin/Chatouf.Revit.Tests --no-restore -p:OutputPath=<chemin absolu du dépôt>/sorties/verification-sols-t10`.
- `git diff --check` : réussi.

## Problèmes rencontrés et limites

`rg` absent : recherches par PowerShell. Des anciens dossiers de tests `bin/.../essais` sont inaccessibles ; les tests ont utilisé un nouveau dossier de sortie. Une première tentative de sortie relative a échoué (`GenerateDepsFile`, chemin résolu hors du dépôt) ; la relance avec chemin absolu dans le dépôt a réussi.

Python et `verifier_lot7.ps1` non exécutés, six compilations de l'add-in laissées à Claude. Aucun essai Revit ni calcul sur la fiche réelle : la surface attendue de 1 107 m² reste à vérifier par Claude. Aucun commit, aucune installation, aucun appel payant, aucun accès à `.env` ni modification du coffre-fort.
