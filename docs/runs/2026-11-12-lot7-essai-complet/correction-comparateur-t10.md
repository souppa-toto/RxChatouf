# Correction du comparateur (tâche 10) — recalage par translation (autorisée par l'utilisateur)

**Ton rôle :** exécutant. Claude orchestre `/codex-workflow` et vérifie. Ne lance ni workflow, ni revue, ni délégation.

## Constat
S5 (`sorties/lot7-local-2027/resultats/rapport-s5.json`) donne 0/104 retrouvés.
- Les murs de `reference.json` (maquette manuelle `REFERENCE_RDC.rvt`) et de `essai_s3.json` (add-in) ont la même forme et la même orientation.
- Une **translation pure** d'environ (+34,45 ; +145,07) m sépare les deux. La translation va de la référence vers l'essai.
- L'utilisateur confirme que les voiles de l'essai tombent sur le plan importé dans Revit : c'est l'origine de la référence qui diffère, et l'add-in n'est pas en cause.

Lis `docs/runs/2026-11-12-lot7-essai-complet/essai-t10.md`, sections S4 et S5.

## Correction demandée (`tests/comparer_reference.py` seulement, plus ses tests)
1. **Option `--calage auto|aucun|DX,DY`.**
   - La valeur par défaut est `auto`, sauf si cela casse un appelant ; dans ce cas, choisis et explique.
   - Le calage est une translation en mètres, appliquée à **l'essai** (ou à la référence, selon ton choix) avant toute comparaison. Il s'applique aux murs (`debut`/`fin`) et aux sols (`boucles`), sans aucune rotation.
2. **Estimation `auto` :**
   - Fais voter les extrémités de murs de même type équivalent (`types_equivalents`) et de même niveau, avec une tolérance d'arrondi.
   - Affine ensuite la translation par la moyenne des paires retenues.
   - Accepte le calage seulement si au moins une **part minimale** des murs de l'essai concorde après translation. C'est un paramètre nommé avec une valeur par défaut raisonnable, par exemple 50 %.
   - Sinon, n'applique aucune translation et signale `calage: refusé` avec la raison.
   - Une translation nulle, à la tolérance près, est un résultat normal.
3. **Rapport :** ajoute `parametres.calage` avec le mode, la translation appliquée (dx, dy), le nombre de murs concordants, la part et l'état (`appliqué`, `refusé` ou `aucun`). Mentionne le calage dans la ligne de résumé affichée.
4. **Règles inchangées :** tolérances, exclusions, doublons, fiche, inventés et manquants.
5. **Tests unitaires** dans `tests/test_comparer_reference.py` :
   - essai translaté de (34,45 ; 145,07) → 100 % avec `auto` ;
   - même cas avec `aucun` → 0 % ;
   - `DX,DY` manuel → 100 % ;
   - essai sans concordance suffisante → calage refusé, aucune translation ;
   - translation nulle → résultats identiques à l'actuel ;
   - un mur réellement déplacé de 0,5 m parmi d'autres bien calés → toujours manquant ou inventé (le calage ne masque pas une erreur locale).
6. Si `tests/revit_addin/poste/poste_lot7.ps1` ou `verifier_lot7.ps1` appellent le comparateur avec des arguments qui changent, adapte-les a minima. Mets aussi à jour la documentation du comparateur, si elle existe.

## Contraintes
- Python est refusé dans ton bac à sable : Claude lance les tests et S5.
- Ne touche ni à `src/lecture_plan`, ni à `src/revit_addin`, ni à `STATUS.md`, ni à `docs/`.
- Aucune valeur propre au projet dans le code : pas de translation codée en dur hors des tests.
- Aucun commit.

Ne lis pas et n'affiche pas `.env`. Termine par un résumé, les modifications, les tests ajoutés et les problèmes rencontrés.
