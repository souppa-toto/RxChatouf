# Verdict : correction des sols, tâche 10 (D-069)

Consigne : `correction-sols-t10.md`, puis `correction-1-sols-t10.md`. Journaux : `codex-correction-sols-t10.log`, `codex-correction1-sols-t10.log`.

## Passe 1 : À CORRIGER
- `verifier_lot7.ps1` code 0 (197 tests Python, 293/293 C#).
- Fiche réelle `RDC-travail-2`, hors Revit, DLL Core recompilée : 2 sols (48,08 et 1 125,67 m²), 0 extrémité libre (contre 1 sol de 48,08 m² et 9 extrémités avant).
- Défaut : le grand contour a 53 sommets, dont 20 alignés, et 2 côtés de moins de 1 mm (0,039 mm). L'adaptateur l'aurait refusé (`ShortCurveTolerance`).
- Hors consigne : Codex a écrit D-069 dans `docs/decisions.md` et une section dans `STATUS.md`. Contenu exact, gardé et relu par Claude.

## Passe 2 (correction 1) : ACCEPTÉ
- `verifier_lot7.ps1` code 0 : 197 tests Python, **296/296 contrôles C#**, six compilations, scripts de poste, coffre.
- Fiche réelle : 2 sols, **0 extrémité libre**, 0 signalement. Petit sol de 48,08 m² à 4 sommets, identique à l'avant. Grand sol de 1 125,67 m² à 31 sommets, aucun aligné, côté le plus court 0,50 m.
- Comparaison au sol dessiné par l'utilisateur (élément 4158781, 1 107,13 m²) : **chacun des 31 sommets calculés coïncide avec un sommet de l'utilisateur (écart 0,000 m)**. Seuls manquent les 4 sommets de l'encoche (V0048, V0050, V0053), soit 18,54 m², que l'utilisateur identifie le 2026-11-21 comme une **trémie ou cage**. C'est une question de fiche, pas de calcul : il faut la déclarer comme cage dans une nouvelle fiche.
- Écarts de l'utilisateur sur les voiles (V0045, V0059/V0065) : reproduits par le prolongement à 1,75 × l'épaisseur.
- Non testé : création dans Revit avec la nouvelle DLL (non installée).

## Revue Codex : needs-attention (2 constats moyens sur les zones), voir `revue-sols-t10.md`

## Passe 3 (correction 2) : ACCEPTÉ
- Codex s'est arrêté sur sa **limite d'utilisation** (reprise le 2026-11-25) après ses modifications et une compilation réussie, mais avant son résumé. Claude a vérifié l'état laissé.
- Le nettoyage est fait une seule fois par face de sol (`NettoyerFace`, après `Decaler`, avant la découpe par les zones) et par face de trémie. Les bords sont reconstruits (réunion des `Ids`, plus grande épaisseur). Le nettoyage par partition est retiré.
- Les deux contre-exemples de la revue sont en tests : découpe minuscule écartée par `SOL-ECARTE` sans exception ; ressaut de 3 mm sans fente, frontière identique des deux côtés, BIM-SOL-007 conforme.
- `verifier_lot7.ps1` code 0 : 197 tests Python, **298/298 contrôles C#**, six compilations, scripts de poste, coffre. Les lignes « ÉCHEC » du journal sont les cas négatifs attendus des tests de poste.
- Fiche réelle : résultat identique à la passe 2 (2 sols de 48,08 et 1 125,67 m², 0 extrémité libre, côté le plus court 0,50 m, 31 sommets qui coïncident avec ceux de l'utilisateur).
- **Revue finale non faite** : Codex est indisponible jusqu'au 2026-11-25. Non testé dans Revit.
