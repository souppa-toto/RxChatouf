# Lecteur DXF (tâche 10) — retirer la correction 2, revenir à l'état de la correction 1 (décision de l'utilisateur)

**Ton rôle :** exécutant ; Claude orchestre et vérifie. Pas de workflow, de revue ni de délégation.

## Contexte
Lis `docs/runs/2026-11-12-lot7-essai-complet/verdict-t10.md`, sections « Correction 1 du lecteur » et « Correction 2 du lecteur ».
- La correction 2 (brief `correction-2-lecteur-t10.md`) est un échec : 2 tests échouent, et 21 (RDC) puis 18 (R+1) doutes parasites apparaissent.
- L'utilisateur a choisi de **revenir exactement à l'état obtenu après la correction 1** (brief `correction-1-lecteur-t10.md`). Les trois redents restants seront traités dans la fiche.

## Travail demandé
1. Dans `src/lecture_plan/outil.py`, retire **tout ce que la correction 2 a ajouté ou modifié**, et seulement cela. Cela comprend notamment :
   - le « contrôle final après la fusion des baies » qui produit le doute « Retour de décrochement non reconnu : traits reliant les faces, raccord des axes non résolu. » (vers la ligne 1286) ;
   - les « contacts intérieurs aux traits longs » ;
   - toute fonction ou tout paramètre ajouté pour ces deux points.

   Le comportement doit redevenir identique à celui de la fin de la correction 1.
2. Dans `tests/test_lecture_plan.py` :
   - retire les tests ajoutés par la correction 2 (dont `test_redent_contacts_interieurs_aux_traits_longs_signales` et `test_redent_une_face_prolongee_au_dela_du_contact_signalee`, à vérifier) ;
   - remets dans leur état de la correction 1 les tests qu'elle a modifiés (dont `test_redent_ambigu_conserve_voiles_et_facades`, à vérifier).
3. Dans `src/lecture_plan/README.md`, retire la partie ajoutée par la correction 2. Ajoute une courte limite connue : un redent dont une face est portée par un trait long aux bouts décalés, ou dont les faces se recouvrent de moins que `recouvrement_minimal`, peut rester sans voile de retour ni doute. Il est alors à traiter dans la fiche.
4. Liste dans ton résumé ce que tu as retiré, fichier par fichier.

## Contraintes
- Python est refusé dans ton bac à sable. Claude vérifiera que `analyser` sur les DXF réels redonne **exactement** les sorties de la correction 1.
- Ne touche à rien d'autre : ni `tests/comparer_reference.py`, ni `src/revit_addin`, ni `STATUS.md`, ni `docs/`.
- Aucun commit.

Ne lis pas et n'affiche pas `.env`. Termine par un résumé, les modifications, et les problèmes rencontrés.
