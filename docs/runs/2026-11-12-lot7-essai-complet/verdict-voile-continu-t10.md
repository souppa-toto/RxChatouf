# Verdict : un voile continu retrouve les murs découpés (D-073), 2026-11-22

**Exécutant : Fable** (D-071). Brief `voile-continu-t10.md`. **Pas de revue indépendante** : revue Codex due après le 2026-11-25 20:37.

## Modifications (Fable)
- `tests/comparer_reference.py` : troisième forme `voile_continu` après `meme_forme` et `deux_murs` (inchangées, `deux_murs` extraite à l'identique dans `chercher_deux_murs`) ; `colineaires_a` ; `couvre(..., debordants=True)` admet des bouts au-delà de la référence, couverture ≥ 99 % toujours exigée ; liste `excedents` hors taux.
- Écart assumé avec le brief : sans l'option `debordants`, `couvre` refusait tout mur débordant (la forme ne se déclenchait jamais).
- `tests/test_comparer_reference.py` : six tests ajoutés. Trois tests existants changent de résultat du fait de D-073 et sont adaptés : mur long seul (D-067) maintenant retrouvé, mur de 20,02 m pour 20 m retrouvé avec excédent 0,02 m, raccord prolongé de 0,1 m retrouvé avec excédents 0,1 m (le cas raccourci reste manquant).
- `src/revit_addin/README.md` : section du comparateur.

## Vérifications (Claude)
- Diff relu : priorité des formes respectée, excédents calculés sur les références comptées (illisibles exclues).
- `python -m unittest discover -s tests` : 209 tests OK. `verifier_lot7.ps1` : **code 0**, 307/307 C#, 209 Python, coffre. Fable a vu un échec isolé du contrôle HTTP « corps de 1 500 000 octets » (code 1, puis 0 au passage suivant) : instable, sans lien avec cette tâche, non reproduit ici.
- **S5 recalculé hors Revit** sur `resultats-fiche4` (mêmes `reference.json` et `essai_s3.json`, calage auto) : **51/104 (49,0 %)** au lieu de 26/104 ; 26 `meme_forme`, 25 `voile_continu` ; 22 inventés (au lieu de 32) ; 44 murs et 9 sols manquants.
- Excédents (14) :
  - 0,02 à 0,12 m (V0041, V0009a, V0017, V0026, V0030a, V0035, V0043, V0070, V0042) : prolongements de raccord de Revit (demi-épaisseur) ;
  - V0048 (7,07 m), V0050 (7,00 m), V0033 (5,51 m) : partie hors cage, à −0,20 dans la référence (niveaux différents, donc non couverte) ; traité par D-074 pour V0048 et V0050 ;
  - **V0011 (1,50 m) et V0055 (1,50 m)** : le voile traverse un vide de 1,5 m où la référence n'a pas de mur (baie probable). À présenter à l'utilisateur.

## Conséquence de la règle
Un mur colinéaire trop long est désormais retrouvé quelle que soit la longueur du débordement ; seul `excedents` le signale. Accepté au titre de D-073 (« Voile continu accepté »), à rappeler à la revue Codex.

## Verdict
**ACCEPTÉ par Claude**, sous réserve de la revue Codex. Rien n'est commité ni installé.
