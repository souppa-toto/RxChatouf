# Correction 1 — constats de la revue des tâches 5 à 9 (D-066)

Contexte : `docs/runs/2026-11-12-lot7-essai-complet/revue-t5-9.md` (sept constats confirmés). Lis-le d'abord. Corrige **uniquement** ces sept points, sans autre changement de comportement. Pour chaque point, ajoute un test qui reproduit le contre-exemple de la revue et qui échouait avant la correction. Les tests console C# vont dans les fichiers `tests/revit_addin/Chatouf.Revit.Tests/Lot7*.cs` existants, déclarés dans `Program.cs` comme les autres. Mets la logique testable dans `Chatouf.Revit.Core` dès que c'est possible. Respecte les règles de généralité de `plan-implementation-7a-v2.md` : aucune valeur propre au projet dans le code.

## 1. Promotion après retouche (haut) — `TypesAi.cs`, `TraiteurLot7.cs` (Promouvoir)
Avant `ChangeTypeId`, relis chaque élément candidat (`RelevesLot4.Lire`) et compare-le à son relevé de trace avec `ComparaisonLot.Ecarts`. Écarts non vides → l'élément n'est **pas** promu : il est ajouté aux signalés avec le motif « retouché depuis la création » et son relevé de trace reste inchangé. Seuls les éléments sans écart sont promus et voient leur relevé remplacé. Mets la décision dans une fonction de `TypesAi` (pure, testable). Test : un relevé dont le commentaire, la marque ou la position diffère → non promu, relevé d'origine conservé.

## 2. Recréation après annulation non enregistrée (haut) — `DepotLots.cs`, `TraiteurLot4.cs`, `TraiteurLot7.cs`
Ajoute `DepotLots.Archives(string idLot)`, qui lit les traces archivées de ce lot. Dans `creer_*` (lot 4) et dans `creer_lot` (lot 7), quand aucune trace active n'existe, refuse la création avec un message clair (« éléments d'un lot annulé encore présents : … ; enregistrer ou fermer sans enregistrer, puis annuler de nouveau ») si un `UniqueId` d'une trace archivée du **même document** existe encore dans le document actif. La décision va dans une fonction pure de Core qui reçoit un prédicat d'existence. Tests : `Archives` (aucune archive, plusieurs archives) ; refus quand un élément archivé existe ; acceptation quand aucun n'existe ou quand l'archive vient d'un autre document.

## 3. Nettoyage des types par nom (moyen) — `TraiteurLot7.cs`, lignes 209-224
Ne cherche plus les types par nom. Juste avant `ChangeTypeId`, note l'**identifiant** du type actuel de chaque élément promu dont le nom commence par `TypesAi.Prefixe`. Après `Regenerate`, ne considère pour suppression que ces identifiants (dédoublonnés), toujours à condition qu'il n'y ait aucune occurrence. Un type homonyme d'une autre catégorie n'est jamais touché. Si une partie de la logique peut aller dans Core, teste-la ; sinon, décris le changement dans le résumé.

## 4. Illisibles hors du dénominateur (moyen) — `tests/comparer_reference.py`
Les références illisibles restent dans le dénominateur de l'exactitude. Elles comptent comme non retrouvées, dans une liste distincte `illisibles` (pas dans `manquants`), et le rapport le dit. Test dans `tests/test_comparer_reference.py` : 104 références dont 103 illisibles et une retrouvée → exactitude 1/104.

## 5. Copies superposées (moyen) — `tests/comparer_reference.py`, `chercher_mur`
Parmi les murs colinéaires, garde seulement ceux qui apportent une longueur nouvelle sur l'axe de la référence. Un mur dont l'intervalle sur l'axe est déjà couvert par les murs retenus, au-delà de `TOLERANCE_M`, n'est pas marqué utilisé : il apparaît dans une nouvelle liste `doublons` du rapport et reste compté comme inventé. Un découpage contigu reste accepté sans pénalité. Tests : deux copies exactes de 10 m → une retrouvée, un doublon ; deux moitiés de 5 m → retrouvée, aucun doublon.

## 6. Relance de S3 (moyen) — `tests/revit_addin/poste/poste_lot7.ps1`, fonction `Lot`
Gère la réponse de rejeu, qui n'a ni `refuses` ni `constats` ni `nb_*` : n'itère que sur les clés présentes (`ContainsKey`, et non `@($null)`), et note « rejeu » dans le journal. Test dans `test_poste_lot7.ps1` : le faux serveur répond en rejeu au second appel ; lancer S3 deux fois ; la seconde passe réussit sans recréer.

## 7. Jonctions parentes (moyen) — `poste_lot7.ps1`, `Verifier-Cible`
En plus du contrôle actuel, refuse si un dossier **existant** entre la racine du lecteur et la cible (racine attendue comprise) porte l'attribut `ReparsePoint`. Test dans `test_poste_lot7.ps1` : crée sous un dossier temporaire une jonction (`New-Item -ItemType Junction`, sans droits d'administrateur) utilisée comme parent de la cible → refus ; nettoie ensuite.

## Contraintes
- Ne touche pas à `ContoursSols.cs` (D-065, sans constat) ni à d'autres fichiers que ceux nécessaires.
- Aucun commit, aucune installation, n'ouvre pas Revit.
- Python est refusé dans ton bac à sable : écris les tests Python sans pouvoir les lancer, et dis-le. Claude lancera `tests/revit_addin/verifier_lot7.ps1`, les tests Python et les six compilations.
- Mets à jour `src/revit_addin/README.md` si un comportement visible change (refus de recréation, doublons, illisibles).

Ne lis pas et n'affiche pas `.env`. Termine par un résumé, les modifications, les résultats de tests et les problèmes rencontrés.
