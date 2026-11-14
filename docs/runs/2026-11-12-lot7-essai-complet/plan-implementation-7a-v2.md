# Lot 7A — Outils restants : plan d'implémentation, version 2

> Remplace `plan-implementation-7a.md` (version 1, conservée pour la trace) à partir de la tâche 1. Révision demandée par D-051 et D-052. **Rien n'est lancé tant que l'utilisateur n'a pas validé cette version.** Exécution par `/codex-workflow`, une tâche à la fois ; Python et .NET sont exécutés par Claude, pas par Codex (mémoire « Codex sans Python »).

**Objectif :** créer le RDC du bâtiment A depuis une fiche validée avec des outils **génériques**, valables pour un autre projet sans changer le code : voiles d'abord, puis sols et trémies **calculés à partir des voiles posés dans Revit**.

## Ce qui change par rapport à la version 1

| Version 1 | Version 2 | Raison |
|---|---|---|
| Contours de sols déduits du DXF par grille | **Supprimé.** Les sols sont calculés dans Revit à partir des voiles extérieurs posés (nu intérieur) | Échec sur le vrai plan (`verdict-1.md`) ; D-051 |
| Lecture du DXF du R+1 pour sa dalle | **Supprimée.** La dalle du R+1 se calcule à partir des mêmes voiles extérieurs | Les voiles extérieurs montent au-dessus de cette dalle (EF-9) |
| Altitudes 48,80 / 51,50 / 54,20 dans le code | **Supprimées.** La fiche nomme les niveaux, choisis à la validation parmi ceux de la maquette | D-052, règle 1 |
| Calque `BDA-Structure` par défaut | **Plus de défaut** : calques réglés par un fichier de configuration du projet | D-052, règle 1 |
| Écriture autorisée sur `ESSAI_LOT4` et `ESSAI_LOT5` seulement | Réglage de l'add-in : documents autorisés à l'écriture, par défaut `ESSAI_*` | D-052, règle 1, et ES-4 conservé |
| Voiles de façade coupés à chaque baie | **Fusion des voiles alignés à travers les baies** | Votre référence a des façades continues ; sinon elles comptent comme manquantes |
| — | Classe de voile **`cage`** (escalier, ascenseur) pour les trémies | Règle de l'utilisateur du 2026-11-13 |

## Règles de généralité (s'appliquent à toutes les tâches)

- Aucune valeur propre à un projet dans le code ni dans les valeurs par défaut : altitude, nom de niveau, nom de calque, nom de type, nom de fichier. Elles viennent de la fiche validée, de la maquette (`lire_contexte`) ou d'un fichier de configuration du projet.
- Les tests utilisent des noms et des valeurs synthétiques, jamais ceux du bâtiment A.
- Le savoir métier (quel voile borde un sol, d'où vient une trémie) est écrit dans le skill `bim-sols` du coffre ; le code applique la classe portée par la fiche.

Les autres contraintes globales et les points de revue de la version 1 restent valables, sauf mention contraire.

---

### Tâche 1 (reprise) : lecteur de DXF

**Fichiers :** `src/lecture_plan/outil.py`, `src/lecture_plan/sols.py` (supprimé ou réduit à ce qui sert), `README.md`, tests.

1. **Retirer** le calcul des contours de sols par grille, les champs `sols` et `aretes_non_recalees`, le calque `SOL` du DXF de vérification, la constante des niveaux et les champs `niveaux` remplis d'office. `--etage` devient une simple étiquette libre, facultative.
2. **Garder** : traces des joints et `voiles_coupes`, `groupes_doutes` à motifs fixes, lignes `groupe` du CSV, calque `JOINT_TRACE`, `version_fiche: 2`.
3. **Configuration obligatoire du projet** : `calque_structure` et `calques_complementaires` n'ont plus de valeur par défaut ; sans fichier `--config`, refus avec un message qui dit quoi renseigner. Un exemple de configuration générique est donné dans le README, sans nom du bâtiment A. Les tests passent leur propre configuration.
4. **Fusion à travers les baies** : deux voiles retenus de même épaisseur (à 2 mm), colinéaires (axes à 1 cm et 0,2°), séparés d'un intervalle d'au plus `longueur_max_baie` (configuration, défaut 3,50 m), deviennent un seul voile. L'intervalle est noté dans `baies: [{debut, fin}]` du voile fusionné. Aucune fusion à travers un joint (`voiles_coupes`) ni si un autre voile retenu croise l'intervalle. Doute fixe « Baie supposée : voiles alignés réunis » regroupé, décision `confirmer_voile`.
5. **Proposition de cages (D-054)** : un anneau fermé de voiles retenus (axes chaînés à une demi-épaisseur près), d'aire intérieure comprise entre `aire_min_cage` et `aire_max_cage` (configuration, défauts 2 et 30 m²), est examiné avec deux autres indices : **texte** à l'intérieur ou à moins de 1 m (motifs réglables `motifs_texte_cage`, défaut `ASC`, `ESC`, `ESCALIER`, `ASCENSEUR`, insensibles à la casse et aux accents) ; **dessin d'escalier** à l'intérieur (au moins 5 traits parallèles de longueur voisine, espacés régulièrement de 0,20 à 0,35 m, ou bloc dont le nom répond aux motifs réglables `motifs_bloc_cage`). Proposé en classe `cage` si l'anneau a au moins un autre indice ; sinon proposé avec le motif fixe « Cage supposée : indice unique ». Chaque proposition liste ses `indices`. Doute fixe « Cage supposée : à confirmer » ; jamais décidé seul.
6. **Proposition de limites de décalage de niveau** : pour chaque texte de cote reconnu comme altitude (motif numérique générique signé, jamais une valeur fixe), la ligne du calque de structure la plus proche qui relie deux voiles est proposée dans `limites_niveau: [{id, trace, texte, cote}]`, avec le doute fixe « Limite de décalage de niveau supposée ». Rien n'est découpé ici.

**Critères (mesurés par Claude) :** tests verts ; vrai RDC avec une configuration de projet écrite par Claude hors du code : 3 joints tracés, nombre de voiles après fusion rapporté et comparé aux 95 murs de la référence, longueur cumulée rapportée et comparée aux 506 m, cages proposées listées, limite autour du texte −0,65 proposée.

### Tâche 2 : fiche validée

Comme la version 1, avec ces changements :
- `niveaux` : `{bas, haut}` par **nom**, renseignés dans `decisions.csv` par l'utilisateur (lignes `niveau;bas;<nom>`), vérifiés plus tard par l'add-in contre la maquette ; aucune altitude dans la fiche.
- Classes de voile : `exterieur`, `interieur`, `joint`, `cage`. Une cage proposée non confirmée reste `à confirmer` et n'entre dans aucun lot.
- `dalle_superieure_m` donnée par l'utilisateur (ligne `dalle;superieure;0.20`), jamais par défaut.
- `limites_niveau` confirmées avec leur décalage (ligne `limite;L0001;+0.30`), **et limites tracées par l'utilisateur (D-056)** : `valider` lit en plus le DXF de vérification rendu par l'utilisateur (option `--verification <dxf>`) ; chaque polyligne du calque `LIMITE_NIVEAU` devient une limite, avec le texte de cote le plus proche sur ce calque (décalage par rapport au niveau bas, signé) ; une polyligne sans texte est refusée avec son identifiant.
- Voiles dont l'axe est dans une zone décalée : `decalage_bas` égal au décalage de la zone.
- **Sols décrits sans contour** : `sols: [{lot: "sols-<niveau>", niveau, type, decalage_m, limites: [ids]}]`. Le contour sera calculé par l'add-in.

### Tâche 3 : `creer_lot` pour les voiles

Comme la version 1 pour `voiles-essai`, `voiles-reste`, `joints`, avec : lot `cages` ; garde de document par réglage `documents_ecriture` (liste de motifs, défaut `ESSAI_*`) au lieu des noms en dur ; niveaux de la fiche cherchés par nom dans la maquette, refus clair si absent.

### Tâche 4 (nouvelle) : sols calculés à partir des voiles posés

**Cœur, sans Revit : `Chatouf.Revit.Core/ContoursSols.cs`.**
- Entrée : segments de voiles `{axe début, axe fin, épaisseur, classe}` relus dans la maquette par `UniqueId` depuis les traces des lots de la fiche (ce qui a été réellement posé, pas la fiche).
- **Graphe planaire** des axes des voiles `exterieur` et `joint` : coupure aux intersections, sommets fusionnés à la plus grande demi-épaisseur près, extrémités libres prolongées jusqu'à l'axe le plus proche si l'écart est inférieur à une épaisseur.
- **Faces bornées** du graphe (cycles minimaux). Une face d'aire inférieure à `aire_min_sol` (réglage, défaut 1 m²) ou de largeur inférieure à 0,50 m (l'espace d'un joint) est écartée.
- **Contour au nu intérieur** : chaque arête de la face est décalée vers l'intérieur de la demi-épaisseur de son voile ; sommets = intersections des droites décalées voisines.
- **Trémies** : mêmes calculs sur les voiles `cage`, au **nu intérieur des voiles de cage** (confirmé, D-053), attachées à la face qui les contient.
- **Limites de niveau** confirmées : la face est coupée par la trace ; le morceau du côté du texte reçoit le décalage de la limite.
- Sortie : contours fermés, sens trigonométrique, trémies, surfaces, et la liste des voiles qui bordent chaque sol. Une face non fermée est signalée avec ses extrémités libres, jamais inventée.

**Add-in : lot `sols-<niveau>` de `creer_lot`.** Refus tant que les lots de voiles `voiles-essai`, `voiles-reste` et `joints` de la fiche ne sont pas `cree` avec un contrôle sans `erreur` (EF-11). Un sol par face, type et décalage de la fiche, structurel, une transaction par lot, trace complète. Le même calcul sert au sol du RDC et à la dalle du niveau supérieur : seul le lot change.

**Tests (cœur) :** rectangle, plan en L, plan en U, deux ailes séparées par un joint en double mur, cage intérieure (une trémie), cage contre une façade, limite de niveau traversante, voile intérieur ignoré, extrémité libre de 5 cm prolongée, extrémité libre de 2 m signalée, épaisseurs différentes sur deux façades. Tous avec des valeurs synthétiques.

### Tâches 5 à 7 : inchangées

Réserves dues (rejeu vérifié, face peinte, règles BIM-VOI-006/007 et BIM-SOL-004/005, D-042) ; types `AI_` et `promouvoir_types` ; `lire_elements` et `comparer_reference.py` (104 éléments, D-049).

### Tâche 8 (Claude, sans Codex) : coffre BIM

Skill `bim-sols` : méthode « sols après les voiles », contour au nu intérieur des voiles extérieurs, trémies depuis les cages, limites de niveau confirmées sur la fiche. Skill `bim-voiles` : classe `cage` et fusion à travers les baies. Commit local du coffre.

### Tâches 9 et 10 : scripts et essai sur Revit 2027

Comme les tâches 7 et 8 de la version 1. Le scénario sur la fiche réelle enchaîne voiles, joints, cages, puis le sol du RDC et la dalle du R+1. Installation dans Revit 2027 sur accord de l'utilisateur.

---

## Questions à trancher, une à la fois

1. **Trémie d'une cage :** le trou de la dalle suit-il le nu intérieur des voiles de cage ?
2. **Repérage des cages :** tranché (D-054) : anneau fermé de voiles, dessin d'escalier et textes, combinés.
3. **Zone basse :** la limite proposée près du texte −0,65 est confirmée sur la fiche, et les voiles de la zone prennent un décalage bas de +0,30. Est-ce bien ainsi que vous l'avez modélisée ?

## Limites assumées

- La dalle du R+1 calculée à partir des voiles du RDC donnera trois grands sols, alors que votre référence en compte cinq : deux sols du R+1 seront probablement comptés manquants (2 sur 104).
- Le calcul des sols dans Revit est nouveau, écrit par Codex sans exécution : Claude exécutera les tests après chaque passe. La géométrie, plus simple que celle du DXF (lignes nettes d'épaisseur connue), réduit ce risque sans l'annuler.
- La lecture du DXF reste propre au format de l'architecte par sa configuration : la lecture générale des plans (PDF, images) est un chantier après le lot 7 (D-052).
