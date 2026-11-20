# Correction 2 de la tâche 10 — cotes automatiques de l'esquisse à l'annulation d'un sol

**Ton rôle :** tu es l'exécutant. Claude orchestre déjà `/codex-workflow` et vérifiera ton travail ; ne lance pas ce workflow toi-même, ne lance pas de revue, ne délègue pas. Fais seulement la modification décrite ici.

## Constat (essai réel sur Revit 2027, 2026-11-19, 13:18)
Lis `docs/runs/2026-11-12-lot7-essai-complet/essai-t10.md` (section « S1 — 13:18 »). Après promotion du sol (`ChangeTypeId`), `annuler_lot` sur le lot de sol est refusé par la garde de `src/revit_addin/Chatouf.Revit.Addin/TraiteurLot4.cs` (lignes 255-290, D-035) : `doc.Delete` emporte 4 `LinearDimension` de catégorie « Cotes automatiques de l'esquisse », qui ne sont ni l'esquisse, ni ses `CurveElement`, ni son `SketchPlane`, ni un `Element` interne sans catégorie.

## Correction demandée
1. Avant `doc.Delete`, pour chaque sol du lot et son `Sketch`, ajoute aux identifiants autorisés les cotes **automatiques de l'esquisse** qui appartiennent à cette esquisse, et seulement elles. Une cote est autorisée si toutes ces conditions sont vraies :
   - c'est une `Dimension` (toute sous-classe) ;
   - sa catégorie est la catégorie intégrée des cotes automatiques d'esquisse (trouve le nom exact de `BuiltInCategory` dans la documentation de l'API Revit 2027 disponible sur le poste, par exemple `RevitAPI.xml` du dossier d'installation de Revit 2027, ou dans les références du projet ; ne devine pas : si tu ne trouves pas le nom, compare `Category.BuiltInCategory` à la valeur trouvée par une autre voie vérifiable et explique-la) ;
   - chacune de ses références (`Dimension.References`, `Reference.ElementId`) vise un identifiant déjà autorisé pour ce sol (sol, esquisse, `CurveElement` ou `SketchPlane` de l'esquisse).
   Trouve ces cotes parmi `sketch.GetDependentElements(null)` et, si elles n'y figurent pas, parmi les `Dimension` du document filtrées par la catégorie ; le critère des références reste obligatoire.
2. Toute autre cote (cote placée par l'utilisateur, ou cote dont une référence vise autre chose) reste hors lot : refus inchangé.
3. Mets la décision dans une fonction pure de `Chatouf.Revit.Core` (`ValidationLot`), par exemple `CoteEsquisseAutorisee(bool lotEstSol, bool estCote, bool categorieCoteAutoEsquisse, IReadOnlyCollection<long> references, IReadOnlySet<long> autorises)`. Teste-la dans `tests/revit_addin/Chatouf.Revit.Tests/Lot4.cs`, à côté du test de `DependantInterneSol` : cote auto dont toutes les références sont autorisées → oui ; une référence hors esquisse → non ; aucune référence → non ; catégorie différente → non ; pas une cote → non ; lot de voiles → non.
4. Mets à jour `src/revit_addin/README.md` (annulation d'un sol : cotes automatiques de son esquisse acceptées).

## Contraintes
- Ne touche à rien d'autre (ni `TraiteurLot7.cs`, ni `ContoursSols.cs`, ni Python, ni PowerShell, ni `STATUS.md`, ni `docs/decisions.md`).
- Aucune valeur propre au projet dans le code.
- Aucun commit, aucune installation, n'ouvre pas Revit.
- Python est refusé dans ton bac à sable. Compile si tu le peux (SDK .NET dans `%LOCALAPPDATA%\Microsoft\dotnet`) ; sinon, dis-le. Claude lancera `tests/revit_addin/verifier_lot7.ps1`.

Ne lis pas et n'affiche pas `.env`. Termine par un résumé, les modifications, les résultats de tests et les problèmes rencontrés.
