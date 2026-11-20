# Revue Codex — lecteur (redents) et comparateur (calage), tâche 10

Journal : `codex-revue-t10.log`. Verdict de Codex : **needs-attention**. Les deux constats ont été vérifiés par Claude et sont **confirmés**. La livraison est suspendue.

## 1. [élevé] Lecteur : un retour de redent peut être ajouté par-dessus un voile continu existant — CONFIRMÉ, PRÉSENT SUR LE RDC RÉEL

- Code : `src/lecture_plan/outil.py`, vers les lignes 1037 à 1047. Le filtre `local` ne retient que les voiles dont toutes les paires sources appartiennent aux traits du retour. Un voile continu qui fusionne le retour avec une autre paire échappe donc au contrôle `extends_existing`.
- Contre-exemple synthétique : montage `redent(1.55)`, plus `(4,0)-(4,5)` et `(4.2,0)-(4.2,5.2)`.
  - Résultat : voile de retour `[[4.1,-1.45],[4.1,0.1]]` superposé au voile continu `[[4.1,-1.35],[4.1,5.0]]`, sans aucun doute.
  - Script : `scratchpad/contre_exemple_redent.py`.
- **Sur le DXF réel du RDC**, la correction crée 2 superpositions qui n'existaient pas avant (`lecteur-avant` : 0, `lecteur-apres2` et `lecteur-apres4` : 2) :
  - V0003 et V0018 sont des retours de 3,50 m, classés « extérieur » ;
  - chacun est entièrement recouvert (3,4 m) par V0005, un voile de 16,5 m classé « à confirmer », sur le même axe.
  - Le R+1 n'a aucune superposition.

## 2. [moyen] Comparateur : une erreur locale de 10 cm fait refuser un calage pourtant juste — CONFIRMÉ

- Code : `tests/comparer_reference.py`, fonction `affiner_calage`. L'ajustement par moindres carrés prend toutes les paires à moins de 25 cm, sans écarter les valeurs aberrantes.
- Reproduction : 5 murs horizontaux et 1 vertical, translatés de (34 ; 145) ; un seul mur est déplacé de 0,10 m.
  - Résultat : calage **refusé**, 1 mur sur 6 concordant, exactitude 0 %.
  - Avec un déplacement de 0,50 m : calage appliqué, 5 murs sur 6, ce qui est correct.
- Sur S5 réel, le calage est appliqué. Mais un seul mur mal placé de quelques centimètres peut faire tomber toute la mesure à 0 %.

## Suite
Le lecteur a déjà épuisé ses deux corrections : la décision revient à l'utilisateur. Le comparateur n'a eu qu'une correction : il en reste une possible.

# Revue limitée des corrections 3 et 4 du lecteur — 2026-11-20

Journal : `codex-revue-t10f.log`. Verdict de Codex : **needs-attention**, un seul constat. Codex juge **justifiée** l'adaptation des trois tests à 10 cm.

## [moyen] Un voile existant sur l'axe du retour peut être remplacé — REPRODUIT par Claude, impact pratique faible

- Code : `src/lecture_plan/outil.py`, lignes 1046 à 1053. Un voile local dont le dépassement reste sous la marge (demi-épaisseur + tolérance) est exclu du contrôle de couverture, puis remplacé par le retour.
- Contre-exemple : `redent(1.55)` plus `RL0=(4,-1.55)-(4,0.2)` et `RL1=(4.2,-1.35)-(4.2,0.4)`. Le voile existant `(4.1,-1.35)-(4.1,0.2)` devient `(4.1,-1.45)-(4.1,0.1)`, sans doute (script : scratchpad `ce_revue_f.py`).
- Lecture de Claude : le brief de la correction 4 demandait de laisser le voile existant intact, donc le constat est fondé. Mais les 10 cm « perdus » en haut sont dans l'épaisseur de la façade A (de son axe à sa face extérieure), et les 10 cm gagnés en bas vont du nu de B à son axe. Le résultat est un raccord d'axe à axe, la convention que Revit applique de toute façon aux voiles raccordés. Ce cas n'apparaît pas sur les DXF réels : sur les deux étages, aucun voile n'est superposé, et les résultats sont ceux vérifiés dans `verdict-t10.md`.
