# Brief — Lot 1 : lecture seule du DXF du RDC

## Objectif

Écrire un outil Python en ligne de commande qui lit le DXF ASCII du RDC du bâtiment A par calcul, sans Revit ni IA, et produit un brouillon de fiche, un DXF de vérification et une liste à cocher. L'outil sert à mesurer si la lecture des voiles est assez fiable pour continuer le projet. Il doit préférer signaler un doute plutôt que deviner.

Référence : `docs/spec/cahier-des-charges.html` (exigences EF-1 à EF-4, section 5 et section 6). Mesures d'exploration, non testées, à réutiliser comme idées et non à importer : `docs/study/03-brique-2-scripts/dxf_geom.py` et `dxf_final.py`.

## Fichiers concernés

- Créer `src/lecture_plan/` (paquet Python, avec un `README.md` court en français).
- Créer `tests/test_lecture_plan.py`.
- Ajouter `sorties/` à `.gitignore`.
- Ne modifier aucun autre fichier. Ne rien commiter.

## Contraintes

- Python 3.10 ou plus, **bibliothèque standard uniquement**, rien à installer.
- Aucun réseau, aucun sous-processus, aucun `eval`, aucune IA.
- Le dossier `..\Exemple plans` est en lecture seule et reste hors du dépôt. Ne copier aucune donnée réelle (plan, coordonnée, nom de projet) dans le code, les tests, le README ou la documentation.
- Refuser d'écrire dans le dossier du DXF source, et refuser une sortie qui remplacerait le fichier source.
- Résultat **déterministe** : même entrée, mêmes fichiers, octet pour octet, sans horodatage.
- Ne jamais inventer de valeur. Pas d'altitude, pas de type final, pas d'épaisseur de dalle.
- Code, messages et documents en français ; identifiants de code en anglais ou en français, de façon cohérente.

## Utilisation attendue

```text
python -m lecture_plan analyser <fichier.dxf> --sortie <dossier> [--config <fichier.json>]
python -m lecture_plan bilan <liste_verification.csv>
```

Exécution avec `PYTHONPATH=src`. Une configuration par défaut donne : calque de structure `BDA-Structure` ; calques complémentaires `BDA-Isolant`, `BDA-Cloison`, `BDA-cloisons`, `02 - cloisons` ; épaisseurs de voile admises 0,16, 0,18 et 0,20 m ; tolérance d'épaisseur 0,012 m ; recouvrement minimal 0,30 m ; longueur minimale de segment 0,30 m ; zone utile `[-50 ; 200]` en X et en Y. Toutes ces valeurs sont modifiables par la configuration.

## Traitement

1. **Lecture DXF :** paires code et valeur, sections `HEADER`, `BLOCKS` et `ENTITIES`. Entités `LINE`, `LWPOLYLINE` (segments droits, fermeture, renflements signalés en doute), `ARC` et `CIRCLE` (ignorés pour les voiles, comptés), `INSERT` imbriqués (translation, rotation, échelle, base du bloc, calque `0` hérité), `TEXT` et `MTEXT`. Ignorer l'espace papier. Conserver le handle (code 5). Compter chaque type non pris en charge dans le résumé, sans l'ignorer silencieusement.
2. **Unités :** lire `$INSUNITS`. Les coordonnées attendues sont en mètres. S'il indique une autre unité, ou s'il est absent et que les épaisseurs ne confirment pas le mètre, créer un doute bloquant.
3. **Voiles :** apparier les segments parallèles du calque de structure, en vis-à-vis, dont l'écart est une épaisseur admise. Un voile a un axe, une longueur égale au recouvrement réel et une épaisseur mesurée. Fusionner les voiles colinéaires de même épaisseur seulement s'ils se touchent à 1 cm près, sans traverser une ouverture. Éviter les doublons et choisir l'appariement le plus proche quand plusieurs conviennent.
4. **Mur extérieur 20 + 3 + 11 :** retenir la couche de 20 cm comme voile. Ne pas transformer les écarts de 3 ou 11 cm en voiles.
5. **Classement :** proposer `extérieur`, `intérieur` ou `à confirmer`, avec une confiance `forte` ou `faible` et le motif. `extérieur` seulement si le vis-à-vis 3 cm et 11 cm ou le calque d'isolant le soutient ; sinon rester prudent.
6. **Doutes :** chaque doute a un identifiant, une gravité (`bloquant` ou `à vérifier`), un motif, une position et les handles sources. Au minimum : écart non admis entre 0,10 et 0,40 m ; segment de structure d'au moins 0,50 m sans vis-à-vis ; renflement ; géométrie hors zone utile ; orientation non orthogonale faible confiance ; voile très court (moins de 0,30 m). Bloquants : fichier illisible, calque de structure absent, unité incohérente, aucun voile trouvé.
7. **Joints de dilatation :** repérer les textes valant `JD`, seuls ou en mot, et lister pour chacun les voiles à moins de 2 m. Ne pas décider du tracé : créer un doute `à vérifier` à confirmer sur la fiche.
8. **Sols et niveaux :** non traités par ce lot. La fiche indique `sols: []`, `niveaux: []` et une remarque explicite.

## Sorties, dans `--sortie`

- `fiche_brouillon.json` : `statut: "brouillon"`, nom de fichier et SHA-256 de la source, unités, configuration, résumé, `voiles` (`id`, axe, longueur, épaisseur, classement, confiance, motif, handles sources), `joints`, `doutes`, `sols`, `niveaux`. Tous les identifiants sont stables (`V0001`, `D0001`, `J0001`) après un tri géométrique.
- `verification.dxf` : DXF ASCII lisible par AutoCAD, sans bloc, avec les calques `LOT1_SOURCE_STRUCTURE`, `LOT1_VOILE_RETENU`, `LOT1_VOILE_AXE`, `LOT1_DOUTE`, `LOT1_JOINT`, `LOT1_ID`. Il superpose les segments sources et les rectangles des voiles retenus, avec l'identifiant écrit. Valider qu'il se relit par le lecteur de l'outil.
- `liste_verification.csv` : UTF-8 avec BOM, séparateur `;`, ouvrable dans Excel. Une ligne par voile (`id`, coordonnées, longueur, épaisseur, classement, confiance, motif) et par doute ou joint, plus les colonnes vides `verdict` et `remarque`. Valeurs de `verdict` pour un voile : `exact`, `faux`, `invente`. Prévoir, en fin de fichier ou dans le README, comment ajouter un voile manquant avec le verdict `manquant`.
- `resume.txt` : comptages, types ignorés, doutes par gravité, et rappel que rien n'a été vérifié.

## Commande `bilan`

Lire la liste remplie et calculer sur les voiles retenus : part de voiles `exact`, nombre de `faux`, `invente` et `manquant`, voiles sans verdict. Conclure selon les seuils du cahier des charges : au moins 90 % et aucun voile inventé non signalé : `continuer` ; de 70 à moins de 90 % : `reexamen` ; moins de 70 % : `arret_ou_changement_de_methode`. Tout `invente` empêche `continuer`. Sans verdict complet : `incomplet`, sans conclusion. Afficher les manquants à part.

## Critères d'acceptation

1. La commande `analyser` fonctionne sur un DXF synthétique et produit les 4 fichiers.
2. Sur le mur synthétique 20 + 3 + 11, seul le voile de 20 cm est retenu.
3. Un bloc imbriqué avec rotation, translation et échelle donne les bonnes coordonnées à 1 mm près.
4. Un écart de 15 cm crée un doute, pas un voile. Un segment sans vis-à-vis crée un doute, pas un voile.
5. Aucun voile n'est créé sans deux segments sources identifiés par leurs handles.
6. Une unité incohérente, un calque absent, un fichier vide ou corrompu donnent un doute bloquant ou une erreur claire, sans trace d'exception Python.
7. Le DXF source n'est jamais modifié, ni écrasé. Écrire dans son dossier est refusé.
8. Deux exécutions donnent des sorties identiques octet pour octet.
9. `verification.dxf` se relit par le lecteur, et chaque voile retenu y apparaît.
10. La commande `bilan` couvre les 4 conclusions, y compris `incomplet` et le blocage par `invente`.

## Tests attendus

`tests/test_lecture_plan.py`, avec `unittest`, des DXF synthétiques créés dans un dossier temporaire et aucune donnée réelle. Commande :

```text
PYTHONPATH=src python -m unittest discover -s tests -v
```

## Consignes finales

Ne lis pas et n'affiche pas `.env`. Termine par un résumé, les modifications, les résultats de tests et les problèmes rencontrés.
