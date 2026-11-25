# Revue Codex finale de D-069 à D-076 (2026-11-25)

Journal : `revue.log` (`adversarial-review --base e7dda9b --scope branch`, gpt-6-astra). Verdict : **needs-attention**. Aucun fichier modifié par Codex. Aucun constat sur D-069, D-070, D-072, D-074.

Tests de référence relancés par Claude le même jour : `verifier_lot7.ps1` code 0, 224 tests Python, 312/312 contrôles C#.

## Constat 1 (moyen) — D-073 : une copie partielle d'un voile continu échappe aux doublons

`tests/comparer_reference.py:400-429`. Références [0,10] et [10,20] ; essai [0,10] et [0,20]. La référence 1 prend le mur court (`meme_forme`), la référence 2 le long (`voile_continu`). Les deux murs sont « utilisés » : 100 %, aucun doublon, aucun excédent, alors que 10 m de murs sont superposés.

**Vérifié par Claude :** le test `test_voile_continu_apres_meme_forme` (`tests/test_comparer_reference.py:401`) impose exactement ce résultat. Constat confirmé : la mesure peut surestimer l'exactitude. Impact sur S5 réel non mesuré.

## Constat 2 (moyen) — D-075 : une extrémité déjà sur un axe peut être prolongée

`src/lecture_plan/outil.py:505-518`. Rien n'exclut une extrémité déjà posée sur l'axe d'un autre voile. Si elle est aussi au nu d'un troisième voile, elle est prolongée.

**Vérifié par Claude** (script hors dépôt) : A=(-3,0)→(0,0), B=(0,0)→(0,3), C=(0,10;-3)→(0,10;0), épaisseur 0,20 → A finit à (0,10;0), sans doute signalé. Contraire à D-075 (« les extrémités déjà à l'axe ne bougent pas »). Géométrie du contre-exemple peu réaliste (C chevauche B), mais la règle n'est pas respectée.

## Suite

Correction autorisée par l'utilisateur, faite par Codex (`correction-1.md`), **ACCEPTÉE** par Claude (`verdict.md`), revue Codex de la correction : **approve** (`revue-correction-1.log`).
