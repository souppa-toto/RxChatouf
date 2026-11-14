# Correction 4 — tâche 2 du lot 7A (autorisée par l'utilisateur, D-059)

Lis `docs/runs/2026-11-12-lot7-essai-complet/revue-t2.md`. Python reste inaccessible chez toi : ne le lance pas. Mêmes fichiers autorisés. Corrige ces deux points et rien d'autre.

## 1. Liste de décisions liée à son analyse (constat haut)

- `analyser` écrit dans `liste_verification.csv` une ligne finale `empreinte_brouillon;<sha256 du fiche_brouillon.json produit>` (colonnes restantes vides).
- `valider` exige cette ligne et refuse si elle manque ou si elle diffère du SHA-256 du brouillon passé en argument, avec un message qui dit de reprendre la liste de la dernière analyse.
- En plus, pour chaque ligne `voile`, `valider` compare `x1`, `y1`, `x2`, `y2` et `epaisseur` de la ligne à ceux du voile de même identifiant dans le brouillon, à 1 mm près (extrémités dans l'un ou l'autre sens) ; écart : refus avec l'identifiant.
- Test : deux brouillons aux mêmes identifiants mais aux géométries différentes ; la liste du premier est refusée avec le second.

## 2. Zone dessinée dans un bloc (constat moyen)

- Toute entité du calque `LIMITE_NIVEAU` trouvée dans la définition d'un bloc inséré (y compris imbriqué, quel que soit le calque de l'insertion) provoque un **refus explicite** : « Zone dessinée dans un bloc : redessinez-la directement dans le dessin, sur le calque LIMITE_NIVEAU. » Utilise le développement des blocs déjà fait par `lire_dxf`, ou parcours la section `BLOCKS`.
- Tests : `INSERT` sur le calque 0 dont le bloc contient une polyligne fermée et sa cote sur `LIMITE_NIVEAU` : refus ; même cas imbriqué sur deux niveaux : refus.

## Critères (mesurés par Claude)

Tous les tests passent ; sur le vrai RDC, une nouvelle analyse puis la validation avec sa liste réussissent ; la liste d'une analyse précédente est refusée.

Dans ton résumé final, liste les points dont tu n'es pas sûr sans exécution. N'écris plus aucun fichier après ce résumé.

Ne lis pas et n'affiche pas `.env`. Termine par un résumé, les modifications, les résultats de tests et les problèmes rencontrés.
