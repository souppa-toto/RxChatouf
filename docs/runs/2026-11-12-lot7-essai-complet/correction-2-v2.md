# Correction 2 — tâche 1 reprise du lot 7A (dernière correction admise)

Lis `docs/runs/2026-11-12-lot7-essai-complet/revue.md` : trois constats de la revue finale, jugés exacts par Claude. Corrige ces trois points et rien d'autre. Python reste inaccessible chez toi : ne le lance pas.

1. **Joint sans trace qui ne bloque pas la fusion** (`sols.py`, garde de `fusionner_baies`) : refuse la fusion dès qu'un repère de joint (texte `JD` retenu dans `joints`) se trouve à moins de `max(0,50 m, épaisseur du voile)` de l'intervalle candidat, que le joint ait une trace ou non. Test qui passe réellement par `enrichir_joints` puis `fusionner_baies`, sans trace préconstruite : axes (0,0)-(3,0) et (5,0)-(8,0), texte `JD` en (4,0), aucune fusion.
2. **Cage qui reclasse un voile entier** (`outil.py`) : une cage ne change plus le `classement` des voiles qui la bordent. Elle garde ses `voiles_bord` et ajoute `portions_bord: [{id, debut, fin}]` (les portions d'axe réellement utilisées). Un voile ne passe en classe `cage` que si au moins 90 % de sa longueur borde la cage ; sinon il garde son classement et la fiche note `borde_cage: [ids des cages]` sur ce voile. Test : cage de 3 m adossée à une façade continue de 20 m : la façade reste `extérieur`, `portions_bord` porte les 3 m.
3. **Limites masquées par le filtre des handles** (`sols.py`) : exclure seulement les segments effectivement utilisés par un voile, identifiés par le triplet (handle, insertions, segment) déjà présent dans `sources`, pas toute l'entité. Test : une `LWPOLYLINE` dont un segment est une face de voile et un autre relie deux voiles près d'une cote `-0.65` : la limite est proposée.

Critères : tous les tests passent ; vrai RDC sans changement sur les voiles (71 avec fusion, 96 sans fusion, sauf si le point 1 empêche une fusion près d'un `JD`, à signaler) et 3 joints tracés ; rien hors des cinq fichiers ; aucune valeur du bâtiment A.

Dans ton résumé final, liste les points dont tu n'es pas sûr sans exécution. N'écris plus aucun fichier après ce résumé.

Ne lis pas et n'affiche pas `.env`. Termine par un résumé, les modifications, les résultats de tests et les problèmes rencontrés.
