# Correction 1 de D-075 — raccord d'axe à axe après la fusion des baies

Mêmes règles que `raccord-axe-t10.md` : tu es l'exécutant, pas de revue, ne modifie ni `STATUS.md` ni `docs/decisions.md`, aucun commit, aucune installation, pas de Revit, ne touche pas à `sorties/`, ne lis pas `.env`.

## Constat de Claude (essai hors Revit sur le DXF réel, scratchpad)

Tests verts (221 Python, 312/312 C#, `verifier_lot7.ps1` code 0), et il ne reste plus que 6 extrémités au nu, contre 64. **Mais la lecture passe de 74 à 87 voiles** : les fusions « Baie supposée : voiles alignés réunis » tombent de 25 à 12, et 2 doutes « Cage supposée : indice unique » apparaissent.

Cause : dans le DXF, un voile traversant est souvent dessiné en deux morceaux alignés, interrompus là où un voile arrive en T d'un seul côté. Jusqu'ici, `fusionner_baies` (`sols.py`) réunissait les deux morceaux, car l'axe du voile en T s'arrêtait au nu et ne croisait pas l'espace entre eux. `raccorder_axes` s'exécute maintenant **avant** la fusion :
- le voile en T est prolongé jusqu'à l'axe du voile traversant, donc son axe croise l'espace, et la garde `croise(*gap, *w['axe'])` refuse la fusion ;
- les deux morceaux, chacun au nu du voile en T, sont prolongés l'un vers l'autre jusqu'à son axe et se touchent.

Un voile continu de 16,5 m devient ainsi deux voiles. Un voile de joint est coupé en trois morceaux, un autre en deux. Les joints (D-072), la cage (D-074) et les décisions par identifiant ne tiennent plus.

## À faire

- Appliquer le raccord d'axe à axe **après** `fusionner_baies` (et après `actualiser_joints` si c'est nécessaire), sur les voiles fusionnés, avant `proposer_cages` et les sorties. Un voile en T arrive alors sur l'axe du voile traversant déjà réuni.
- Les doutes de raccord ambigu sont alors créés avec les identifiants définitifs. Supprime `renommer_voiles_doutes` s'il ne sert plus.
- Vérifie que les baies (`baies`) et les tracés de joint restent cohérents avec les axes prolongés.
- Sans fusion de baie, le comportement de D-075 ne change pas.

## Tests attendus

1. Voile traversant dessiné en deux morceaux alignés, interrompus par un voile qui arrive en T d'un seul côté : **un seul voile** traversant (réuni comme avant D-075), et le voile en T prolongé jusqu'à son axe.
2. Même cas avec le voile en T sur une ligne de joint, ou un voile de joint dessiné en deux morceaux : même nombre de voiles et mêmes joints qu'avant D-075.
3. Croisement en X (un voile traverse de part et d'autre) : même résultat qu'avant D-075 pour le nombre de voiles. Pour les extrémités, dis ce que donne la règle.
4. Les tests de D-075 (1 à 10) et tous les tests existants passent.

Termine par : résumé, fichiers modifiés, résultats des tests (Python, C#, code de `verifier_lot7.ps1`), problèmes rencontrés.
