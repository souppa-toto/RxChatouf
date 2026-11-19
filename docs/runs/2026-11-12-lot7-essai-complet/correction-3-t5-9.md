# Correction 3 — murs qui débordent de la référence (D-067)

Contexte : `revue-t5-9.md`, section « Suite du 2026-11-19 », et `revue-t5-9e.log`. Ne modifie que `tests/comparer_reference.py` (`chercher_mur`, `sans_superpositions` si besoin) et `tests/test_comparer_reference.py`.

**Défaut reproduit par Claude :** référence r1=(0,0)–(10,0), A=id11 (0,0)–(10,0), B=id12 (0,0)–(20,0), même épaisseur, mêmes niveaux et même type. Résultat actuel : r1 non retrouvée (0 %), B classé doublon, A et B inventés. Avec A seul : 100 %.

**Règle à appliquer :**
1. Dans les deux formes (`meme_forme` et `deux_murs`), une référence se retrouve avec les murs **contenus** dans son étendue sur l'axe : les deux abscisses sont dans [−TOLERANCE_M, longueur + TOLERANCE_M]. Les murs qui débordent sont ignorés pour cette référence : ils ne gênent pas la correspondance, ne sont pas utilisés par elle et ne sont jamais ses doublons.
2. `sans_superpositions` ne s'applique qu'aux murs contenus. Les doublons restent indépendants de l'ordre d'entrée.
3. Un mur qui déborde et qui n'est utilisé par aucune référence suit le classement habituel : inventé, ou inscrit dans la fiche (`dans_fiche`) s'il y figure.
4. Comportement inchangé : un mur long seul, (0,20), ne retrouve pas r1 (ni r1 et r2=(10,0)–(20,0)).

**Tests à ajouter, dans les deux ordres d'entrée :**
- r1 avec A et B : r1 retrouvée avec [11] ; aucun doublon ; B inventé.
- Même cas avec B dans la fiche : B dans `dans_fiche`, ni doublon ni inventé.
- r1 avec B seul : r1 non retrouvée (comportement inchangé, noté dans le test).
- Tous les tests existants restent verts (moitiés contiguës, copies exactes, mur complet et deux moitiés, ordre A/B, X/Y/Z).

Python est refusé dans ton bac à sable : Claude lancera les tests. Ne modifie ni STATUS.md, ni les décisions, ni aucun autre fichier. Aucun commit. Si une consigne te paraît contradictoire, arrête-toi et dis-le.

Ne lis pas et n'affiche pas `.env`. Termine par un résumé, les modifications, les résultats de tests et les problèmes rencontrés.
