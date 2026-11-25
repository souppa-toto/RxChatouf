# Cadrage — revue Codex finale de D-069 à D-076 (2026-11-25)

**Objectif :** revue adverse, en lecture seule, des corrections faites par Claude et Fable pendant l'indisponibilité de Codex (D-071). Aucune modification de fichier.

**Plage :** `e7dda9b..d0ca185` (branche `etude/chatouf-revit`) : `d62bd0c`, `a1f0b17`, `589af3c`, `4920e99`, plus `d0ca185` (documentation seule).

**Fichiers de code concernés :** `src/lecture_plan/outil.py`, `sols.py`, `validation.py` ; `src/revit_addin/Chatouf.Revit.Core/ContoursSols.cs`, `FicheValidee.cs` ; `src/revit_addin/Chatouf.Revit.Addin/TraiteurLot7.cs` ; `tests/comparer_reference.py` et les tests associés.

**Critères d'acceptation (décisions dans `docs/decisions.md`, briefs et verdicts dans `docs/runs/2026-11-12-lot7-essai-complet/`) :**
- D-069 : voiles mixtes façade/cloison, prolongement à 1,75 × l'épaisseur, contours nettoyés avant découpe par zones (`correction-sols-t10.md`, `correction-2-sols-t10.md`, `verdict-sols-t10.md`, `revue-sols-t10.md` : les deux constats de la première revue doivent être corrigés).
- D-070 : cage déclarée à la main (`cage;CM…` dans le CSV de décisions), voile en partie cage (`cage-manuelle-t10.md`, `verdict-cage-manuelle-t10.md`).
- D-072 : la ligne du joint coupe le sol, ouvertures comprises (`joint-ligne-t10.md`, `verdict-joint-ligne-t10.md`).
- D-073 : le comparateur retrouve un voile continu sur plusieurs murs découpés de la référence, sans surestimer l'exactitude (`voile-continu-t10.md`, `verdict-voile-continu-t10.md`).
- D-074 : voiles de cage à la hauteur du niveau, coupés au bord de la cage (`hauteur-cage-t10.md`, `verdict-hauteur-cage-t10.md`).
- D-075 : extrémité au nu d'un voile non parallèle prolongée jusqu'à son axe, après la fusion des baies ; extrémités libres et déjà à l'axe inchangées (`raccord-axe-t10.md`, `verdict-raccord-axe-t10.md`).
- D-076 : aucun changement de code attendu (murs pleins à travers les portes).
- Règles de généralité : aucune valeur propre au projet (identifiants V00xx, coordonnées, épaisseurs du projet) dans le code.

**Points à chercher en priorité :** sol qui fuit ou se ferme à tort (contour non simple, fente, voile relié à tort) ; prolongement d'axe qui traverse un voile, coupe un joint ou crée un voile en double ; cage manuelle acceptée avec des voiles incohérents ou sans validation ; joint qui coupe un sol hors de son étendue ; comparateur qui compte deux fois la même longueur ou cache un excédent ; tolérances fixes fragiles ; régressions sur des cas déjà couverts par les tests.

**Tests de référence (lancés par Claude, pas par Codex) :** `verifier_lot7.ps1` code 0, 224 tests Python, 312/312 contrôles C#.

**Sortie attendue :** verdict, constats classés par gravité avec fichier et ligne, contre-exemple concret quand c'est possible.

Ne lis pas et n'affiche pas `.env`. Termine par un résumé, les modifications (aucune attendue), les résultats de tests et les problèmes rencontrés.
