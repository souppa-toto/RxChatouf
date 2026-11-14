# Correction 1 — tâche 2 du lot 7A

Lis `docs/runs/2026-11-12-lot7-essai-complet/verdict-2.md` : résultats mesurés par Claude sur la vraie fiche. Python reste inaccessible chez toi : ne le lance pas. Tu peux modifier `src/lecture_plan/outil.py`, `src/lecture_plan/sols.py`, `src/lecture_plan/validation.py`, `src/lecture_plan/README.md`, `tests/test_validation.py`, `tests/test_sols.py`, `tests/test_lecture_plan.py`. Rien d'autre.

## 1. Type choisi par épaisseur

Remplace les lignes `type;voile_<classe>;<nom>` par des lignes **par épaisseur** : `type;voile;<épaisseur en m>;<nom du type>` (colonnes `id` = `voile`, `x1` = épaisseur, `y1` = nom). Chaque voile gardé prend le type de son épaisseur, à 2 mm près. Un voile dont l'épaisseur n'a aucun type est refusé avec son identifiant et son épaisseur. Facultatif : `type;voile;<épaisseur>;<nom>;<classe>` (colonne `x2` = classe) pour un type propre à une classe, qui prime pour cette classe. L'ancienne forme est refusée avec un message qui donne la nouvelle. Dans la fiche validée, chaque voile porte son `type`, et `types` devient la table utilisée.

## 2. Paire de voiles du joint

Dans le brouillon (`sols.py`, `enrichir_joints`), garde la paire de voiles parallèles qui a servi à déduire la trace : `voiles_joint: ["V00xx", "V00yy"]` (vide si la trace vient de l'ancienne règle). À la validation, ces voiles prennent la classe `joint` par défaut, sauf verdict contraire sur la ligne du voile, et seulement si la ligne `joint` du CSV n'est pas `non`.

## 3. Coupes locales aux joints

Un joint ne coupe que les voiles qu'il traverse **près de lui** : calcule la corde locale du joint, de la position du repère `JD` projetée sur la trace jusqu'au premier voile **traversé de part en part** dans chaque sens, au-delà de la paire du joint ; `voiles_coupes` ne garde que les voiles coupés à l'intérieur de cette corde, bornes comprises. Mets aussi `trace` à cette corde locale (et non plus d'un bord à l'autre du bâtiment). Si la corde ne se ferme pas d'un côté, borne-la à 30 m et ajoute le doute fixe « Tracé du joint non borné ».

À la validation, un voile coupé par plusieurs joints est coupé à chaque point, dans l'ordre le long de son axe : `V0010a`, `V0010b`, `V0010c`… Chaque morceau de moins de 0,30 m est refusé avec son identifiant.

## Tests

- Voiles de 0,16 et 0,20 m avec deux lignes `type;voile` : chacun son type ; épaisseur sans type : refus ; ancienne forme `type;voile_exterieur;…` : refus avec le message.
- Bâtiment en U, joint dans une aile, façade de l'autre aile croisée par la droite prolongée du joint : cette façade n'est **pas** dans `voiles_coupes`.
- Joint en double mur : `voiles_joint` contient les deux voiles ; validés en classe `joint`, lot `joints` à 2 voiles.
- Un voile traversé par deux joints : trois morceaux `a`, `b`, `c`, extrémités sur les traces à ± 1 mm.

## Critères (mesurés par Claude)

Tous les tests passent ; sur la vraie fiche, le lot `joints` n'est plus vide, aucun voile n'est coupé loin d'un joint, et chaque voile a un type de sa propre épaisseur.

Dans ton résumé final, liste les points dont tu n'es pas sûr sans exécution. N'écris plus aucun fichier après ce résumé.

Ne lis pas et n'affiche pas `.env`. Termine par un résumé, les modifications, les résultats de tests et les problèmes rencontrés.
