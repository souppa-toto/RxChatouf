# Correction 1 — constats de la revue finale D-069 à D-076 (2026-11-25)

Contexte : `docs/runs/2026-11-25-revue-d069-d076/revue.md` (deux constats confirmés par Claude). Décisions : D-073 et D-075 dans `docs/decisions.md`. Branche `etude/chatouf-revit`, base `d0ca185`. Correction autorisée par l'utilisateur.

## Constat 1 — `tests/comparer_reference.py` (D-073)

Problème : références [0,10] et [10,20] ; essai [0,10] (id 11) et [0,20] (id 12), même épaisseur et niveaux. La référence 1 prend 11 (`meme_forme`), la 2 prend 12 (`voile_continu`) ; résultat 100 %, ni doublon ni excédent, alors que 11 est entièrement superposé à 12.

À faire :
- Après la recherche des correspondances, détecter à l'échelle de l'essai les murs utilisés dont la longueur est entièrement couverte (à `TOLERANCE_M` près) par d'autres murs utilisés colinéaires, de même épaisseur et mêmes niveaux. Les signaler dans `doublons`, même s'ils ont servi à retrouver une référence. Ordre stable et indépendant de l'ordre d'entrée (tie-break : garder le plus long, puis le plus petit id).
- Garder la priorité des formes (`meme_forme`, `deux_murs`, `voile_continu`) et le taux de retrouvés : la correction ajoute un signalement, elle ne retire pas une référence retrouvée. Si tu juges qu'un mur ainsi signalé doit aussi compter comme inventé ou faire baisser le taux, ne le fais pas : écris-le dans le résumé final, la décision revient à l'utilisateur.
- Adapter `test_voile_continu_apres_meme_forme` (`tests/test_comparer_reference.py:401`) : 12 reste retrouvé, 11 apparaît dans `doublons` ; dire explicitement que ce test change et pourquoi. Tous les autres tests existants doivent passer inchangés (notamment `test_voile_continu_redondant_reste_doublon`, ceux de D-067). Ajouter un test où deux murs utilisés se recouvrent seulement en partie : aucun doublon.

## Constat 2 — `src/lecture_plan/outil.py`, `raccorder_axes` (D-075)

Problème : une extrémité déjà posée sur l'axe d'un autre voile non parallèle (à `tolerance_superposition` près, dans son étendue) peut être prolongée vers un troisième voile dont elle est au nu. Contre-exemple vérifié : A=(-3,0)→(0,0), B=(0,0)→(0,3), C=(0,10;-3)→(0,10;0), épaisseur 0,20 → A finit à (0,10;0).

À faire :
- Avant la recherche de candidats, une extrémité située sur le segment d'axe d'un autre voile (distance à l'axe ≤ `tolerance_superposition`, projection dans l'étendue du voile) ne bouge pas. Pas de doute ajouté pour ce cas.
- Ajouter ce contre-exemple aux tests des extrémités déjà raccordées (`tests/test_lecture_plan.py`), avec toutes les permutations de l'ordre des voiles.
- Aucun autre changement de comportement : l'angle mutuel (deux voiles chacun au nu de l'autre) doit toujours aller au croisement des axes.

## Contraintes

- Ne modifie que `tests/comparer_reference.py`, `src/lecture_plan/outil.py`, `tests/test_comparer_reference.py`, `tests/test_lecture_plan.py`, et si besoin `src/lecture_plan/README.md` (une phrase). Ne touche ni au code C#, ni aux fiches, ni à `docs/decisions.md`, ni à `STATUS.md`.
- Aucune valeur propre au projet dans le code.
- Ne commite pas, n'installe rien, ne lance pas Revit.
- Tests : `python -m unittest` sur les deux fichiers de tests modifiés si Python est disponible ; sinon dis-le, Claude lancera `verifier_lot7.ps1`.

Ne lis pas et n'affiche pas `.env`. Termine par un résumé, les modifications, les résultats de tests et les problèmes rencontrés.
