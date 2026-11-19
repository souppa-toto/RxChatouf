# Cadrage — revue Codex limitée des tâches 5, 6, 7, 9 et de D-065 (2026-11-18)

**Objectif :** revue adverse, en lecture seule, du code écrit par Claude pendant l'indisponibilité de Codex (D-064), puis de la correction D-065. Aucune modification.

**Plage :** `b1fc6a0^..0f6a35b` (branche `etude/chatouf-revit`), 5 commits, 32 fichiers.

**Critères d'acceptation, par tâche :**
- Tâche 5 : `brief-5.md`, `verdict-5.md` (rejeu vérifié sur l'existence des éléments, annulation des lots de plusieurs éléments, face peinte détectée, règles BIM-VOI-006/007 et BIM-SOL-004/005).
- Tâche 6 : `brief-6.md`, `verdict-6.md` (types de travail `AI_`, `promouvoir_types`).
- Tâche 7 : `brief-7.md`, `verdict-7.md` (`lire_elements`, `tests/comparer_reference.py`).
- Tâche 9 : `verdict-9.md` (`poste_lot7.ps1`, `test_poste_lot7.ps1`, `verifier_lot7.ps1`).
- D-065 : `docs/decisions.md` (angles ouverts refermés par prolongement mutuel, `ContoursSols.cs`).
- Règles de généralité : `plan-implementation-7a-v2.md`, section « Règles de généralité » (aucune valeur propre au projet dans le code).

**Points à chercher en priorité :** suppression ou modification d'éléments Revit qui n'appartiennent pas au lot ; rejeu déclaré réussi sans éléments ; promotion de types qui écrase un type existant ; comparaison qui surestime l'exactitude ; scripts de poste qui touchent un autre dossier que `Addins\2027` ou la sauvegarde ; prolongement d'angle qui relie des voiles qui ne devaient pas l'être.

**Sortie attendue :** verdict, constats classés par gravité avec fichier et ligne, contre-exemple concret quand c'est possible.

Ne lis pas et n'affiche pas `.env`. Termine par un résumé, les modifications (aucune attendue), les résultats de tests et les problèmes rencontrés.
