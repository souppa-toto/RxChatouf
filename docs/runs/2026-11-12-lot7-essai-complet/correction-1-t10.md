# Correction 1 de la tâche 10 — suppression des types AI_ dans promouvoir_types

**Ton rôle :** tu es l'exécutant. Claude orchestre déjà `/codex-workflow` et vérifiera ton travail ; ne lance pas ce workflow toi-même, ne lance pas de revue, ne délègue pas. Fais seulement la modification décrite ici.

## Constat (essai réel sur Revit 2027, 2026-11-19)
Lis `docs/runs/2026-11-12-lot7-essai-complet/essai-t10.md`. Dans `src/revit_addin/Chatouf.Revit.Addin/TraiteurLot7.cs` (`Promouvoir`, lignes 217-247), `doc.Delete(typeId)` sur le type de sol `AI_EC_DALLE_BA_20`, sans occurrence, renvoie plus d'un identifiant. La garde lève alors `InvalidOperationException` et annule **toute** la promotion : aucun élément promu. Le type de voile passe.

## Correction demandée
1. Supprime chaque type candidat sans occurrence dans sa propre `SubTransaction`, à l'intérieur de la transaction existante.
2. Si `doc.Delete` renvoie exactement ce seul identifiant : valide la sous-transaction, type ajouté à `types_supprimes` (comportement actuel).
3. Sinon : **annule seulement la sous-transaction** (le type et ses dépendants restent intacts), ajoute le nom à `types_conserves`, et note dans la réponse un nouveau champ `types_dependants` : liste d'objets `{ type, dependants: [{ id, classe, categorie }] }` décrivant les identifiants supplémentaires (classe .NET de l'élément et nom de catégorie, ou chaîne vide si absente ; lus **avant** l'annulation). La promotion des éléments continue et la transaction principale est validée.
4. Une exception levée par `doc.Delete` lui-même : même traitement que le point 3 (sous-transaction annulée, type conservé, motif noté), sans interrompre la promotion.
5. Écris dans le journal de l'add-in une ligne par type conservé avec ses dépendants.
6. Mets la décision « supprimer ou conserver » dans une fonction pure de `Chatouf.Revit.Core` (`TypesAi`), par exemple `DeciderSuppression(long typeId, IReadOnlyCollection<long> effaces)` qui renvoie supprimer/conserver et la liste des dépendants (identifiants hors `typeId`). Teste-la dans `tests/revit_addin/Chatouf.Revit.Tests/Lot7Types.cs` (déclaré dans `Program.cs` s'il faut) : seul identifiant → supprimer ; identifiant plus d'autres → conserver avec les autres ; liste vide ou sans `typeId` → conserver.
7. Mets à jour `src/revit_addin/README.md` (réponse de `promouvoir_types` : `types_dependants`, type conservé au lieu d'un échec).

## Contraintes
- Ne touche à rien d'autre : ni `ContoursSols.cs`, ni Python, ni scripts PowerShell, ni `STATUS.md`, ni `docs/decisions.md`.
- Aucune valeur propre au projet dans le code.
- Aucun commit, aucune installation, n'ouvre pas Revit.
- Python est refusé dans ton bac à sable. Compile si tu le peux ; sinon, dis-le. Claude lancera `tests/revit_addin/verifier_lot7.ps1`.

Ne lis pas et n'affiche pas `.env`. Termine par un résumé, les modifications, les résultats de tests et les problèmes rencontrés.
