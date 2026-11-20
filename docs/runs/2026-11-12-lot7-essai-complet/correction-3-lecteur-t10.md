# Lecteur DXF (tâche 10) — correction 3 : aucun retour de redent superposé à un voile existant (autorisée par l'utilisateur)

**Ton rôle :** exécutant ; Claude orchestre et vérifie. Pas de workflow, de revue ni de délégation.

## Constat (revue `revue-t10.md`, constat 1, vérifié par Claude)
Dans `src/lecture_plan/outil.py` (bloc des redents, vers les lignes 1025 à 1050), le filtre `local` ne retient que les voiles dont **toutes** les paires sources appartiennent à `evidence`. Un voile continu qui fusionne les traits du retour avec d'autres traits échappe donc au contrôle `extends_existing`. Le retour est alors ajouté par-dessus ce voile.

- **Synthétique** : montage `redent(1.55)` de `tests/test_lecture_plan.py`, plus `line('P0',(4,0),(4,5))` et `line('P1',(4.2,0),(4.2,5.2))`. On obtient le voile de retour `[[4.1,-1.45],[4.1,0.1]]` et le voile continu `[[4.1,-1.35],[4.1,5.0]]`, superposés, sans aucun doute.
- **DXF réel du RDC** :
  - avant la correction des redents, V0004 était un voile continu de 16,54 m (« à confirmer », sources `17E0 1896 1897 18D6 18D8`) ;
  - aujourd'hui, deux « retours » de 3,50 m (sources `17E0 1896 18D6` et `17E0 1897 18D6`) sont posés sur le même axe, aux deux bouts de ce voile, et en sont entièrement recouverts (3,4 m).
  - Le R+1 n'a aucune superposition.

## Correction demandée
1. Avant d'ajouter un voile de retour, vérifie qu'il ne chevauche, **même partiellement**, aucun voile déjà retenu :
   - même direction, à la tolérance d'écart latéral habituelle ;
   - recouvrement dans l'axe supérieur à la tolérance de contact.

   Peu importe les sources de ce voile, qu'il soit fusionné ou non.
2. En cas de chevauchement :
   - n'ajoute pas le retour ;
   - garde le voile existant intact, sans le découper ;
   - si le voile existant **recouvre entièrement** le retour, il porte déjà ce retour : n'émets aucun doute, car le raccord existe ;
   - sinon (recouvrement partiel), émets le doute « Retour de décrochement non reconnu : … » avec les handles du retour et ceux du voile chevauché.
   - Ne retire pas les voiles de façade.
3. Ne change rien d'autre. Tous les tests actuels doivent rester verts sans modification. Les sorties `analyser` du R+1 doivent rester identiques. Au RDC, le seul changement attendu est la disparition des deux retours superposés, avec la renumérotation qui en découle.
4. Tests à ajouter dans `tests/test_lecture_plan.py` :
   - le contre-exemple ci-dessus : un seul voile sur l'axe x = 4,1, et aucune paire de voiles superposés dans tout le résultat ;
   - un cas de recouvrement partiel : un doute, aucun voile superposé.
5. Mets à jour le passage sur les redents dans `src/lecture_plan/README.md`.

## Contraintes
- Python est refusé dans ton bac à sable : écris sans exécuter et relis soigneusement. Claude lance les tests et `analyser`.
- Ne touche qu'à `src/lecture_plan/outil.py`, `src/lecture_plan/README.md` et `tests/test_lecture_plan.py`.
- Aucune valeur propre au projet dans le code. Aucun commit.

Ne lis pas et n'affiche pas `.env`. Termine par un résumé, les modifications, les tests ajoutés et les problèmes rencontrés.
