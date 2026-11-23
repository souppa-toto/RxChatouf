# Verdict : voiles de cage à la hauteur du niveau (D-074), 2026-11-22

**Exécutant : Fable** (D-071). Brief `hauteur-cage-t10.md`, correction 1 `correction-1-hauteur-cage-t10.md`. **Pas de revue indépendante** : revue Codex due après le 2026-11-25 20:37.

## Modifications (Fable)
- `validation.py` : `TOLERANCE_BORD_CAGE` (0,01 m), `parties_cage`, `cages_geometrie` ; `couper_voile` coupe un voile `interieur` au bord des cages confirmées (suffixes communs avec les joints, bout de moins de 0,30 m rattaché au voisin) ; `verifier_format` refuse un voile `cage` hors cage et un `interieur` dans une cage.
- `ContoursSols.cs` : les cloisons de cage (voiles `cage` absents des listes de bord) ne sont ni extrémités libres ni dans le réseau des cages (correction 1 : sinon la trémie ne retirait que le compartiment du repère).
- Tests Python (test D-070 réécrit, cinq ajoutés) et C# (trois ajoutés) ; `src/lecture_plan/README.md`.

## Vérifications (Claude)
- Première passe : 214 Python, 308/308 C#. Essai `essai-cage5` (scratchpad, non publié) : décisions de `RDC-travail-4` avec CM0001 bordée par V0041 V0048 V0050 **V0054**. Validation juste : V0048 coupé en (46,97 ; 51,57), V0050 en (51,13 ; 53,51), aux mêmes points que la référence ; V0051 à V0054 en `cage` ; `verifier-fiche` code 0, 0 doute ouvert. **Défaut** : sol 4 = 488,97 m², contour le long des cloisons → correction 1.
- Après correction 1 : diff relu, `verifier_lot7.ps1` **code 0** (214 Python, 310/310 C#). Fable a montré que les deux nouveaux tests échouent sans la correction.
- Calcul des sols de l'essai (DLL Core reconstruite, coordonnées de la fiche) : **4 sols, 0 extrémité libre, 0 signalement** : 48,08 / 166,33 / 451,91 / **477,80 m²** (485,15 avant D-074) ; le sol 4 est bordé par V0054 et V0050a, aucune cloison dans `VoilesBord`. Référence : 474,09 m². Dans Revit, prévoir environ +1 m² (raccord de V0046, voir S3 du 2026-11-22).

## Points notés
- Une ligne `cage` sur un voile hors de toute cage confirmée est désormais refusée à la validation (conséquence du contrôle demandé).
- `RDC-travail-3` et `RDC-travail-4` ne passent plus `verifier-fiche` (voiles intérieurs dans une cage) : utiliser `RDC-travail-5`.
- Limite : pour une cage proposée (contour au nu intérieur), un voile qui traverse un voile de bord est coupé au nu et non à l'axe.
- Cas non testé : une cloison qui servirait de cible au prolongement d'un voile de bord.

## Verdict
**ACCEPTÉ par Claude**, sous réserve de la revue Codex. Rien n'est commité, publié ni installé.
