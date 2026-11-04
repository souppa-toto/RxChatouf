# Verdict — Lot 1

## Passage 1 : À CORRIGER

Contrôle par Claude le 2026-11-03, sur le code présent à 20:33.

- **Tests :** 15 lancés, 1 échec (`test_joints_prudence`). Codex a indiqué ne pas avoir trouvé Python : ses tests n'ont donc pas tourné de son côté.
- **Exécution sur le DXF réel :** 52 voiles, 0 joint, 2 731 doutes.
- **Conformes :** sorties identiques octet pour octet, source intacte, écriture refusée dans le dossier source.
- **Défauts :**
  1. 1 257 doutes « plan d'extrusion » : des normales presque égales à (0, 0, 1), comme (-1e-06, -1e-06, 1), sont rejetées, de même que (0, 0, -1).
  2. 0 joint : le plan contient 3 textes `JD` sur le calque `07 txt`, avec une normale de ce genre.
  3. Doutes sur tous les calques, loin de la zone utile : liste inutilisable pour une vérification humaine.
  4. Tous les voiles ont une confiance `faible`, et les orientations obliques du bâtiment créent des doutes.
  5. `.gitignore` contient le texte littéral `` `n ``.

## Passage 2 : À CORRIGER

Contrôle par Claude après la correction 1. Codex n'a toujours pas pu lancer Python.

- **Tests :** 25 lancés, 1 échec (`test_joints_prudence`).
- **Exécution sur le DXF réel :** 52 voiles, 3 joints, 483 doutes, 254,8 m d'axes. Sorties identiques, source intacte, écriture refusée dans le dossier source.
- **Défaut bloquant : rappel d'environ 50 %.** Mesure indépendante (`dxf_geom.py`) : environ 918 m de faces de structure ont leur plus proche vis-à-vis à 20 cm, et 100 m à 16 cm, soit environ 500 m d'axes attendus. Le rendu du plan montre de nombreux murs doubles non retenus, sans voile manifestement inventé. Cause principale : tolérance de parallélisme de 1e-7 dans `opposition`.
- **Faiblesse du critère du lot :** un seuil calculé sur les seuls voiles retenus pourrait conclure `continuer` avec la moitié des voiles manquants.

## Correction 2 : non exécutée

Codex s'est arrêté le 2026-11-03 sur sa limite d'usage, avec une reprise annoncée le 2026-11-04 à 01:26, sans avoir modifié de fichier. La correction reste à appliquer : `correction-2.md`. Le lot n'est pas accepté, et la revue finale n'a pas été lancée.

## Passage 3, après la correction 2 : ACCEPTÉ AVEC RÉSERVES

Contrôle par Claude le 2026-11-04. La reprise avec `--resume-last` a échoué (fil introuvable après `/clear`, aucun fichier modifié) : la correction a été exécutée dans un nouveau fil, avec un rappel du contexte en tête de `correction-2.md`. Codex n'a pas lancé Python.

- **Tests :** 38 lancés, 38 réussis, dont `test_joints_prudence`. Le seul test retiré est celui de 17 cm, remplacé à la demande du point 5.
- **Exécution sur le DXF réel :** 147 voiles (139 à 20 cm, 8 à 16 cm), 425,6 m d'axes, 3 joints, 943 doutes, aucun bloquant, 4 s. Sorties identiques octet pour octet, source intacte, écriture refusée dans le dossier source.
- **Rappel, mesure indépendante (`controle_residu.py`) :** faces sans doublons, échantillonnées tous les 5 cm : 956,3 m de faces ont un vis-à-vis direct de 16 ou 20 cm, soit environ 478 m d'axes, et 895,1 m sont sur un voile retenu. **Rappel par faces : 93,6 %**, contre environ 50 % avant. C'est une mesure géométrique, pas une vérité de terrain.
- **Ancien repère de 500 m :** surestimé, car il comptait les lignes superposées.
- **Rendu :** aucun voile manifestement inventé. Pas de chevauchement entre voiles parallèles.

### Réserves

1. **Voiles manquants :** 61,2 m de faces non couvertes, soit environ 30 m d'axes, dont une dizaine de zones de plus de 1 m : mur en deux côtés à l'extrémité est, deux murs de refend, un mur intérieur, un retour près de l'entrée. 59,4 m portent un doute, 1,8 m n'en portent aucun. Cause non recherchée.
2. **Liste de doutes trop longue :** 943 lignes, dont 542 portions de moins de 30 cm (médiane 3 cm). Pas de doublon strict par source et portion, mais 112 portions répétées à 2 cm près, sur des lignes superposées, et 97 doutes de voile très court, à 91 positions distinctes. 220 des 227 doutes de face intermédiaire tombent sur un voile retenu. Le point 6 est respecté à la lettre, sans rendre la liste vraiment exploitable. Le bilan ne dépend pas des doutes.
3. **Résumé :** `longueur_structure_couverte` (1 008 m) compte les sources superposées : à ne pas lire comme 2 × la longueur des axes (851 m). La part de 54 % sous-estime aussi le rappel.
4. **Classement :** aucun voile classé `intérieur` (brief : `extérieur` ou `à confirmer` selon les indices), 89 voiles sur 147 en confiance `faible`.
5. **Non vérifié :** ouverture de `verification.dxf` dans AutoCAD, exactitude métier des voiles. Seule la vérification de l'utilisateur peut trancher.

Les deux corrections prévues sont épuisées : ces réserves sont présentées à l'utilisateur, sans nouvelle correction.

## Revue finale : livraison suspendue

Revue Codex `needs-attention`, trois constats reproduits par Claude, sans effet mesurable sur le RDC actuel : voir `revue.md`. Une troisième correction demande l'accord de l'utilisateur.

## Passage 4, après la correction 3 (D-021) : ACCEPTÉ PAR CLAUDE, REVUE FINALE NON FAITE

Contrôle par Claude le 2026-11-04. Le lanceur de la correction a été coupé par manque de mémoire, mais Codex a terminé seul à 07:57 (`task_complete` dans son journal) : aucune relance. Codex n'a pas lancé Python.

- **Tests :** 49 lancés, 49 réussis. Une assertion modifiée, de 14 à 12 m, conforme au dédoublonnage demandé.
- **Exécution sur le DXF réel :** 99 voiles (92 à 20 cm, 7 à 16 cm), 443,2 m d'axes, 3 joints, 183 doutes, aucun bloquant. Sorties identiques octet pour octet, source intacte, écriture refusée dans le dossier source.
- **Rappel par faces (`controle_residu.py`) :** 96,9 % (926,3 m sur 956,3 m), mesure géométrique, pas une vérité de terrain.
- **Constats de `revue.md`, rejoués :** une face en double ne crée plus de second voile ; deux axes à 0,1° restent séparés ; un échec d'écriture conserve les quatre anciens fichiers, code 2, sans trace d'exception.
- **Plan réel :** écart maximal de 0,4 mm entre faces et axes, plus aucune paire de voiles côte à côte. Le mur de l'extrémité est est retrouvé.
- **`V0069` :** un seul handle, mais deux segments distincts d'une même polyligne fermée. Critère 5 respecté.

### Réserves

1. **Faces non couvertes :** 30 m, soit environ 15 m d'axes. 25,8 m portent le doute « Face libre » (quatre murs à trois faces, 0, 20 et 40 cm : mur double ou plus épais, à confirmer), 2,9 m aucun doute (surtout de petites portions aux angles).
2. **Doutes courts non publiés :** 214 portions de moins de 30 cm, 26,6 m au total, comptées au résumé seulement.
3. **Doutes restants :** 183, à relire.
4. **Non vérifié :** ouverture de `verification.dxf` dans AutoCAD, exactitude métier des voiles, jugement de l'utilisateur.

### Revue finale : à refaire

Lanceur coupé par manque de mémoire à environ 15:15, après une longue attente du réseau (87 messages « waiting for network »). Aucun résultat. Fichiers du lot inchangés. Livraison en attente de cette revue.

### Revue finale refaite

Terminée le 2026-11-04 : `needs-attention`, un constat élevé confirmé et un moyen non reproduit (`revue.md`). Livraison suspendue, décision de l'utilisateur attendue.

## Passage 5, après les corrections 4 et 4b (D-022) : ACCEPTÉ PAR CLAUDE AVEC RÉSERVES, REVUE `needs-attention`

Contrôle par Claude le 2026-11-04.

- **Correction 4 :** copie partielle corrigée, mais le plan réel a révélé une régression que les 56 tests ne voyaient pas : 11 voiles de moins de 2 cm et de faux reliquats. Codex a aussi écrit dans `STATUS.md` et `docs/decisions.md`, hors consigne ; texte retiré par Claude.
- **Correction 4b :** régression corrigée, fichiers de suivi non touchés.
- **Tests :** 64 lancés, 64 réussis. Trois lignes retirées du fichier de tests : marque d'encodage, fin de fichier, et une aide de test renforcée par le contrôle de la longueur minimale.
- **Exécution sur le DXF réel :** 96 voiles (89 à 20 cm, 7 à 16 cm), 443,45 m d'axes, 3 joints, 177 doutes, aucun bloquant, aucun voile de moins de 30 cm. Sorties identiques octet pour octet, source intacte, écriture refusée dans le dossier source.
- **Rappel par faces :** 96,9 % (926,7 m sur 956,3 m), mesure géométrique. 2,55 m de faces non couvertes sans doute.
- **Constats précédents, rejoués :** copie partielle, face en double, fusion et publication restent corrigés.
- **Revue limitée :** deux constats moyens, voir `revue.md`.

Réserves du passage 4 toujours valables, sauf les chiffres ci-dessus.

## Passage 6 : liste remplie par Claude, à la demande de l'utilisateur (D-025)

Copie : `sorties/lot1-rdc-controle-claude/liste_verification_claude.csv`. Liste vierge inchangée. Script : `controle_verdicts.py`, sans le code de l'outil.

- **Critères fixés avant l'exécution :** `exact` si les deux faces couvrent au moins 99 % de la longueur à ± 1 cm, avec une épaisseur admise et sans face intermédiaire ; `invente` si les faces couvrent moins de 50 % ; `faux` sinon ; `manquant` pour une face de vis-à-vis admis hors de tout voile, sur au moins 30 cm.
- **Résultat :** 96 `exact`, 0 `faux`, 0 `invente`, 5 `manquant`.
- **`bilan` :** `continuer`, 100 % de voiles exacts, rappel de 95,0 %, sans avertissement.
- **Manquants :** 6,85, 6,85, 5,30, 5,30 et 1,45 m. Les quatre premiers sont les murs à trois faces, comptés par prudence : un mur double ou plus épais reste possible. Sans eux, le rappel atteindrait 99 %.
- **Sensibilité :** 40 voiles volontairement faussés, 37 détectés. Les 3 autres (1 allongé, 2 déplacés) semblent tomber sur de vrais murs voisins, cause non vérifiée une à une.
- **À regarder :** 7 voiles ont une ligne de structure traversante, `exact` conservé. Six se trouvent sur le tracé de la longue ligne qui traverse le plan, à confirmer : `V0010`, `V0013`, `V0018`, `V0019`, `V0020`, `V0022`. Le septième est `V0033`.

### Limite principale

Ce résultat ne vaut pas vérification humaine. Le contrôle lit le même DXF et suit presque la même définition que l'outil, soit deux lignes à la bonne distance. Il confirme que l'outil a bien mesuré le plan, pas que chaque paire de lignes est réellement un voile. Il ne voit ni une cloison tracée sur le calque de structure, ni une erreur du plan, ni le sens métier, par exemple les deux courts murs à l'extérieur de la façade ouest. Les 100 % ne mesurent donc pas la fiabilité de la lecture au sens du lot.
