# Brief Codex — Lot 7A, tâche 1 reprise (plan version 2)

Tu es Codex, exécuté dans le cadre du workflow : Claude a écrit ce brief et vérifiera. Tu n'as aucun skill à charger. **Python est inaccessible chez toi : ne le lance pas.** Claude exécutera les tests et l'analyse du vrai DXF.

## Objectif

Exécuter la **tâche 1 reprise** de `docs/runs/2026-11-12-lot7-essai-complet/plan-implementation-7a-v2.md`, et elle seule. Lis d'abord ce plan en entier (sections « Ce qui change », « Règles de généralité », « Tâche 1 (reprise) »), puis `verdict-1.md` du même dossier pour comprendre pourquoi le calcul des sols est abandonné. Décisions applicables : D-051 à D-055 dans `docs/decisions.md`.

Tu repars du code actuel de `src/lecture_plan/` et des tests, écrits lors des passes précédentes.

## Fichiers

Modifier : `src/lecture_plan/outil.py`, `src/lecture_plan/README.md`, `tests/test_lecture_plan.py`, `tests/test_sols.py`. `src/lecture_plan/sols.py` : supprime ce qui sert au calcul des contours de sols ; garde seulement ce qui sert aux joints, aux cages ou aux limites, ou renomme le fichier en `geometrie.py` si plus clair (dis-le). Tu peux renommer `tests/test_sols.py` en `tests/test_reprise.py`. Aucun autre fichier. Ne rien commiter.

## À faire (points 1 à 6 de la tâche 1 reprise)

1. Retirer : contours de sols par grille, `sols`, `aretes_non_recalees`, `sols_ignores_petits`, calque `SOL`, constante des niveaux, `niveaux` rempli d'office, `rayon_fermeture_baies`. `--etage` devient une étiquette libre facultative.
2. Garder : traces des joints et `voiles_coupes`, `groupes_doutes` à motifs fixes, lignes `groupe` du CSV, calque `JOINT_TRACE`, `version_fiche: 2`.
3. Configuration obligatoire : `calque_structure` et `calques_complementaires` sans valeur par défaut ; sans `--config`, code 2 et message qui dit quoi renseigner. Exemple de configuration générique dans le README (noms de calques fictifs). Les tests passent leur configuration.
4. Fusion des voiles alignés à travers les baies, comme décrit au plan (`longueur_max_baie`, défaut 3,50 m ; `baies` ; pas de fusion à travers un joint ni si un voile croise l'intervalle ; doute fixe « Baie supposée : voiles alignés réunis »).
5. Cages, comme décrit au point 5 du plan (D-054) : anneau fermé de voiles + texte et/ou dessin d'escalier ; `indices` ; motifs `motifs_texte_cage` et `motifs_bloc_cage` réglables ; classe `cage` proposée, ou motif « Cage supposée : indice unique ».
6. Limites de décalage de niveau, comme au point 6 du plan : `limites_niveau: [{id, trace, texte, cote}]`, motif numérique générique signé, doute fixe « Limite de décalage de niveau supposée ». Rien n'est découpé.

Les identifiants de voiles après fusion restent stables et déterministes (`V0001`… dans l'ordre de tri existant). La liste de vérification CSV et le DXF de vérification reflètent les voiles fusionnés ; ajoute un calque `CAGE` (anneaux proposés) et `LIMITE_NIVEAU` (traces proposées).

## Tests (écris-les d'abord)

- Façade de deux voiles alignés séparés de 2 m : un voile fusionné, `baies` de 2 m ; séparés de 4 m : deux voiles ; séparés de 2 m mais traversés par un joint : deux voiles ; un voile perpendiculaire qui croise l'intervalle : deux voiles.
- Anneau de 4 voiles de 3 × 2,5 m avec texte `ASC` : cage, indices `["texte"]` ; avec 8 traits parallèles espacés de 0,28 m : cage, indices `["dessin_escalier"]` ; sans rien : « indice unique » ; anneau de 60 m² : pas de cage.
- Texte `-0.65` à côté d'un trait de structure reliant deux voiles : une limite proposée avec sa `trace` ; texte `+1,75` : idem, cote 1.75 ; texte sans trait voisin : doute seulement.
- Sans `--config` : code 2 et message ; avec : analyse normale.
- Non-régression : les tests du lot 1 adaptés pour passer leur configuration ; déterminisme octet pour octet.
- Les tests des sols par grille sont supprimés ; dis lesquels.

## Critères d'acceptation (mesurés par Claude)

1. Tous les tests passent.
2. Vrai RDC avec la configuration du projet écrite par Claude hors du code : 3 joints tracés ; nombre de voiles après fusion et longueur cumulée, à comparer aux 95 murs et 506 m de la référence ; cages proposées ; une limite proposée près du texte −0,65.
3. Aucune valeur du bâtiment A dans le code, les valeurs par défaut, les tests ou le README (noms de niveaux, altitudes, calques, noms de types).
4. Bibliothèque standard, aucun réseau ni sous-processus, déterminisme, rien hors des fichiers listés.

Dans ton résumé final, liste les points dont tu n'es pas sûr sans exécution. N'écris plus aucun fichier après ce résumé.

Ne lis pas et n'affiche pas `.env`. Termine par un résumé, les modifications, les résultats de tests et les problèmes rencontrés.
