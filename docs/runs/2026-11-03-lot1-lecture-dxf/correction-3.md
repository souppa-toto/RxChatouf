# Correction 3 — Lot 1 (autorisée par l'utilisateur, D-021)

Tu ne peux pas lancer Python : Claude lancera tout. Relis soigneusement le code. Ne copie aucune donnée réelle. Termine tout travail, y compris celui des sous-agents, avant de répondre.

Si ce fil est nouveau pour toi, lis d'abord `docs/runs/2026-11-03-lot1-lecture-dxf/brief.md`, `correction-2.md`, `verdict.md` et `revue.md`, puis `src/lecture_plan/outil.py`, son `README.md` et `tests/test_lecture_plan.py`. Corrige le code existant, sans le réécrire.

## Constats établis par Claude sur le DXF réel

Géométrie décrite ici sans coordonnée réelle. Toutes les causes viennent de mesures de Claude.

- **Cause A, face tracée deux fois.** Un mur oblique a une face de 10 m, et en vis-à-vis à 20 cm exactement une ligne parfaitement parallèle, plus une seconde ligne presque superposée à celle-ci (angle de 0,06°, 0 à 1 cm d'écart). Cette seconde ligne passe pour une face intermédiaire : le bon appariement est rejeté. Elle ne donne elle-même aucun voile, car son écart de 19 à 20 cm n'est pas admis. Résultat : un vrai voile manque.
- **Cause B, trois faces espacées de 20 cm.** Lignes à 0, 20 et 40 cm sur toute la longueur. Un seul voile est retenu, et la face restante reçoit seulement un doute générique. Le plan ne permet pas de distinguer deux voiles accolés d'un mur de 40 cm : l'outil ne doit pas trancher.
- **Doutes :** 943 sur le plan réel, dont 542 portions de moins de 30 cm (médiane 3 cm), 112 répétées à 2 cm près sur des lignes superposées, 220 sur 227 doutes de face intermédiaire situés sur un voile retenu, 84 sur 97 doutes de voile très court situés sur un voile retenu.

## À corriger dans `src/lecture_plan/outil.py`

### 1. Faces superposées (cause A et constat élevé de `revue.md`)

Ajoute la clé de configuration `tolerance_superposition`, 0,012 m par défaut. Deux segments presque parallèles, à moins de cette distance aux deux extrémités de leur recouvrement, représentent la même face physique sur cette portion.

- Une face superposée à l'une des deux faces d'une paire n'est jamais une face intermédiaire pour cette paire.
- L'occupation est partagée entre faces superposées : une portion utilisée par un voile est occupée pour toutes ses copies. Dupliquer une face ne doit changer ni les voiles retenus ni les longueurs géométriques.
- Les handles de toutes les copies recouvrant le voile restent dans `handles_sources` et `sources`.
- Un voile n'est jamais formé de deux copies de la même face.

### 2. Trois faces (cause B)

Après la sélection des voiles, si une portion libre d'au moins `recouvrement_minimal` a pour seul vis-à-vis admis une face déjà occupée :

- ne crée pas de second voile ;
- crée un doute `à vérifier` portant le motif exact : « Face libre dont le vis-à-vis est déjà utilisé : mur double ou mur plus épais possible, à confirmer. », avec sa portion et ses handles ;
- passe en confiance `faible` le voile concerné, avec le motif ;
- ne crée pas de doute « sans vis-à-vis » ni « écart non admis » sur la même portion.

### 3. Fusion (constat élevé de `revue.md`)

Ajoute la clé `tolerance_fusion`, 0,005 m par défaut. Chaque voile conserve en interne les extrémités de ses portions d'origine. Avant une fusion, calcule l'axe résultant et vérifie que toutes ces extrémités, y compris celles des fusions précédentes, restent à moins de cette tolérance. Sinon, garde les voiles séparés. Ces données internes ne changent pas le format de `fiche_brouillon.json`.

### 4. Publication des sorties (constat moyen de `revue.md`)

Les quatre fichiers sont publiés ensemble ou pas du tout :

- écris-les dans des fichiers temporaires du dossier de sortie, et valide la relecture de `verification.dxf` avant toute publication ;
- publie avec `os.replace`, après avoir mis de côté les fichiers existants ;
- en cas d'échec, restaure les anciens fichiers et supprime tous les temporaires et copies : l'ancienne génération reste entière, avec une erreur claire et le code 2, sans trace d'exception ;
- continue de refuser les liens et le dossier source.

### 5. Réduction des doutes

Garde tous les vrais signaux, sans seuil arbitraire sur le nombre total.

- Applique à « Appariement ambigu : face intermédiaire » la soustraction des portions couvertes déjà faite pour « Écart non admis ».
- Pour « Écart non admis » et « Appariement ambigu : face intermédiaire », une portion restante de moins de `recouvrement_minimal` ne crée pas de doute : compte-la dans `evenements_comptes` et sa longueur dans le résumé.
- « Voile potentiel très court » : pas de doute si la position tombe sur un voile retenu ; un seul doute par position à 2 cm près.
- Un seul doute par portion physique et par motif : regroupe les copies superposées, en listant tous les handles et sources.
- Ne filtre jamais « Portion de structure d'au moins 0,50 m sans vis-à-vis retenu », sauf dans le cas du point 2, ni aucun doute bloquant.

### 6. Résumé

Compte une seule fois chaque face physique dans `longueur_structure_zone_utile`, `longueur_structure_couverte_par_voiles` et `longueur_structure_expliquee_faces_3_11`. Les parts utilisent ces longueurs dédoublonnées.

## Tests à ajouter (synthétiques)

- Faces à −0,16, 0, 0 et 0,20 m : mêmes voiles qu'avec une seule face à 0, avec les handles des deux copies, et mêmes longueurs au résumé.
- Mur de 20 cm plus une copie de face à 0,06° et 1 cm d'écart maximal : 1 voile, sans doute de face intermédiaire sur cette portion. La même ligne décalée de 2 cm reste une face distincte.
- Trois faces à 0, 20 et 40 cm : 1 voile en confiance `faible`, le doute du point 2, pas de second voile.
- Deux axes de 50 m à 0,1° au raccord : 2 voiles. Une série de portions dont chaque fusion passe mais dont la dérive cumulée dépasse la tolérance : pas de fusion complète.
- Échec simulé de `os.replace` sur le troisième fichier : les quatre anciens fichiers intacts, aucun fichier temporaire, code 2, sans trace d'exception.
- Portion de 3 cm d'écart non admis : pas de doute, compteur incrémenté. Portion de 1 m : doute. Voile très court sur un voile retenu : pas de doute.
- Face de 1 m réellement sans vis-à-vis : le doute reste présent.

Mets à jour le README, en retirant ce qui devient faux. Ne lis pas et n'affiche pas `.env`. Ne commite rien. Termine par un résumé, les modifications, les résultats de tests et les problèmes rencontrés.
