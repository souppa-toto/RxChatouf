# Correction 4b — Lot 1 : régression de la correction 4 (périmètre de D-022)

Tu ne peux pas lancer Python : Claude lancera tout. Relis soigneusement le code. Ne copie aucune donnée réelle. Termine tout travail avant de répondre.

Lis d'abord `docs/runs/2026-11-03-lot1-lecture-dxf/correction-4.md`, puis `src/lecture_plan/outil.py` (consolidation, `same_pair`, `lost_pairs`, `retained`, fusion) et `tests/test_lecture_plan.py`.

**Périmètre strict :** seulement cette régression. Garde la consolidation : le défaut de la copie partielle reste corrigé. **Modifie uniquement `outil.py`, `tests/test_lecture_plan.py` et, si nécessaire, le README.** N'écris ni dans `STATUS.md`, ni dans `docs/decisions.md`, ni dans `docs/runs/` : le suivi revient à Claude.

## Mesures de Claude sur le DXF réel

56 tests réussis, copie partielle corrigée, et un mur réel recouvré, avec ses faces continues des deux côtés. Mais, par rapport à la correction 3 :

1. **11 voiles de moins de 2 cm sont apparus**, dont 10 d'au plus 0,1 mm, surtout en confiance `forte`. Leurs axes sont presque des points, avec des sources provenant de segments voisins.
2. **8 doutes de reliquat, dont 6 de 1 mm au plus :** ils ne désignent aucune géométrie perdue.
3. **Confiance :** 9 voiles passés de `forte` à `faible`, sans perte réelle établie, au moins en partie à cause de ces faux reliquats.
4. **Voiles :** 109 au lieu de 99, pour seulement 0,2 m d'axes en plus.

## Cause lue dans le diff

- Le filtre `hi-lo < minimum` a été retiré à la création des candidats, et le seuil s'applique désormais à `end-start`, la longueur consolidée. Un fragment de 1e-6 m appartenant à un groupe assez long passe donc le seuil et devient une entrée de `retained`, puis un voile.
- `same_pair` renvoie `True` pour deux intervalles sans recouvrement, ce qui regroupe des paires qui ne font que se toucher.
- Chaque fragment de `assigned` devient un `retained` distinct.

Ces causes viennent d'une lecture du diff, non d'un traçage pas à pas : vérifie-les avant de corriger.

## À corriger

1. **Un voile publié mesure au moins `recouvrement_minimal`.** Vérifie cet invariant après la fusion, sur tous les voiles. Un fragment plus court reste une provenance : ses handles et sources vont au voile de la même paire physique qu'il prolonge ou recouvre. S'il n'a pas de tel voile, il ne crée aucun voile.
2. **Fragments d'une même paire.** Les fragments contigus d'un groupe consolidé forment une seule entrée de `retained`, ou fusionnent sans dépendre de leur ordre. L'union garde les trous : aucune ouverture de plus de 1 cm n'est franchie.
3. **Micro-recouvrement.** Deux segments qui se touchent seulement en bout, ou se recouvrent de moins de 1 cm, ne créent ni voile, ni doute de reliquat, ni lien de groupe.
4. **Reliquat.** Un doute « Reliquat de voile… » et le passage en confiance `faible` exigent une portion perdue d'au moins 1 cm, avec de vraies faces en vis-à-vis sur cette portion. Plus court : aucune conséquence, pas de doute. Le texte du motif ne change pas.
5. **Confiance.** Une portion perdue réelle sur un voile déclasse ce voile seulement.

## Tests à ajouter (synthétiques)

- A (0,0)→(10,0) ; B1 (0,0,20)→(5,00001,0,20) ; B2 (5,0,20)→(10,0,20) : un seul voile de 10 m, tous les handles, confiance `forte`, aucun doute de reliquat.
- A (0,0)→(5,0) ; B (4,99999,0,20)→(10,0,20) : aucun voile.
- A (0,0)→(5,0) et B (0,0,20)→(5,0,20), plus A' (5,0)→(10,0) et B' (5,0,20)→(10,0,20) qui se touchent en bout : un voile de 10 m, aucun fragment.
- Mêmes faces avec une ouverture de 10 cm sur les deux faces : 2 voiles, pas de franchissement.
- Invariant général : dans tous les scénarios de voiles du fichier existants qui s'y prêtent, ou par une aide de test commune, aucun voile de moins de `recouvrement_minimal`.
- Copie partielle (cas de `correction-4.md`) : toujours 1 m, confiance `forte`.
- Reliquat réel de 10 cm : doute et confiance `faible`. Reliquat de 5 mm : ni doute ni déclassement.

N'affaiblis aucun test existant. Ne lis pas et n'affiche pas `.env`. Ne commite rien. Termine par un résumé, les modifications, les résultats de tests et les problèmes rencontrés.
