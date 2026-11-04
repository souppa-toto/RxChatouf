# Correction 1 — Lot 1

Claude a exécuté l'outil. Python est à `C:\Users\sabin\AppData\Local\Programs\Python\Python314\python.exe` : lance les tests avec ce chemin, sinon indique que tu n'as pas pu les lancer. Claude refera tous les contrôles. Ne copie aucune donnée réelle dans le code ou les tests. Termine tout travail, y compris celui des sous-agents, avant de répondre.

## À corriger

1. **Normales d'extrusion.** Normale à moins de 1e-3 de (0, 0, 1) : à traiter comme (0, 0, 1). Normale à moins de 1e-3 de (0, 0, -1) : appliquer la conversion OCS vers le repère général, X inversé, à `LWPOLYLINE`, `ARC`, `CIRCLE`, `TEXT`, `MTEXT` et `INSERT`, et de façon correcte dans les blocs. `LINE` reste en coordonnées générales. Autre normale : entité écartée, comptée, avec un doute seulement si elle est sur un calque de structure.
2. **Joints.** Les textes `JD` doivent être trouvés dans `TEXT` et `MTEXT`, quels que soient le calque et la normale. Corrige aussi l'échec de `test_joints_prudence` : vérifie d'abord si c'est le code ou le test qui a tort, sans affaiblir l'exigence.
3. **Doutes limités à ce qu'un humain doit vérifier.** Créer un doute individuel seulement pour le calque de structure dans la zone utile et pour les repères `JD`. Le reste va dans les comptages du résumé, sans ligne de doute : autres calques, géométrie hors zone, segments de longueur nulle.
4. **Coordonnée Z.** Écart de moins de 1 mm : compté sans doute. Au-delà, sur le calque de structure : un seul doute par valeur de Z distincte, avec le nombre d'entités, sans modifier les coordonnées.
5. **Orientations.** Calculer les orientations dominantes du calque de structure, modulo 180°, pondérées par la longueur. Un voile aligné à moins de 1° d'une orientation représentant au moins 5 % de la longueur n'est pas un doute. Le mot « orthogonale » disparaît au profit de « orientation isolée ».
6. **Confiance.** `forte` si : recouvrement d'au moins 80 % du plus court des deux segments, épaisseur à moins de 2 mm d'une valeur admise, orientation non isolée, aucune ambiguïté d'appariement. Sinon `faible`, avec le motif. La confiance ne dépend pas du classement extérieur ou intérieur.
7. **Épaisseurs.** Un écart compris dans la tolérance de 12 mm, mais à plus de 2 mm d'une valeur admise (par exemple 17 cm), reste un voile avec une confiance `faible` et un doute.
8. **`.gitignore`.** Retirer le texte littéral `` `n `` : la section doit être une ligne de commentaire puis `sorties/`, sans autre changement.
9. **Résumé.** Ajouter la longueur totale des segments de structure dans la zone utile, la longueur couverte par les voiles retenus, et les doutes par motif. Rappeler que rien n'a été vérifié.

## Tests à ajouter

- Normale (-1e-06, -1e-06, 1) traitée comme (0, 0, 1).
- Normale (0, 0, -1) : polyligne et texte aux bonnes coordonnées, à 1 mm près, aussi dans un bloc.
- `JD` avec une normale presque verticale.
- Entité d'un autre calque : pas de doute, mais comptée.
- Plusieurs Z sur la structure : un doute par valeur distincte.
- Voile oblique dans une orientation dominante : aucun doute d'orientation et confiance `forte`.
- Épaisseur de 17 cm : voile `faible` et doute.

Ne lis pas et n'affiche pas `.env`. Ne commite rien. Termine par un résumé, les modifications, les résultats de tests et les problèmes rencontrés.
