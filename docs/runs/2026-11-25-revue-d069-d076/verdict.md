# Verdict — correction 1 de la revue finale D-069 à D-076 (2026-11-25)

**ACCEPTÉ.**

Codex (`correction-1.log`) n'a modifié que les quatre fichiers autorisés : `src/lecture_plan/outil.py` (+12), `tests/comparer_reference.py` (+10), `tests/test_comparer_reference.py`, `tests/test_lecture_plan.py`. Python indisponible chez Codex : tests lancés par Claude.

- **Constat 1 (D-073)** : après la mise en correspondance, un mur utilisé entièrement couvert par d'autres murs utilisés colinéaires (même épaisseur, mêmes niveaux) est ajouté à `doublons`. Retrouvés, taux et inventés inchangés. Ordre : les plus courts examinés d'abord, à longueur égale le plus petit id gardé. `test_voile_continu_apres_meme_forme` change (11 dans `doublons`) ; test ajouté pour le recouvrement partiel (aucun doublon).
- **Constat 2 (D-075)** : une extrémité déjà sur le segment d'axe d'un voile non parallèle (tolérance de superposition) n'est plus examinée. Contre-exemple ajouté avec les six permutations. L'angle mutuel n'est pas concerné (extrémités au nu, pas sur l'axe) ; ses tests passent.

**Vérification par Claude :** `verifier_lot7.ps1` code 0 — 226 tests Python (224 + 2), six compilations, 312/312 contrôles C#, scripts de poste, coffre.

**S5 réel recalculé hors Revit** (`resultats-fiche6`, fiche `RDC-travail-6`, mêmes paramètres que le poste) : avant et après correction identiques, **64/104 (61,5 %)**, 2 inventés, 0 doublon. Le cas du constat 1 n'existe pas dans l'essai réel.

**Lecteur DXF relancé sur le plan réel** (`2026.10.30_BON-A-RDC.dxf`, configuration de `RDC-travail-6`, hors dépôt) avec le code de HEAD et le code corrigé : 74 voiles, axes identiques, 1 cage, 3 joints, 182 doutes des deux côtés. La fiche publiée `RDC-travail-6` reste valable.

**Revue Codex de la correction** (`revue-correction-1.log`) : **approve**, aucun constat.

Non commité, add-in non recompilé (aucun changement C#).
