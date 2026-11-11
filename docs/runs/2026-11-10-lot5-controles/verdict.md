# Lot 5A — Verdicts de Claude

## Passage 1 — Tâches 1 et 2 (2026-11-10) : ACCEPTÉ

Brief : `brief-1.md`. Contrôles relancés par Claude.

- **Tests console :** 106 sur 106 (87 existants, 19 nouveaux), avec une sortie hors dépôt.
- **Compilations :** six sur six, sans avertissement (2026 net8 et net10, 2027 net10, avec et sans `Ecriture`).
- **Périmètre :** six fichiers, tous dans la liste du brief. `STATUS.md` et `docs/` non touchés par Codex.
- **Relecture de `ControleLot.cs` :** aucun type Revit, aucun `#if`, aucune entrée-sortie ; extrémités comparées dans les deux ordres ; tolérance à 0,01 m plus 1e-9 ; valeur non finie classée en erreur.
- **Remarque transmise au brief suivant :** la demande est conservée telle que reçue ; un `Clone()` est demandé pour ne pas dépendre de la durée de vie de la requête.
- **Non testé :** tout ce qui touche Revit (enregistrement de la demande à la création).

## Passage 2 — Tâches 3, 4 et 5 (2026-11-10) : ACCEPTÉ, sous réserve de l'essai dans Revit

Brief : `brief-2.md`. Contrôles relancés par Claude.

- **`verifier_lot5.ps1` :** réussi. Six compilations sans avertissement, aucune DLL Autodesk en sortie, six noms d'outils présents dans la DLL `Ecriture` et absents de la DLL normale, 107 tests console sur 107, `test_poste_lot5.ps1` réussi.
- **`verifier_coffre.ps1` :** aucun écart, 8 règles `outil`.
- **Fichiers protégés :** `poste_lot4.ps1`, `test_poste_lot4.ps1`, `verifier_lot4.ps1`, `poste_lot3.ps1`, `DiagnosticSols.cs` inchangés.
- **Relecture de `TraiteurLot5.cs` :** refus dans l'ordre prévu ; type actuel de l'élément pour le nombre de couches ; élément illisible classé en erreur sans faire échouer l'outil ; hors lot borné à 50 ; `controler_lot` n'ouvre aucune transaction ; la vue recalcule le contrôle.
- **Point à surveiller à l'essai :** « hors lot » compte tous les murs et sols du document absents des traces. Si le gabarit en contient déjà, le total attendu au scénario 3 ne sera pas 0.
- **Non testé :** tout appel Revit de ces deux outils (avertissements, paramètre, couches, création de la vue, couleurs).

## Passage 3 — Correction 1 (2026-11-11) : ACCEPTÉ, sous réserve de l'essai de contrôle

Consigne : `correction-1.md`, après la revue `needs-attention` du 2026-11-11. Contrôles relancés par Claude.

- **`verifier_lot5.ps1` :** réussi. Six compilations sans avertissement, 130 tests console sur 130 (23 nouveaux), script de poste réussi.
- **`verifier_coffre.ps1` :** aucun écart, 8 règles `outil`.
- **Périmètre :** `ControleLot.cs`, `DepotLots.cs`, `TraiteurLot5.cs`, `Lot5.cs`, comme demandé.
- **Relecture :** `BIM-VOI-003` calcule les altitudes effectives avec les deux décalages et exige un haut supérieur au bas ; `DEM-CONTOUR` compare les segments ; hors lot par identifiant et `UniqueId` (`ControleLot.EstConnu`) ; une trace à élément nul est ignorée par `Lister`.
- **Limite relevée, non traitée :** les boucles demandées et relevées d'un sol sont appariées par leur rang ; un ordre différent des boucles dans Revit donnerait une fausse erreur, pas un faux « conforme ». Non observé à l'essai (sol à une trémie).
- **Non testé dans Revit :** la version corrigée. Seul le changement « hors lot » touche la lecture de Revit.
