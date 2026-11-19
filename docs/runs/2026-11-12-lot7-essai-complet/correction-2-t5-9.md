# Correction 2 — doublons qui dépendent de l'ordre des murs (D-066)

La revue limitée de la correction 1 (`revue-t5-9d.log`) relève un seul défaut. Claude l'a reproduit avec Python : avec une référence (0,0)–(10,0), A=(0,0)–(5,0) et B=(0,0)–(10,0), l'ordre A puis B ne donne aucun doublon, alors que l'ordre B puis A donne le doublon [11].

Ne corrige **que** `sans_superpositions` dans `tests/comparer_reference.py`, et ajoute ces tests à `tests/test_comparer_reference.py` :

1. **Ordre stable :** trie les murs par longueur couverte sur l'axe, de la plus grande à la plus petite (à égalité, par `id`), avant le choix glouton.
2. **Second passage :** reprends les murs retenus du plus court au plus long, et retire ceux dont l'absence ne fait pas baisser la couverture de l'axe de plus de `TOLERANCE_M`. Les murs retirés vont dans les doublons.
3. Le résultat ne doit plus dépendre de l'ordre d'entrée.

**Tests à ajouter :**
- le contre-exemple A/B dans les deux ordres : B retenu et A en doublon dans les deux cas ;
- X=(2,8), Y=(0,5), Z=(5,10) dans les trois ordres : Y et Z retenus, X en doublon ;
- les tests existants (moitiés contiguës, copies exactes, copie couverte par deux moitiés) restent verts.

Python est refusé dans ton bac à sable : Claude lancera les tests. Ne modifie aucun autre fichier, pas même STATUS.md ni les décisions. Aucun commit.

Ne lis pas et n'affiche pas `.env`. Termine par un résumé, les modifications, les résultats de tests et les problèmes rencontrés.
