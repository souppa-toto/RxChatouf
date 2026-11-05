# Lot 2 — Dépouillement des résultats

Date : 2026-11-05. Source : `Réponse Lot 2/Lot2.xlsx`, `C1.png` et `C2.png`, remplis par l'utilisateur dans Revit 2026.5. Référence : `docs/study/04-brique-5-moteur.md`.

**Lot clos avec trois réserves (D-028).** Les réponses précisées le 2026-11-05 sont notées ci-dessous.

Le plan n'a pas reçu de validation écrite : l'utilisateur a directement fait les contrôles.

## Confirmé par l'utilisateur dans Revit

| N° | Résultat |
|---|---|
| A1 | Empreinte conforme selon l'utilisateur. Claude a aussi calculé celle de la copie de ce PC : `39d3d49c…6999c2db` |
| A2 | Revit **2026.5** |
| A3, A4 | Conversion sans alerte (durée non notée), projet créé sans erreur |
| B1, B2 | `EC_VOILE_BA_16`, `_18`, `_20` : présents, 1 couche, 16, 18 et 20 cm |
| B3 | `EC_DALLE_BA_20`, `EC_DALLE_BA_25`, `EC_DALLE_DAP_16+5+2` : présents |
| C1, C2 | Noms relevés sur `C1.png` : `RDC Archi - PH SS1` à 0,00 m, `R+1 Archi - PH RDC` à 2,70 m, `R+2 Archi - PH R+1` à 5,40 m |
| D1 | `086EC_Clef ModeConstructif` : paramètre d'occurrence (réponse écrite « ou paramètre d'occurrence », lue comme « oui ») |
| D2 | Valeurs proposées, liste non relevée |
| E1, E3 | Duplication faite ; retour du mur vers `EC_VOILE_BA_20` et suppression du type `AI_` réussis |
| F1 | C'est bien le gabarit à utiliser |

## Écarts avec nos notes

| N° | Attendu | Réponse | Analyse |
|---|---|---|---|
| B5 | `EC_DALLE_BA_23` et `EC_DALLE_CSP_20` absents | « oui pour le premier, non pour le 2ème : mais EC_dalle_BA_20 existe » | **Précisé par l'utilisateur le 2026-11-05 : `EC_DALLE_BA_23` existe, `EC_DALLE_CSP_20` n'existe pas. Nos notes étaient fausses sur le premier.** La relecture du 2026-11-05 ne trouve aucune chaîne de ce nom, mais 1 317 blocs restent illisibles : l'extraction ne prouve donc pas une absence. Couches et épaisseur de ce type non relevées. L'épaisseur de 23 cm reste à confirmer par l'architecte (D-010, D-011) |
| B6 | `PLI DE DALLE` présent, famille de poutres | Non présente | **Nos notes étaient trompeuses.** La relecture trouve `PLI DE DALLE` comme valeur du paramètre : `bb_Poutres_086EC_Clef ModeConstructif = PLI DE DALLE`. Les chaînes `PLI DE DALLE: 1` et `: 2` restent inexpliquées. Pas de blocage pour l'essai : pli hors essai, posé à la main (D-011). À résoudre avant de poser un pli |
| E4 | `AI RDC`, `AI_NIV_NGF` présents, confusion à vérifier | Le gabarit ne contient pas et ne contiendra pas `AI_NIV_NGF` ; « AI » précédera uniquement ce que Chatouf modélise | Les chaînes `AI_NIV_NGF9`, `AI_NIV_REF9`, `AI RDC` sont bien dans le fichier, mais ne prouvent pas un élément existant. La réponse de l'utilisateur prime. Règle à inscrire aux décisions à la clôture du lot |

## Réponses à préciser

| N° | Manque | Pourquoi cela compte |
|---|---|---|
| C3 | Méthode précisée le 2026-11-05 : « j'ai modifié le paramètre élévation », donc les niveaux eux-mêmes. Base d'élévation et altitude des points toujours non relevées | `ajuster_niveaux` doit agir sur l'élévation des niveaux, et sur tous pour garder les écarts. Écrire cette valeur par l'API reste à essayer au lot 3 ou 4 |
| C4 | Réglé le 2026-11-05 : valeurs affichées justes (`C2.png`, ci-dessous), aucune alerte, vues regardées normales selon l'utilisateur | Aucun effet bloquant observé |
| E2 | Réglé le 2026-11-05 : aucune alerte, le mur s'affiche comme un mur `EC_` dans les vues et les filtres, selon l'utilisateur. Essai fait sur un mur seulement, pas sur un sol | Aucun effet bloquant observé sur le mur |
| B4 | Relevé le 2026-11-05 : `EC_DALLE_DAP_16+5+2` a **3 couches**. Épaisseur non donnée ; le nom donne 23 cm par addition | Va contre la règle « sols multicouches proscrits ». 16 + 5 + 2 = 23 cm, l'épaisseur lue sur la coupe du RDC : le type du RDC reste à confirmer auprès de l'architecte |
| B5 | Relevé le 2026-11-05 : `EC_DALLE_BA_23` a 1 couche. Épaisseur non donnée | Conforme à la règle sur les couches. Ce type est un candidat pour le sol du RDC |

## Constat de calcul

`C1.png` montre les niveaux avant réglage (RDC à 0,00 m), `C2.png` après réglage : RDC 48,80, R+1 51,50, R+2 54,20, conformes à D-011. Comparaison faite ligne par ligne : tous les niveaux sont décalés d'exactement +48,80 m, écarts conservés. La ligne `<multiples>` à 38,00 m correspond aux deux niveaux à −10,80 m de `C1.png` (`SS4 Archi - Fondations`, `Fondations Archi - Pieux`), regroupés par la nomenclature.

D-011 et EF-8 ne citent que trois niveaux, alors que les 18 ont bougé : à préciser dans `ajuster_niveaux` (C3).

Autres niveaux vus sur `C1.png`, absents de nos notes : `Acrotere` (29,90 m), `Toiture` (29,40 m), `Fondations Archi - Pieux` (−10,80 m), à la même altitude que `SS4 Archi - Fondations`.

## Conclusion

Seuil du cahier des charges : types, niveaux et paramètres confirmés, doublon `AI_` sans effet bloquant.

- **Types de voiles et sols à 20 et 25 cm, existence de `EC_DALLE_BA_23`, noms des niveaux, altitudes NGF affichées, paramètre, doublon `AI_` sans effet bloquant sur un mur :** confirmés.
- **Ouverts :** épaisseur relevée de `EC_DALLE_BA_23` et de `EC_DALLE_DAP_16+5+2`, ce dernier à 3 couches contre la règle des sols.
- **Type absent :** le pli de dalle, à examiner avec l'utilisateur comme le prévoit le seuil, sans effet sur l'essai d'après D-011.

Conclusion dans `rapport-lot2.pdf`, validée par l'utilisateur le 2026-11-05 : lot clos avec trois réserves (D-028). Le lot 3 demande une autorisation distincte.

## Avant le commit

Ne pas commiter `Réponse Lot 2/~$Lot2.xlsx`, fichier de verrou d'Excel. Il indique que le classeur était peut-être ouvert lors de la copie : vérifier que `Lot2.xlsx` est la version finale.
