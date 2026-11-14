# Correction 1 — tâche 1 reprise du lot 7A

Lis d'abord `docs/runs/2026-11-12-lot7-essai-complet/verdict-1-v2.md` : résultats mesurés par Claude sur le vrai RDC. Python reste inaccessible chez toi : ne le lance pas. Décision nouvelle : D-056 dans `docs/decisions.md`.

## 1. Cages : anneau ouvert par une porte

Sur le vrai plan, la cage d'ascenseur n'est pas un anneau fermé de voiles : sa porte l'ouvre. Ferme un anneau de cage quand ses voiles se chaînent avec **au plus un écart** d'au plus `ouverture_max_cage` (configuration, défaut 1,30 m) entre deux extrémités, mesuré le long du côté manquant. L'écart est noté dans `ouvertures` de la cage. Toujours proposé, jamais décidé seul.

## 2. Indices de cage

- **Bloc** : un `INSERT` dont le nom contient un des `motifs_bloc_cage` (sous-chaîne, insensible à la casse et aux accents ; `ascensseur` doit répondre au motif `ASC`), et dont le point d'insertion est dans l'anneau ou à moins de 1 m de son contour. Note : le bloc du vrai plan est sur le calque `0` ; les blocs sont cherchés sur tous les calques.
- **Numérotation des marches** : au moins 5 textes entiers consécutifs (1, 2, 3…), alignés (écart à leur droite moyenne inférieur à 0,30 m) et régulièrement espacés (0,20 à 0,40 m), dans l'anneau ou à moins de 1 m : indice `dessin_escalier`. Les textes peuvent porter des codes de mise en forme MTEXT (`\pxqr;5`) : nettoie-les avant de lire le nombre.
- Garde l'indice des traits parallèles déjà écrit.

## 3. Limites de niveau (D-056)

Garde la proposition automatique près d'un texte de cote. Ajoute toujours au DXF de vérification un calque `LIMITE_NIVEAU` (vide s'il n'y a aucune proposition) et explique dans le README que l'utilisateur y trace la limite et sa cote pendant la validation. La lecture de ce tracé est pour la tâche 2 : ne l'écris pas ici.

## 4. Non-régression

Sans fusion (`longueur_max_baie` très petit), le vrai RDC donne **94 voiles au lieu des 96 du lot 1**, pour la même longueur, et **10 doutes « Plan d'extrusion » publiés au lieu de 4** pour les mêmes 44 entités écartées. Retrouve le comportement du lot 1 quand la fusion est désactivée, ou explique précisément l'écart dans ton résumé (quelle règle a changé et pourquoi elle est voulue). Ajoute un test de non-régression qui le fige sur un DXF synthétique.

## Tests à ajouter

- Anneau de 4 voiles avec une ouverture de 0,90 m sur un côté et un bloc `AscensSeur` au centre : cage, indices `["bloc"]`, `ouvertures` d'une entrée ; ouverture de 2 m : pas de cage.
- Anneau avec textes MTEXT `\pxqr;1` à `\pxqr;8` alignés, espacés de 0,28 m : indice `dessin_escalier`.
- Anneau sans indice : « Cage supposée : indice unique ».
- Calque `LIMITE_NIVEAU` présent dans le DXF de vérification même sans proposition.

## Critères d'acceptation (Claude les mesurera)

1. Tous les tests passent.
2. Vrai RDC : 3 joints tracés ; la cage d'ascenseur (autour du bloc `ascensseur`) proposée avec l'indice `bloc` ; l'escalier proposé s'il est entouré de voiles ; nombre de voiles et longueur rapportés.
3. Non-régression du point 4 réglée ou expliquée.
4. Aucune valeur du bâtiment A dans le code, les valeurs par défaut, les tests ou le README ; bibliothèque standard ; déterminisme ; rien hors des cinq fichiers.

Dans ton résumé final, liste les points dont tu n'es pas sûr sans exécution. N'écris plus aucun fichier après ce résumé.

Ne lis pas et n'affiche pas `.env`. Termine par un résumé, les modifications, les résultats de tests et les problèmes rencontrés.
