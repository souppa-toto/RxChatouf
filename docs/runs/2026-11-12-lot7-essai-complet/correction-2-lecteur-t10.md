# Correction 2 du lecteur DXF (tâche 10) — redents silencieux (dernière correction)

**Ton rôle :** exécutant ; Claude orchestre et vérifie. Pas de workflow, de revue ni de délégation.

## Constat de Claude (vérifié après ta correction 1)
Tests Python OK ; régression de couverture corrigée ; doutes parasites supprimés. Voir `verdict-t10.md`, « Correction 1 du lecteur ». Restent trois redents réels **silencieux** : deux voiles de façade parallèles, extrémités décalées en travers et alignées dans l'axe, sans voile de retour **ni doute** :
- RDC (`2026.10.30_BON-A-RDC.dxf`) : V0047 extrémité (44,03;40,56) et V0051 extrémité (44,87;39,24), décalage 1,55 m.
- R+1 (`2026.10.30_BON-A-R+1.dxf`) : V0011 (20,83;68,52) et V0022 (23,65;70,59), décalage 3,50 m.
- R+1 : V0025 (27,32;37,30) et V0030 (27,72;37,59), décalage 0,50 m.
(Identifiants de la sortie actuelle d'`analyser` avec `sorties/lot7-fiches/config-batiment-a.json`.) Les mêmes redents sont reconnus ailleurs (ex. RDC V0018 3,50 m, V0009 0,50 m), ou signalés en doute au R+1 (ex. (38,45;52,77)).

## Correction demandée
1. Trouve, pour chacun des trois cas, à quelle étape le redent est perdu (contacts non trouvés avec les faces des voiles, voile de façade absent des `anchors`, filtre `inward`, `offset`, trait de retour sur un autre calque, traits du retour déjà consommés par un autre voile, etc.). Tu peux lire le DXF (texte) pour les traits voisins ; Claude a un script qui en liste : demande-lui une liste si nécessaire dans ton résumé plutôt que deviner.
2. Corrige par une règle générique pour qu'un tel redent donne soit le voile de retour (si non ambigu), soit un doute explicite. **Aucun redent silencieux** lorsque deux voiles de façade parallèles ont des extrémités décalées en travers de plus d'une épaisseur et alignées dans l'axe à une épaisseur près, et que des traits du calque de structure relient leurs faces.
3. Garde tout ce que la correction 1 a obtenu (aucune suppression de voile en cas de doute, pas de doute pour un trait isolé, couverture non réduite).
4. Tests synthétiques reproduisant la cause trouvée.

## Contraintes
Python refusé dans ton bac à sable : Claude lance tests et `analyser`. Ne touche ni à `src/revit_addin`, ni à `STATUS.md`, ni à `docs/`, ni aux fiches. Aucune valeur propre au projet dans le code. Aucun commit.

Ne lis pas et n'affiche pas `.env`. Termine par un résumé, les causes trouvées pour chacun des trois cas, les modifications, les tests ajoutés et les problèmes rencontrés.
