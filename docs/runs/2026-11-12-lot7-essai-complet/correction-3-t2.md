# Correction 3 — tâche 2 du lot 7A (autorisée par l'utilisateur, D-058)

Lis `verdict-2.md` (passage 3) et **D-058** dans `docs/decisions.md`. Python reste inaccessible chez toi : ne le lance pas. Mêmes fichiers autorisés.

## Principe

Sur le vrai plan, la proximité d'un repère `JD` désigne une façade voisine, pas le voile de joint. **Les voiles de joint sont désignés par l'utilisateur** sur la fiche, par le verdict `joint` sur la ligne du voile. Les `voiles_joint` du brouillon restent une **proposition** affichée, jamais appliquée seule.

## Validation (`validation.py`)

1. Classe `joint` : **seulement** les voiles dont la ligne porte le verdict `joint`. Retire l'attribution par défaut des `voiles_joint` proposés.
2. **Trace et coupes calculées à la validation**, à partir des voiles confirmés `joint` : regroupe les voiles `joint` parallèles (2°) dont les axes sont à moins de 1,50 m l'un de l'autre et se recouvrent en projection ; pour chaque groupe, la trace est l'axe médian du groupe, prolongée à chaque bout jusqu'au premier voile gardé non parallèle traversé (borne de 30 m, sinon refus avec l'identifiant du groupe). Les voiles gardés non parallèles traversés par cette trace, à l'intérieur de ses bornes, sont coupés (morceaux `a`, `b`, `c`…, règle existante). **N'utilise plus `voiles_coupes` ni `trace` du brouillon** pour couper.
3. Un repère `JD` du brouillon sans aucun voile `joint` confirmé à moins de 3 m : listé dans `doutes_ouverts` avec le motif fixe « Repère JD sans voile de joint confirmé », sans bloquer.
4. Dans la fiche validée, `joints: [{id, voiles, trace, voiles_coupes}]` décrit les groupes confirmés.

## Brouillon (`sols.py`)

Garde la proposition, mais renomme `voiles_joint` en `voiles_joint_proposes` pour qu'aucun lecteur ne la prenne pour une décision ; mets le README à jour (comment marquer un voile de joint sur la fiche).

## Test du lot 1

Adapte `test_joints_prudence` : deux repères le long du même voile sont réunis en un joint (D-057) ; vérifie un joint et ses deux repères.

## Tests

- Voile marqué `joint`, croisant deux façades : trace sur son axe, les deux façades coupées, aucune autre.
- Deux voiles `joint` parallèles à 0,40 m : un seul groupe, trace médiane.
- Voile proposé dans `voiles_joint_proposes` mais sans verdict `joint` : reste de sa classe, aucune coupe.
- Repère `JD` sans voile `joint` confirmé : doute ouvert, validation réussie.
- Trace non bornée à 30 m : refus avec l'identifiant du groupe.

## Critères (mesurés par Claude)

Tous les tests passent. Sur le vrai RDC, avec un `decisions.csv` de travail où Claude marque V0011 en `joint` : lot `joints` = V0011 seul, coupes seulement des voiles traversés par l'axe de V0011 prolongé, aucune façade coupée par un repère.

Dans ton résumé final, liste les points dont tu n'es pas sûr sans exécution. N'écris plus aucun fichier après ce résumé.

Ne lis pas et n'affiche pas `.env`. Termine par un résumé, les modifications, les résultats de tests et les problèmes rencontrés.
