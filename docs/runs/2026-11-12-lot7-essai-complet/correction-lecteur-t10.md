# Correction du lecteur DXF (tâche 10) — retours des décrochements de façade (autorisée par l'utilisateur)

**Ton rôle :** tu es l'exécutant. Claude orchestre déjà `/codex-workflow` et vérifiera ton travail ; ne lance pas ce workflow toi-même, ne lance pas de revue, ne délègue pas. Fais seulement la modification décrite ici.

## Constat
Lis `docs/runs/2026-11-12-lot7-essai-complet/essai-t10.md`, sections « S1, S2, S3 — 20:22 » et « Captures de l'utilisateur et mesure des trous ».
- Fiche `RDC-travail-1` (lue de `C:\Users\sabin\Desktop\Toufik AI\Projet VSCODE\00 - WIP\Exemple plans\dxf\2026.10.30_BON-A-RDC.dxf`, configuration `sorties/lot7-fiches/config-batiment-a.json`) : le réseau des 27 voiles extérieurs a 25 extrémités libres, aucun sol possible.
- Ces extrémités forment 11 paires de voiles de façade **parallèles**, décalés de travers de 0,50 m (6), 1,55 m (2), 3,50 m (2) ou 3,20 m (1), qui se recouvrent de 0,20 m dans l'axe : le **retour perpendiculaire du décrochement** (redent) manque dans la fiche, donc dans Revit (captures de l'utilisateur).
- Ces retours **sont dessinés** sur `BDA-Structure`. Exemple relevé par Claude autour de V0003/V0010 (vers x=14,67 ; y=54,97) : façade haute de 7,1-7,8 m finissant vers (14,41-14,49 ; 54,48-54,96), façade basse partant de (14,82-14,89 ; 54,78-55,25), et cinq traits de **0,500 m** perpendiculaires à la façade sur `BDA-Structure` qui relient les faces : (14,414;54,482)-(14,817;54,778), (14,437;54,636)-(14,840;54,931), (14,444;54,678)-(14,847;54,973), (14,487;54,957)-(14,890;55,253) en double. Autour de V0038/V0040 : traits de 1,550 m (37,805;53,584)-(38,460;52,179), (37,951;53,531)-(38,606;52,126), (37,991;53,516)-(38,646;52,111), (38,284;53,432)-(38,939;52,027). Autour de V0001/V0003 : traits de 3,500 m, par exemple (9,821;60,744)-(12,643;62,814) et (10,296;60,671)-(13,118;62,741). Le décrochement est un **ressaut des faces** de la façade : chaque face de la paroi multicouche (structure, isolant) fait le même ressaut. Les traits du retour ont tous la même longueur, celle du décalage.
- Le lecteur (`src/lecture_plan/outil.py`, `geometrie`) ne produit aucun voile, ni aucun doute, pour ces retours. `recouvrement_minimal` et `longueur_minimale_segment` valent 0,30 m : la longueur seule n'explique pas l'oubli. Trouve la vraie raison dans le code (appariement des faces, intervalles déjà « utilisés » par la façade, opposition, choix parmi plusieurs couches, etc.) et explique-la.

## Correction demandée
1. Faire produire par le lecteur le **voile de retour** d'un décrochement de façade quand ses deux faces (deux traits parallèles du calque de structure, perpendiculaires aux deux voiles de façade, écartés d'une épaisseur admise par la configuration) sont trouvés et que ce voile relie les deux voiles de façade. Son axe va d'un axe de façade à l'autre ; son classement et son épaisseur suivent les règles existantes (pas de règle propre au projet).
2. Si les traits du retour existent mais qu'aucune paire de faces ne peut être choisie sans ambiguïté, produire un **doute** explicite (« retour de décrochement non reconnu », avec position et handles), jamais un voile inventé.
3. Ne rien changer au reste : les autres voiles, joints, cages et doutes du RDC et du R+1 doivent rester identiques, sauf effet direct et expliqué des retours ajoutés (par exemple un voile de façade raccourci ou découpé à la rencontre).
4. Tests unitaires dans `tests/` (au format existant, DXF synthétiques) : décrochement de 0,50 m avec paroi multicouche → un voile de retour, réseau fermé ; décrochement de 1,55 m → idem ; traits de retour ambigus → doute, pas de voile ; façade droite sans décrochement → inchangé.
5. Mets à jour `src/lecture_plan/README.md`.

## Contraintes
- Python est refusé dans ton bac à sable : écris le code et les tests sans les exécuter ; Claude lancera les tests, `analyser` sur les DXF réels (RDC et R+1) et le calcul des sols. Relis soigneusement ton code (syntaxe, noms).
- Ne touche pas à l'add-in (`src/revit_addin`), ni à `STATUS.md`, ni à `docs/`, ni aux fiches publiées.
- Aucune valeur propre au projet dans le code (pas de coordonnées, de noms de calques ou de longueurs du bâtiment A).
- Aucun commit, aucune installation.

Ne lis pas et n'affiche pas `.env`. Termine par un résumé, la cause trouvée, les modifications, les tests ajoutés et les problèmes rencontrés.
