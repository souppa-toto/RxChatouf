# Correction 1 du lecteur DXF (tâche 10) — retours de redents

**Ton rôle :** tu es l'exécutant. Claude orchestre `/codex-workflow` et vérifie ; ne lance ni workflow, ni revue, ni délégation.

## Constat de Claude (vérifié)
Lis `docs/runs/2026-11-12-lot7-essai-complet/verdict-t10.md`, section « Correction du lecteur (retours de redents) ». Tests : 172 OK. Mais sur les DXF réels (`Exemple plans/dxf/2026.10.30_BON-A-RDC.dxf` et `...-R+1.dxf`, configuration `sorties/lot7-fiches/config-batiment-a.json`) :
1. **Voiles supprimés quand le retour finit en doute.** Dans `geometrie`, `removed.update(id(w) for w in local)` précède la branche du doute. R+1 : le voile (62,551;65,303)-(66,572;56,678), 9,52 m, ne garde que 0,60 m ; couverture de structure 947,2 → 927,9 m.
2. **Doutes parasites.** 21 doutes « Retour de décrochement non reconnu » au RDC, 27 au R+1, la plupart avec un seul trait source, loin de tout redent (ex. RDC (19,10;61,85), (20,85;59,17), (22,51;55,55)). Un trait isolé sans partenaire n'est pas un retour ambigu.
3. **Redents réels non résolus.** R+1 : V0038 (38,69;52,02) et V0040 (38,22;53,51) parallèles, décalés de 1,55 m (doute vers (38,45;52,77), 2 sources) ; V0024 (27,32;37,30) et V0029 (27,72;37,59), décalage 0,50 m. Les traits du retour y sont dessinés en plusieurs couches et parfois en double.

## Correction demandée
1. Quand un retour finit en doute, ne supprime ni ne modifie aucun voile existant : sortie identique à l'avant-correction pour cette zone, plus le doute.
2. Produis le doute seulement si au moins deux traits parallèles candidats existent pour ce redent et qu'aucun choix unique n'est possible ; un trait seul ne produit rien de nouveau. Un seul doute par redent (par paire d'extrémités de façade), avec tous les handles.
3. Pour les redents du point 3, trouve pourquoi le choix est ambigu (copies en double, couches isolant/structure formant plusieurs paires admises, conflit entre propositions…) et résous-le **par une règle générique** si elle existe : par exemple, préférer la paire dont l'épaisseur est celle des deux voiles de façade raccordés, traiter les traits superposés comme une seule face. Si aucune règle sûre, garde le doute et explique pourquoi.
4. Tests unitaires synthétiques : retour ambigu → voiles adjacents inchangés ; trait isolé entre deux voiles parallèles → aucun doute nouveau ; retour multicouche avec traits en double → un voile ; non-régression des tests existants.
5. Mets à jour `src/lecture_plan/README.md` si le comportement décrit change.

## Contraintes
Python refusé dans ton bac à sable : Claude lance les tests et `analyser`. Ne touche ni à `src/revit_addin`, ni à `STATUS.md`, ni à `docs/`, ni aux fiches. Aucune valeur propre au projet dans le code. Aucun commit.

Ne lis pas et n'affiche pas `.env`. Termine par un résumé, les causes trouvées, les modifications, les tests ajoutés et les problèmes rencontrés.
