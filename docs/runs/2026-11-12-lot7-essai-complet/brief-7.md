# Brief — Lot 7A, tâche 7 : `lire_elements` et `comparer_reference.py`

Exécution par Claude (D-064), revue Codex le 2026-11-18. Source : tâche 6 de `plan-implementation-7a.md` (numérotée 7 dans le plan v2), section 4 de `plan.pdf`, D-048, D-049.

## `lire_elements {categorie?, limite?, apres?}` (C#, lecture seule)

- Aucune garde de nom ni d'écriture : lit n'importe quel document ouvert, y compris en lecture seule (scénario S4 sur `REFERENCE_RDC.rvt`). Seulement dans la compilation d'essai.
- `categorie` : `murs`, `sols` ou `tous` (défaut) ; `limite` : 1 à 2000 (défaut 500) ; `apres` : identifiant entier. Aucun autre argument.
- Mur droit : `id, categorie, type, niveau_bas, decalage_bas_m, niveau_haut (null si sans contrainte), decalage_haut_m, hauteur_m, epaisseur_m, debut{x_m,y_m}, fin{x_m,y_m}, structurel`. Sol : `id, categorie, type, niveau, decalage_m, epaisseur_m, surface_m2, boucles [[{x_m,y_m}…]]` (boucles fermées reconstituées par chaînage, sens conservé). Mur courbe, sol incliné ou déformé, lecture impossible : `{id, categorie, illisible: true, motif}`.
- Repère interne du projet, mètres, arrondi au dixième de millimètre. Tri par identifiant ; `suivant` = dernier identifiant de la page s'il en reste, sinon `null` ; `total` toujours donné.
- Core `Comparaison.cs` : enregistrements, arrondi, arguments, pagination, chaînage des boucles — testés sans Revit.

## `tests/comparer_reference.py` (Python, seul calcul de l'exactitude)

`python tests/comparer_reference.py <reference.json> <essai.json> [--fiche <fiche>] [--exclure-petits-sols NIVEAU SURFACE_M2]… --sortie <rapport.json>`. Entrées : sorties de `lire_elements` (objet avec `elements`, ou liste).

- **Mur retrouvé** : murs de l'essai de même épaisseur (± 0,01), mêmes niveaux, décalages à ± 0,01, colinéaires (angle ≤ 0,2°, distance latérale ≤ 0,01) ; leur couverture de l'axe ≥ 99 % de la longueur, extrémités de la couverture à ± 0,01 de celles du mur de référence. Découpage non pénalisé.
- **Joint (deux formes)** : à défaut, un ou plusieurs murs parallèles de l'essai, mêmes niveaux et décalages, dont l'emprise réunie (faces extérieures) est celle du mur de référence à ± 0,01, chacun couvrant l'axe comme ci-dessus. Forme notée `deux_murs` et signalée.
- **Sol retrouvé** : type équivalent, même niveau, décalage ± 0,01, surface à 1 %, distance maximale entre les contours (toutes boucles) ≤ 0,01.
- Types : `AI_X` ≡ `X`. Écart de type sur un mur retrouvé : `ecarts_regles`.
- **Exclusions** (D-049) : sols d'un niveau donné de surface inférieure au seuil, listés dans `exclus`, hors dénominateur.
- **Inventés** : éléments lisibles de l'essai qui ne servent à aucune correspondance ; avec `--fiche`, ceux qui ne sont pas non plus dans la fiche (mur : voile de la fiche de même épaisseur, extrémités à ± 0,01 ; sol : lot de sols de même niveau et type équivalent).
- Sortie : `exactitude {retrouves, total, taux}`, `exclus`, `retrouves`, `manquants` (avec l'écart le plus proche), `inventes`, `illisibles`, `ecarts_regles`.

## Tests

Python (`tests/test_comparer_reference.py`) : référence contre elle-même (100 %, zéro inventé) ; contre un fichier vide (0 %, zéro inventé) ; mur de 20 m contre deux murs de 10 m (retrouvé) ; mur décalé de 1,1 cm (non retrouvé) ; mur retourné (retrouvé) ; couverture de 98 % (manquant) ; sol à 0,5 % de surface près (retrouvé) ; sol décalé de 2 cm (manquant) ; `AI_` équivalent ; joint à deux murs ; exclusion des petits sols ; inventé avec et sans fiche. C# : sérialisation d'un mur et d'un sol, arrondi, arguments, pagination, chaînage des boucles, aiguillage.

## Critères

Six compilations sans avertissement, contrôles console et tests Python réussis, `lire_elements` absent de la DLL normale.
