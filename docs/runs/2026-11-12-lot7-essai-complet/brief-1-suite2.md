# Suite 2 du brief — tâche 1 du lot 7A

Python est inaccessible depuis ton environnement : c'est connu et accepté depuis le lot 1. **N'essaie plus de lancer Python.** Claude exécutera lui-même les tests et l'analyse des deux vrais DXF après ta fin de tâche, et te renverra les échecs exacts.

Fais donc tout le travail du brief `docs/runs/2026-11-12-lot7-essai-complet/brief-1.md` sans exécution :

1. Complète `tests/test_sols.py` pour couvrir les dix points de la section « Tests » du brief, et ajoute dans `tests/test_lecture_plan.py` la non-régression (point 8) et le déterminisme (point 9).
2. Implémente `src/lecture_plan/sols.py` et les modifications de `src/lecture_plan/outil.py` (option `--etage`, fiche v2, `niveaux`, `sols`, `trace` et `voiles_coupes` des joints, `groupes_doutes`, lignes `sol` et `groupe` du CSV acceptées par `bilan`, calques `SOL` et `JOINT_TRACE`).
3. Mets à jour `src/lecture_plan/README.md`.
4. Relis ton code avec soin à la place de l'exécution : imports, noms, arguments, cas vides (aucun voile extérieur, aucun joint, aucun texte), division par zéro, déterminisme (tri explicite partout où un ensemble ou un dictionnaire est parcouru).

Dans ton résumé final, indique pour chaque test ce qu'il vérifie, et liste les points du code dont tu n'es pas sûr sans exécution. N'écris plus aucun fichier après ce résumé.

Ne lis pas et n'affiche pas `.env`. Termine par un résumé, les modifications, les résultats de tests et les problèmes rencontrés.
