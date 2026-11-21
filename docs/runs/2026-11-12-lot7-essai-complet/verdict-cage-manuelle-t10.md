# Verdict : cage déclarée à la main (D-070), 2026-11-21

**Exécutant : Claude**, par exception choisie par l'utilisateur (« 2 ») : Codex est bloqué par sa limite d'utilisation jusqu'au 2026-11-25 à 20:37 (`codex-cage-manuelle-t10.log`). Brief : `cage-manuelle-t10.md`. **Pas de relecture indépendante** : revue Codex due après le 2026-11-25.

## Modifications

- `src/lecture_plan/validation.py` :
  - une ligne `cage;CM0001;x1;y1;x2;…;verdict=oui` déclare une cage absente du brouillon. `x1` et `y1` donnent un point dans la cage, `x2` la liste des voiles de bord.
  - `cage_manuelle` construit le plus petit anneau des axes listés autour du point. Les axes sont prolongés jusqu'à 1,75 fois leur épaisseur et les bouts pendants sont retirés.
  - la cage sort au format actuel (`id`, `voiles`, `portions_bord`, `contour`) et la classe des voiles ne change pas.
  - cas refusés : voile inconnu ou exclu, voile hors de l'anneau, point hors de tout anneau, verdict autre que `oui`, identifiant autre que `CMnnnn`, ligne en double.
- `src/revit_addin/Chatouf.Revit.Core/ContoursSols.cs` :
  - `CageSol` porte `Voiles`, et les voiles intérieurs listés entrent dans le réseau des cages ;
  - le contrôle « bord de cage » accepte ces voiles ;
  - rien ne change pour les cages sans liste.
- `FicheValidee.cs` : `CagesPourSol` lit `voiles`.
- Tests :
  - `tests/test_validation.py` : cage manuelle avec voiles mixtes, puis 7 cas de refus ;
  - `Lot7Sols.cs` : cage bordée en partie par des voiles intérieurs, avec deux voiles dans la cage, et le même cas sans liste, qui doit sortir en `SOL-CAGE`.
- README : `src/lecture_plan/README.md` (tableau du CSV) et `src/revit_addin/README.md` (cages).

## Vérifications

- `verifier_lot7.ps1` code 0 : 199 tests Python, 299/299 contrôles C#, six compilations.
- Essai de fiche `RDC-travail-3` dans le scratchpad, **non publié** : décisions de `RDC-travail-2` plus la ligne `cage;CM0001;47.3;54.6;V0041 V0048 V0050 V0053;…;oui`.
  - `valider` et `verifier-fiche` réussissent ;
  - contour de la cage sur les axes : 17,45 m² ;
  - lots inchangés (5 voiles en essai, 69 dans le reste, 0 dans le lot des cages) ; 3 doutes ouverts.
- Calcul des sols avec la DLL Core compilée, en passant par `FicheValidee.Lire` et `CagesPourSol` :
  - 2 sols (48,08 et **1 109,91 m²**), **0 extrémité libre, 0 signalement** ; côté le plus court 0,50 m.
  - Seuls les 4 sommets de la cage diffèrent du sol dessiné (0,20 et 0,28 m) : trémie au nu intérieur de la cage (D-063), et non côté logements.

## Verdict

**ACCEPTÉ par Claude**, sous réserve de la revue Codex. Rien n'est commité, publié ni installé.

## Constat non traité

On ne sait pas pourquoi le lecteur DXF n'a pas proposé cette cage. C'était le point C du brief, prévu en lecture seule : il reste à examiner.
