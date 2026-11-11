# Brief Codex — Lot 5A, tâches 1 et 2 : cœur du contrôle

## Objectif

Exécuter les **tâches 1 et 2** du plan `docs/runs/2026-11-10-lot5-controles/plan-implementation.md`, et elles seules. Lis d'abord ce plan en entier : ses sections « Contraintes globales », « Points de revue », « Tâche 1 » et « Tâche 2 » font foi (interfaces, règles, classements, tests). Décision : D-038.

- Tâche 1 : `TraceLot` porte la demande, `DepotLots.Lister()`, garde de fichier élargie à `ESSAI_LOT5`, `TraiteurLot4.Creer` enregistre la demande.
- Tâche 2 : `Chatouf.Revit.Core/ControleLot.cs`, règles calculables sans Revit.

Ne fais **pas** les tâches 3 à 7 : aucun nouvel outil MCP, aucun script, aucun fichier dans l'add-in autre que la modification de `TraiteurLot4.cs` demandée par la tâche 1.

## Fichiers

- Modifier : `src/revit_addin/Chatouf.Revit.Core/DepotLots.cs`, `src/revit_addin/Chatouf.Revit.Core/ValidationLot.cs`, `src/revit_addin/Chatouf.Revit.Addin/TraiteurLot4.cs`, `tests/revit_addin/Chatouf.Revit.Tests/Program.cs` (appel de `TesterLot5`), `tests/revit_addin/Chatouf.Revit.Tests/Lot4.cs` seulement si un test existant de la garde de fichier doit suivre le nouveau message.
- Créer : `src/revit_addin/Chatouf.Revit.Core/ControleLot.cs`, `tests/revit_addin/Chatouf.Revit.Tests/Lot5.cs` (même style que `Lot4.cs` : `static partial class Suite`, `await Test("lot5 : …", …)`, `Verifier`).

## Précisions

- Dans le plan, plusieurs tests sont donnés en entier et d'autres par leur nom suivi d'un commentaire `/* … */` : écris ces derniers complètement, avec les valeurs indiquées. Les fonctions d'aide des tests (`Demande()`, `Base()`, `Contexte()`, `Decale`, `AvecValeur`, `AvecNiveauHaut`, `Position`, `DossierTemporaire`) sont à écrire dans `Lot5.cs`. `Base()` : voile `EC_VOILE_BA_20`, de (0;0) à (5;0), niveaux `RDC Archi - PH SS1` (48,8 m) et `R+1 Archi - PH RDC` (51,5 m), décalage haut 0, structurel, sans attache, type à une couche. Altitudes du contexte : 46,1 ; 48,8 ; 51,5 ; 54,2.
- Les dossiers temporaires des tests vont sous le dossier temporaire du système, jamais sous `tests/revit_addin/`.
- `Demande` est un `JsonElement?` : vérifie que la sérialisation existante (`DepotLots.Options`, snake_case) écrit `demande` et relit une trace sans ce champ.
- Un sol demandé n'a pas de décalage : `DEM-DECALAGE` attend 0 pour un sol.
- Démarche attendue : tests d'abord, constat de l'échec, puis code.

## Critères d'acceptation

1. Les 87 contrôles existants passent, plus les nouveaux contrôles `lot5 : …` du plan.
2. Six compilations sans avertissement (voir `tests/revit_addin/verifier_lot4.ps1` pour les commandes).
3. `ControleLot.cs` ne contient ni type Revit, ni `#if`, ni entrée-sortie.
4. Aucun fichier touché hors de la liste ci-dessus.

## Environnement

SDK : `%LOCALAPPDATA%\Microsoft\dotnet\dotnet.exe` (10.0.403), hors du PATH ; mets `DOTNET_CLI_TELEMETRY_OPTOUT=1`. Le dossier `tests/revit_addin/Chatouf.Revit.Tests/bin/lot4/essais` est verrouillé par un autre compte : lance les tests avec `-p:OutputPath=<dossier temporaire hors dépôt>`, ne le supprime pas. Si tu ne peux pas lancer `dotnet`, dis-le clairement, sans annoncer de résultat non exécuté : Claude compilera et lancera les tests.

Ne commite rien, n'installe rien, ne lance pas Revit. Pas de sous-agent : tout doit être écrit avant ta fin de tâche. Ne modifie pas `STATUS.md`, `docs/`, `poste_lot4.ps1`, `verifier_lot4.ps1`, ni rien dans `00 - WIP\clone`. Ne lis ni ne modifie `C:\Users\sabin\Desktop\Toufik AI\Cerveau\Feriak Cerveau`.

Ne lis pas et n'affiche pas `.env`. Termine par un résumé, les modifications, les résultats de tests et les problèmes rencontrés.
