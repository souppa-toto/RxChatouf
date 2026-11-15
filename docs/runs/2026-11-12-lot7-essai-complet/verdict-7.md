# Verdict — tâche 7 (`lire_elements` et `comparer_reference.py`), 2026-11-15

# Passage 1 — écrit et relu par Claude (D-064)

Cadrage : `brief-7.md`. Tests écrits d'abord (échec constaté), puis le code.

| Fichier | Changement |
|---|---|
| `Core/Comparaison.cs` (créé) | `PointM`, `MurLu`, `SolLu`, `ElementIllisible`, `PageElements` ; arrondi au dixième de millimètre ; arguments (`categorie`, `limite` 1 à 2000, `apres`) ; pagination triée ; chaînage des boucles (refus d'une boucle ouverte, discontinue ou ramifiée) |
| `Core/Outils.cs` | `lire_elements` aiguillé vers le lot 7 |
| `Addin/TraiteurLot7.cs` | `lire_elements` avant toute garde d'écriture ; relecture des seuls éléments de la page ; mur courbe, sol incliné ou déformé, contour courbe : illisible |
| `Addin/CatalogueLot7.cs` | Définition de `lire_elements` (lecture seule) |
| `tests/comparer_reference.py` (créé) | Exactitude selon la section 4 du plan : murs (découpage non pénalisé), joints en deux murs, sols, `AI_` équivalent, exclusions, inventés avec ou sans fiche, illisibles, écarts de règles |
| `tests/test_comparer_reference.py` (créé) | 20 tests, dont les quatre du point de revue 6 |
| `tests/.../Lot7Lecture.cs` (créé), `Lot7.cs` | 6 tests |
| `tests/revit_addin/verifier_lot5.ps1` | `lire_elements` ajouté au contrôle d'isolation des DLL |
| `src/revit_addin/README.md` | Section « Lecture des éléments et mesure d'exactitude » |

Défauts trouvés pendant l'écriture et corrigés : un mur seul de 18 cm « retrouvait » une référence de 20 cm par la règle d'emprise (réservée maintenant à au moins deux murs) ; hauteur non comparée pour un mur sans contrainte haute ; sol exclu reproduit par l'essai compté comme inventé ; recherche de l'écart le plus proche des sols trop coûteuse (limitée aux trois sols les plus proches).

**Résultats :** `verifier_lot5.ps1` : six compilations sans avertissement, isolation des DLL sur 9 noms, **236 contrôles console sur 236**, script de poste réussi. Tests Python : **155 sur 155**. Mesure de durée sur 95 murs et 24 sols synthétiques : 4,4 s (identique), 9,1 s (sols décalés).

**ACCEPTÉ sous réserve de la revue Codex du 2026-11-18** (D-064).

## Réserves

1. Pas de revue indépendante : écrit et relu par Claude seul.
2. `lire_elements` non essayé dans Revit : ordre des boucles de l'esquisse, détection d'un sol incliné par la boîte englobante, `Wall.Width` sur des murs non basiques (tâche 10).
3. Avec `--fiche`, un sol est « dans la fiche » dès qu'un lot de même niveau et de type équivalent existe : les contours de sols sont calculés par l'outil et absents de la fiche. Approximation à signaler au rapport du lot 7.
4. La distance entre contours est mesurée par échantillonnage tous les 2 cm : écart possible de l'ordre du dixième de millimètre près de la tolérance.
5. Les écarts de règles ne couvrent que le type et le caractère structurel des murs retrouvés ; niveaux et décalages sont des conditions de correspondance.
