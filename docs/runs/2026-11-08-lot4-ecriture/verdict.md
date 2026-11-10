# Verdict de Claude — Lot 4

## Passage 1 : À CORRIGER (défauts mineurs)

Contrôles lancés par Claude sur le travail de Codex :

| Critère | Résultat |
|---|---|
| 1. Compilation net8 et net10, avec et sans `-p:Ecriture=true` | 4 compilations, 0 avertissement, aucune DLL Revit en sortie |
| 2. Compilation normale | Aucun des quatre noms d'outils dans les DLL normales ; tous présents dans les DLL d'essai |
| 3. Tests console | 79 sur 79, dont les 59 existants |
| 4. Interdits | Aucun `Save` ; deux `new Transaction`, dans `TraiteurLot4.cs`, sous `#if ECRITURE` |
| 5. Script | Analyse PowerShell sans erreur, BOM présent |

Relecture du code : conforme au brief. Défauts relevés, à corriger avant le poste (`correction-1.md`) :

1. `Line` libérée juste après `CurveLoop.Append`, dont la référence ne garantit pas la copie : boucle peut-être invalide.
2. Sens des boucles non normalisé : la trémie est un risque déjà identifié du lot.
3. Refus d'annulation pour un élément dépendant, sans dire lequel : un aller-retour sur le poste pour rien.
4. Reprise impossible après une correction : une trace existante répond `rejeu`.

Dossier résiduel de Codex `tests/revit_addin/verification/` (4 fichiers de compilation, contrôlés) : retiré par Claude.

**Non vérifié :** rien n'a tourné dans Revit.

## Passage 2 : ACCEPTÉ, sous réserve de l'essai sur le poste

Après `correction-1.md`, contrôles relancés par Claude : 4 compilations sans avertissement, 79 tests sur 79, tests du script PowerShell réussis, aucun nom d'outil d'écriture dans les DLL normales. Les quatre points sont corrigés, relus dans le code (boucles conservées, contour antihoraire et trémies horaires, détail des éléments hors lot, action `Reinitialiser` par renommage). Les créations, trémies et annulations restent à essayer dans Revit.

## Passage 3 : ACCEPTÉ, sous réserve de l'essai sur le poste

Après `correction-2.md`, qui traite les deux constats de `revue.md`. Contrôles relancés par Claude : 4 compilations sans avertissement, 81 tests sur 81, tests du script réussis, analyse PowerShell sans erreur, aucun nom d'outil d'écriture dans les DLL normales. Relu dans le code : paramètres d'occurrence modifiables dans le relevé, relecture après `Commit` avec repli journalisé, limites de 200 sommets et 20 trémies avant matérialisation, étape *Commentaires* dans le scénario 10. La relecture après validation et la détection des *Commentaires* restent à confirmer dans Revit.

## Passage 4 : ACCEPTÉ, sous réserve de l'essai sur le poste

Après `correction-3.md` (D-035). Contrôles relancés par Claude : 4 compilations réussies, aucun nom d'outil d'écriture dans les DLL normales, 87 tests sur 87, tests du script réussis. Le premier lancement de `verifier_lot4.ps1` a donné 66 échecs `UnauthorizedAccessException`, sans rapport avec le code : le dossier `bin/lot4/essais`, ignoré par git, a été créé par le compte isolé de Codex et reste illisible pour le compte de l'utilisateur ; les tests ont été relancés avec une sortie dans le dossier temporaire de Claude. Relu dans le code : nouvelle admission limitée à un sol, classe exacte `Element`, sans catégorie, hors types, métadonnées relevées avant suppression ; le refus reste identique pour tout le reste ; réponse complétée par `dependants_internes` ; logique du scénario 9 inchangée. L'annulation d'un sol reste à essayer dans Revit.

## Passage 5 — Corrections 4 et 4b : cible Revit 2027 (2026-11-10, D-036)

**Verdict : ACCEPTÉ.** Contrôles relancés par Claude, pas seulement annoncés par Codex.

- **Compilations :** six sur six sans avertissement ni erreur (quatre pour 2026, inchangées ; deux pour 2027 en `net10.0-windows`, références aux DLL locales de Revit 2027, aucun paquet). Aucune `RevitAPI*.dll` en sortie.
- **Tests console :** 87 sur 87, lancés avec une sortie hors dépôt. Dans `verifier_lot4.ps1`, la même étape échoue (21 sur 87, `UnauthorizedAccessException`) à cause du dossier `bin/lot4/essais` du compte isolé de Codex : défaut d'environnement déjà connu, non corrigé.
- **Script de poste :** `test_poste_lot4.ps1` réussi après la correction 4b (année mémorisée dans la sauvegarde, refus croisé 2026/2027, restauration).
- **Sources C# :** aucune modifiée (dernière écriture le 2026-11-09).
- **Écart au brief :** Codex a aussi écrit dans `STATUS.md` et `docs/decisions.md` (ajouts factuels, conservés). Le `csproj` importe désormais le SDK explicitement, pour isoler `obj/Revit2027` ; les `<Reference>` 2027 portent `ExternallyResolved`, pour éviter des conflits MSB3277 entre dépendances internes de Revit.
- **Non testé :** chargement de l'add-in dans Revit 2027, installation réelle.
