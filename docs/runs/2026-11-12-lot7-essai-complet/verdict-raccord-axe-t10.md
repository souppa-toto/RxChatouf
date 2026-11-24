# Verdict — raccord d'axe à axe (lot 7A, tâche 10, D-075)

Exécutant : Fable (D-071). Vérification : Claude, le 2026-11-23. Briefs : `raccord-axe-t10.md`, `correction-1-raccord-axe-t10.md`.

## Première passe : REFUSÉE

- Tests verts, relancés par Claude : 221 Python, 312/312 C#, `verifier_lot7.ps1` code 0.
- Essai sur le DXF réel du RDC (scratchpad, `essai-axe6`) : bouts au nu de 64 à 6, **mais 74 → 87 voiles** (fusions de baies de 25 à 12). Le raccord passait avant `fusionner_baies` : un voile traversant dessiné en deux morceaux n'était plus réuni, et les joints V0011 et V0042 étaient coupés en morceaux. Aucun test ne couvrait ce cas.

## Correction 1 : ACCEPTÉE

Raccord fait après la fusion des baies. Les baies supposées du voile rencontré ne comptent pas dans son étendue. Doutes de raccord ambigu créés avec les identifiants définitifs. Trois tests ajoutés (traversant en deux morceaux, joint en deux morceaux, croisement en X), avec une contre-épreuve.

Vérifié par Claude :
- `PYTHONPATH=src python -m unittest discover -s tests` : **224 tests OK**.
- `verifier_lot7.ps1` (relancé après le retrait d'un import par Fable) : **code 0**, 224 Python, **312/312 C#**.
- Essai sur le DXF réel (`essai-axe7`, scratchpad, configuration de `RDC-travail-5`) :
  - **74 voiles, mêmes identifiants que `RDC-travail-5`** ; 43 voiles prolongés (+5,77 m d'axes) ; 25 fusions de baies ;
  - extrémités au nu d'un voile non parallèle : **6 au lieu de 64**. 4 s'arrêtent à 0,08 m de l'axe (écart de 2 cm, hors de la tolérance de 1,2 cm). 2 sont des angles où le voile va jusqu'au nu extérieur de l'autre (V0046 contre V0047, V0049 contre V0046) : la règle ne raccourcit jamais un voile ;
  - aucun doute de raccord ambigu ;
  - **nouveau doute : le lecteur propose une cage C0001** (« indice unique ») à l'emplacement de la cage CM0001 déclarée à la main. Les voiles qui se rejoignent maintenant ferment son contour. Pour l'essai, le groupe correspondant est mis à `ignorer` et CM0001 est gardée (D-070, D-074).
- Décisions de `RDC-travail-5` reprises par identifiant (`decisions6.py`, scratchpad) ; `valider` puis `verifier-fiche` **code 0** ; comptages identiques à `RDC-travail-5` : voiles 5 + 65, joints 3, cages 6.
- Sols hors Revit (DLL Core) : 4 sols, 0 extrémité libre, 0 signalement. **48,08 / 166,33 / 451,91 / 478,79 m²**. Les trois premiers sont identiques à `RDC-travail-5`. Le quatrième passe de 477,80 à **478,79 m², la valeur relevée dans Revit** le 2026-11-23 : l'écart de prévision dû au raccord de V0046 disparaît.

Rien n'est commité ni installé.

## Limites à signaler à la revue Codex

- 4 raccords en angle à 0,08 m ne sont pas repris : l'écart dépasse la tolérance.
- Un voile qui dépasse jusqu'au nu extérieur d'un angle n'est pas raccourci.
- La cage proposée par le lecteur double la cage déclarée à la main : c'est à l'utilisateur de dire laquelle garder.
