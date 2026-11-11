# Brief Codex — Lot 5A, tâches 3, 4 et 5 : outils et scripts

## Objectif

Exécuter les **tâches 3, 4 et 5** du plan `docs/runs/2026-11-10-lot5-controles/plan-implementation.md`. Lis ce plan en entier : « Contraintes globales », « Points de revue », « Structure des fichiers » et les trois tâches font foi. Les tâches 1 et 2 sont faites et acceptées (`ControleLot.cs`, `TraceLot.Demande`, `DepotLots.Lister()`, garde `ESSAI_LOT5`, 106 contrôles sur 106) : ne les refais pas. Décision : D-038.

- Tâche 3 : outil `controler_lot` (`CatalogueLot5.cs`, `TraiteurLot5.cs`, `TraiteurEssai.cs`, `Outils.EstLot5`, branchement dans `ApplicationChatouf.cs`).
- Tâche 4 : outil `creer_vue_controle`.
- Tâche 5 : `poste_lot5.ps1`, `test_poste_lot5.ps1`, `verifier_lot5.ps1`, `verifier_coffre.ps1`.

Ne fais pas les tâches 6 et 7 (coffre et essai : Claude et l'utilisateur).

## Précisions qui complètent le plan

1. **Durée de vie de la demande.** Dans `TraiteurLot4.Creer`, enregistre `demande.Clone()` dans la trace : un `JsonElement` ne doit pas survivre au `JsonDocument` de la requête.
2. **Relecture de la demande.** `controler_lot` relit `trace.Demande` avec `ValidationLot.Voile` ou `ValidationLot.Sol`, selon la présence de la clé `voiles` ou `sols`. Une demande illisible est un refus clair, pas une exception.
3. **Type actuel de l'élément.** `CouchesDuType` se lit sur le type **actuel** de l'élément (`WallType` ou `FloorType`, `GetCompoundStructure()?.LayerCount ?? 0`), pas sur le type demandé.
4. **Lot 5 dans un fichier `ESSAI_LOT4`.** Admis : la garde accepte les deux titres.
5. **Hors lot.** Instances de `Wall` et de `Floor` seulement (`WhereElementIsNotElementType`). Les traces prises en compte sont celles dont l'état est `cree` et dont le chemin est celui du document. Tri des identifiants croissant, 50 au plus, plus le total.
6. **Coffre.** `verifier_coffre.ps1` lit les identifiants `BIM-…` dans `ControleLot.cs` par expression régulière sur les clés du dictionnaire `Regles`. Dans une fiche du coffre, l'en-tête est délimité par `---` et contient des lignes `identifiant: BIM-VOI-001` et `place: outil`. Le coffre existe : `C:\Users\sabin\Desktop\Toufik AI\Projet VSCODE\00 - WIP\Coffre BIM` (lecture seule pour toi, n'y écris rien). Résultat attendu aujourd'hui : aucun écart, 8 règles `outil`.
7. **Scripts.** Pars de `tests/revit_addin/poste/poste_lot4.ps1` et de `test_poste_lot4.ps1` comme modèles (lecture seule), sans les modifier. Windows PowerShell 5.1, UTF-8 avec BOM. Dans `poste_lot5.ps1`, le dossier de sortie par défaut est `Bureau\Resultats_Lot5`. Le scénario 1 contrôle aussi `tools/list` (voir tâche 4, étape 2).
8. **Scénario 4.** Chaque geste affiche une consigne précise, avec l'identifiant Revit de l'élément et la valeur à saisir, puis attend Entrée. Le type de l'erreur E1 est le premier type de mur à une couche, autre que `EC_VOILE_BA_20`, trouvé dans la lecture de départ ; s'il n'y en a pas, le scénario le dit et saute E1. Paramètre supplémentaire `-Geste E1|E2|E3|E4|E5|E6|T1` : n'affiche que la consigne de ce geste, sans attente, pour que Claude guide l'utilisateur un geste à la fois.
9. **Scénario 5.** Il écrit dans le rapport un tableau : geste, règle attendue, classement attendu, classement obtenu, verdict. Il se termine par ÉCHEC si un verdict est mauvais, mais contrôle d'abord tous les lots.
10. **`verifier_lot5.ps1`** ne remplace pas `verifier_lot4.ps1` et ne l'appelle pas. Paramètre `-SortieTests`, obligatoire, hors dépôt.

## Appels d'API Revit

Revit 2027 est installé sur ce PC : les DLL de `C:\Program Files\Autodesk\Revit 2027` servent à la compilation 2027, et le paquet NuGet restauré à la compilation 2026. Vérifie chaque signature dans ces références, pour les deux années, et signale dans ton compte rendu tout appel dont tu n'es pas sûr du comportement à l'exécution : `Document.GetWarnings`, `FailureMessage.GetFailingElements`, `Element.LookupParameter`, `HostObjAttributes.GetCompoundStructure`, `View3D.CreateIsometric`, `View.SetElementOverrides`, `OverrideGraphicSettings`, `FillPatternElement`.

## Critères d'acceptation

1. Les 106 contrôles existants passent, plus ceux des tâches 3 et 5.
2. Six compilations sans avertissement, sans DLL Autodesk en sortie.
3. Les six noms d'outils sont dans la DLL `Ecriture` ; aucun dans la DLL normale.
4. Aucun `Save` ni `SaveAs` ; aucune transaction hors des fichiers sous `#if ECRITURE` ; `controler_lot` n'ouvre aucune transaction.
5. `test_poste_lot5.ps1` et `verifier_lot5.ps1` réussissent ; `verifier_coffre.ps1` ne signale aucun écart.
6. `poste_lot4.ps1`, `test_poste_lot4.ps1`, `verifier_lot4.ps1`, `poste_lot3.ps1` et `DiagnosticSols.cs` sont inchangés.

## Environnement

SDK : `%LOCALAPPDATA%\Microsoft\dotnet\dotnet.exe` (10.0.403), hors du PATH ; `DOTNET_CLI_TELEMETRY_OPTOUT=1`. Le dossier `tests/revit_addin/Chatouf.Revit.Tests/bin/lot4/essais` est verrouillé par un autre compte : lance les tests avec `-p:OutputPath=<dossier temporaire hors dépôt>`, ne le supprime pas. Aucun dossier temporaire sous `tests/revit_addin/` ni dans `sorties/`. Si tu ne peux pas lancer `dotnet` ou PowerShell, dis-le clairement, sans annoncer de résultat non exécuté.

Ne commite rien, n'installe rien, ne lance pas Revit. Pas de sous-agent : tout doit être écrit avant ta fin de tâche. Ne modifie pas `STATUS.md` ni `docs/`, ni rien dans `00 - WIP\clone`. Ne lis ni ne modifie `C:\Users\sabin\Desktop\Toufik AI\Cerveau\Feriak Cerveau`.

Ne lis pas et n'affiche pas `.env`. Termine par un résumé, les modifications, les résultats de tests et les problèmes rencontrés.
