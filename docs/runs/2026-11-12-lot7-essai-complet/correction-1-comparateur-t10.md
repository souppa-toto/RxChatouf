# Correction 1 du comparateur (tâche 10) — calage rigide (rotation + translation)

**Ton rôle :** exécutant ; Claude orchestre et vérifie. Pas de workflow, de revue ni de délégation.

## Constat de Claude (vérifié)
Tes 34 tests passent. Mais sur les relevés réels (`sorties/lot7-local-2027/resultats/reference.json` et `essai_s3.json`) :
- `--calage auto` est refusé (0 % concordant).
- Le calage manuel `34.45,145.07` donne 0/119.
- Cause : **mon brief était faux.** Il y a aussi une **rotation d'environ −0,55°** (référence vers essai). Mesure de Claude par Procrustes sur 179 paires d'extrémités appariées au plus proche (< 0,6 m) : rotation −0,549°, translation des centroïdes (34,338 ; 144,843), résidu médian 1,8 cm.
- Le résidu vient des extrémités déplacées par les raccords Revit (± demi-épaisseur dans l'axe). Les axes, eux, devraient se superposer au millimètre.

## Correction demandée
1. **Calage rigide.** Le calage devient une transformation rigide 2D, rotation autour de l'origine puis translation, sans échelle ni symétrie.
   - Option `--calage auto|aucun|DX,DY[,ANGLE_DEG]`.
   - Une rotation de 0 garde le comportement actuel.
   - Applique-la aux murs et aux sols.
2. **Estimation `auto` robuste aux raccords.**
   - Estime l'angle sur les **directions des murs**, pondérées par la longueur (modulo 180°), en appariant les directions dominantes. N'utilise pas les extrémités.
   - Puis estime la translation par vote, en tolérant les extrémités déplacées dans l'axe. Par exemple : pied de perpendiculaire des extrémités de l'essai sur l'axe de référence transformé, ou vote sur les paires d'extrémités suivi d'un affinage par moindres carrés sur l'écart **perpendiculaire** aux axes.
   - Affine ensuite par itération (appariement, puis Procrustes ou moindres carrés) jusqu'à stabilité.
   - Refuse l'estimation si la part concordante est inférieure au minimum. Garde le paramètre existant.
   - Mets une borne de rotation acceptée, paramètre nommé (par exemple 5°), au-delà de laquelle `auto` refuse.
3. **Rapport :** `parametres.calage` donne aussi `angle_deg`, et le résumé affiché le mentionne.
4. **Tests unitaires :**
   - essai tourné de −0,55° et translaté de (34,34 ; 144,84) → 100 % avec `auto` ;
   - même cas avec les extrémités prolongées ou raccourcies de 0,10 m dans l'axe (raccords) → retrouvés selon les règles existantes ;
   - calage manuel avec angle → 100 % ;
   - rotation au-delà de la borne → refus ;
   - les six tests précédents passent toujours.
5. Ne change pas les tolérances de comparaison (1 cm, 0,2°, etc.).

## Contraintes
Python est refusé dans ton bac à sable : Claude lance les tests et S5. Ne modifie que `tests/comparer_reference.py` et `tests/test_comparer_reference.py`. Aucune valeur propre au projet hors des tests. Aucun commit.

Ne lis pas et n'affiche pas `.env`. Termine par un résumé, les modifications, les tests ajoutés et les problèmes rencontrés.
