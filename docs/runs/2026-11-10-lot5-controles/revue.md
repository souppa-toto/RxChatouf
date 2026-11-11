# Lot 5A — Revue Codex

## Tentative du 2026-11-10 : non aboutie

La revue finale (`adversarial-review`, lecture seule, portée : fichiers du lot 5A) a été lancée après le verdict du passage 2. **Elle s'est arrêtée sans résultat : limite d'usage de Codex atteinte**, réessai possible à partir du 2026-11-11 à 01:19 d'après son message. Aucun constat n'a été rendu ; seul un début de lecture figure dans la sortie.

**Aucune revue Codex ne couvre donc le lot 5A à cette date.** Le code a été vérifié par Claude seulement (`verdict.md`, passages 1 et 2). À refaire avant tout commit du code.

## Revue du 2026-11-11 : `needs-attention`

Revue relancée une fois le quota revenu, en lecture seule (compilations et essais non relancés par le relecteur). Quatre constats, tous jugés exacts par Claude à la lecture du code.

- **[élevé] `BIM-VOI-003` ignore les décalages** (`ControleLot.cs`) : un voile de 48,8 à 51,5 m avec un décalage haut de +3 m traverse deux niveaux sans être signalé.
- **[élevé] `DEM-CONTOUR` compare des ensembles de sommets** (`ControleLot.cs`) : deux contours de mêmes sommets et de formes différentes (20 et 18 m²) passent pour identiques.
- **[moyen] Hors lot comparé par identifiant seul** (`TraiteurLot5.cs`) : une trace périmée peut masquer un élément dessiné à la main si Revit réutilise un identifiant. Déduit du code, non reproduit dans Revit.
- **[moyen] Trace malformée** (`DepotLots.cs`) : une trace contenant un élément nul rend les deux outils indisponibles pour le document.

Aucun de ces cas ne s'est présenté pendant l'essai du 2026-11-10 (`essai.md`), dont les résultats restent valables. **Livraison suspendue.** Suite : correction 1 (`correction-1.md`), première des deux corrections admises par le workflow.

## Revue limitée après la correction 1 (2026-11-11) : `approve`

Portée : les quatre constats ci-dessus et leurs tests seulement. Verdict : aucun blocage, les quatre constats sont corrigés et couverts par les tests, aucune régression étayée sur les éléments valides ni sur les outils du lot 4. Revue statique : le relecteur n'a relancé ni compilation ni test (faits par Claude, `verdict.md`, passage 3). Reste à confirmer par l'essai de contrôle dans Revit.
