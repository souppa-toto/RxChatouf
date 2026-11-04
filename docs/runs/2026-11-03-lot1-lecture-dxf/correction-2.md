# Correction 2 — Lot 1 (dernière tentative)

Contexte, car ce fil est nouveau : lis d'abord `docs/runs/2026-11-03-lot1-lecture-dxf/brief.md` et `verdict.md`, puis `src/lecture_plan/outil.py`, `src/lecture_plan/README.md` et `tests/test_lecture_plan.py`. Le code existant, non commité, est à corriger et non à réécrire. Les contraintes du brief restent valables, sauf la tolérance d'épaisseur, remplacée par le point 5 ci-dessous.

Tu ne peux pas lancer Python : c'est connu, Claude lancera tout. Relis donc soigneusement le code. Ne copie aucune donnée réelle. Termine tout travail, y compris celui des sous-agents, avant de répondre.

## Constat de Claude sur le DXF réel

L'outil retient environ la moitié des voiles attendus : 254,8 m d'axes contre environ 500 m. Les voiles retenus semblent justes, mais beaucoup de murs doubles visibles sont ignorés. C'est le défaut principal.

## À corriger dans `src/lecture_plan/outil.py`

1. **Parallélisme (cause principale).** `opposition` exige un sinus inférieur à 1e-7, bien trop strict pour un plan réel oblique. Ajoute la clé de configuration `tolerance_parallelisme_deg`, 0,2 par défaut. Pour deux segments presque parallèles, mesure l'écart dans le repère du segment le plus long aux **deux extrémités de l'intervalle de recouvrement** : les deux mesures doivent être admises. L'épaisseur retenue est leur moyenne.
2. **Faces partiellement utilisées.** Quand une face est déjà utilisée sur une partie de l'intervalle, ne rejette pas toute la paire : garde les portions libres d'au moins `recouvrement_minimal`. Un long segment doit pouvoir s'apparier à plusieurs segments courts en vis-à-vis, par exemple de part et d'autre d'une ouverture. Pas de doute « plusieurs vis-à-vis » si la portion est simplement retenue ailleurs ; garde ce doute pour une vraie concurrence sur la même portion, à épaisseurs admises différentes.
3. **Face intermédiaire.** Applique le rejet seulement sur la portion réellement traversée. Garde les portions restantes, avec un doute sur la portion rejetée.
4. **Fusion.** Applique la tolérance angulaire à la fusion colinéaire, sans traverser une ouverture de plus de 1 cm.
5. **Tolérance d'épaisseur.** Valeur par défaut 0,008 m, et **supprime l'exception codée en dur pour 0,15** dans `admitted` : 15 cm est alors refusé naturellement. Un écart de 17 cm devient un doute et non un voile : mets à jour le test et le README.
6. **Doutes.** Supprime les doublons : un seul doute par segment source et par portion, pour « sans vis-à-vis » et pour « écart non admis ». Une portion couverte par un voile retenu ne crée aucun doute « sans vis-à-vis ». Une face de 3 ou 11 cm déjà expliquée par un mur extérieur reconnu ne crée pas de doute « sans vis-à-vis » : compte-la dans le résumé.
7. **Texte `MTEXT` (échec de `test_joints_prudence`).** La cause est établie : le lecteur retire les espaces des valeurs, donc `note ` + `JD ici` devient `noteJD ici`. Conserve la valeur brute pour les codes 1 et 3 de `TEXT` et `MTEXT`, en retirant seulement le saut de ligne final. Le test est correct, ne l'affaiblis pas.
8. **Couverture.** Le résumé indique la part de longueur de structure couverte par les voiles retenus, et celle expliquée par les faces 3 et 11 cm. `longueur_structure_couverte` ne doit pas compter deux fois la même portion de face.
9. **`bilan`.** Affiche à part `rappel = exact / (exact + manquant)` et un avertissement net si le rappel est inférieur à 90 %. Ne change pas les conclusions de seuil, définies par le cahier des charges.

## Tests à ajouter

- Deux faces à 0,1° : voile retenu, épaisseur moyenne juste. Deux faces à 1° : pas de voile, doute.
- Une face longue en vis-à-vis de deux segments courts séparés par une ouverture : 2 voiles, et pas de fusion à travers l'ouverture.
- Une face déjà utilisée sur une partie : la partie libre est retenue.
- Une portion couverte ne crée pas de doute « sans vis-à-vis » ; pas de doublon de doute.
- Écart de 15 cm et de 17 cm : doute, pas de voile, sans exception codée en dur.
- Mur 20 + 3 + 11 sur un plan oblique : seul le 20 cm est retenu.
- `bilan` : rappel et avertissement.

Mets aussi à jour le README. Ne lis pas et n'affiche pas `.env`. Ne commite rien. Termine par un résumé, les modifications, les résultats de tests et les problèmes rencontrés.
