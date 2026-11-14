# Correction 1 — tâche 3

Tu es Codex. **Ne lance pas Python.** Claude a lancé la vérification : six compilations réussies, 130 contrôles console sur 132.

Les deux échecs viennent du brief, pas de ton code : la garde exacte est remplacée par les motifs de `documents_ecriture` (défaut `ESSAI_*`). Adapte seulement ces deux tests à la nouvelle règle, sans toucher au code de production :

- `tests/revit_addin/Chatouf.Revit.Tests/Lot4.cs`, test `lot4 : garde exacte casse et extension` : renomme-le `lot4 : garde par motif` ; acceptés avec le défaut : `ESSAI_LOT4`, `essai_lot4`, `Essai_Lot4.RVT` ; refusés : `PROJET`, ` ESSAI_LOT4` (espace en tête), `XESSAI_LOT4`.
- `tests/revit_addin/Chatouf.Revit.Tests/Lot5.cs`, test `lot5 : garde de fichier` : acceptés `ESSAI_LOT4`, `essai_lot5`, `ESSAI_LOT5.rvt` ; refusés `Projet`, `ESSAI` (sans soulignement) ; et avec la liste `["ESSAI_LOT5"]` : `ESSAI_LOT5` accepté, `ESSAI_LOT50` refusé.

Rien d'autre. Ne rien commiter. Ne lis pas et n'affiche pas `.env`. Termine par un résumé, les modifications, les résultats de tests et les problèmes rencontrés.
