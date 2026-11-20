# Correction 3 de la tâche 10 — cotes automatiques de l'esquisse, règle par appartenance (autorisée par l'utilisateur)

**Ton rôle :** tu es l'exécutant. Claude orchestre déjà `/codex-workflow` et vérifiera ton travail ; ne lance pas ce workflow toi-même, ne lance pas de revue, ne délègue pas. Fais seulement la modification décrite ici.

## Constat
Lis `docs/runs/2026-11-12-lot7-essai-complet/essai-t10.md` (section « S1 — 13:31 »). Après ta correction 2, l'annulation du sol est toujours refusée sur les mêmes 4 `LinearDimension` « Cotes automatiques de l'esquisse ». Cause non établie : cotes non trouvées comme candidates, ou une référence hors du sol (hypothèse : les voiles voisins, le contour étant au nu intérieur), ou catégorie différente.

## Correction demandée (dans `TraiteurLot4.cs`, garde d'annulation d'un sol, et `ValidationLot`)
1. **Règle élargie.** Une cote candidate est autorisée si c'est une `Dimension`, de catégorie `OST_WeakDims`, **et** au moins une des deux conditions :
   - (a) **appartenance** : son identifiant figure dans `sketch.GetDependentElements(null)` de l'esquisse de ce sol, **ou** son `OwnerViewId`/propriétaire désigne cette esquisse (si l'API l'expose ; vérifie dans `RevitAPI.xml` de `C:\Program Files\Autodesk\Revit 2027`, ne devine pas) ;
   - (b) **références** : la règle actuelle (références non vides, toutes autorisées pour ce sol).
   Les cotes `OST_Dimensions` (placées par l'utilisateur) et toute autre catégorie restent refusées, quelles que soient leurs références.
2. **Candidates.** Garde les deux sources actuelles (dépendants de l'esquisse et cotes `OST_WeakDims` du document), et note pour chaque cote d'où elle vient.
3. **Message de refus enrichi.** Pour chaque élément hors lot qui est une `Dimension`, ajoute à sa description, relevés **avant** `doc.Delete` : `BuiltInCategory` de sa catégorie (nom de l'énumération), présence dans les dépendants de l'esquisse (oui/non), et ses références (identifiant, classe, catégorie de l'élément visé ; au plus 8). Conserve la limite de 20 éléments du message.
4. **Fonction pure.** Remplace ou complète `ValidationLot.CoteEsquisseAutorisee` pour prendre aussi `bool appartientEsquisse`. Tests dans `tests/revit_addin/Chatouf.Revit.Tests/Lot4.cs` : appartenance seule (références hors sol) → oui ; références seules → oui ; ni l'une ni l'autre → non ; catégorie différente avec appartenance → non ; pas une cote → non ; lot de voiles → non. Adapte les 6 cas existants à la nouvelle signature sans changer leur attendu.
5. Mets à jour la ligne correspondante de `src/revit_addin/README.md`.

## Contraintes
- Ne touche à rien d'autre (ni `TraiteurLot7.cs`, ni `TypesAi.cs`, ni Python, ni PowerShell, ni `STATUS.md`, ni `docs/`).
- Aucune valeur propre au projet dans le code.
- Aucun commit, aucune installation, n'ouvre pas Revit.
- Compile et lance les tests C# si tu le peux (SDK .NET dans `%LOCALAPPDATA%\Microsoft\dotnet`). Python est refusé dans ton bac à sable : Claude lancera `tests/revit_addin/verifier_lot7.ps1`.

Ne lis pas et n'affiche pas `.env`. Termine par un résumé, les modifications, les résultats de tests et les problèmes rencontrés.
