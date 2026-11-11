# Correction 1 — Lot 5B : chemins par défaut de `chatouf_essai.ps1`

Constat de Claude au premier lancement réel : sous Windows PowerShell 5.1, lancé par `powershell.exe -File`, `$PSScriptRoot` est vide dans les valeurs par défaut du bloc `param()`. `-Racine` et `-Coffre` valaient donc `C:\sorties\lot5b-chatouf` et `C:\Coffre BIM` : `Preparer` a créé un dossier à la racine du disque et `Etat` a déclaré le coffre absent.

À corriger, dans `tests/revit_addin/poste/chatouf_essai.ps1` et son test seulement :

1. Les valeurs par défaut de `-Racine` et `-Coffre` sont vides dans `param()`, puis calculées dans le corps du script à partir du dossier du script (`$PSScriptRoot`, ou `Split-Path -Parent $MyInvocation.MyCommand.Path` s'il est vide) : racine du dépôt = trois niveaux au-dessus ; `Racine` = `<dépôt>\sorties\lot5b-chatouf` ; `Coffre` = `<parent du dépôt>\Coffre BIM`.
2. Garde : si le dossier du script ne peut pas être déterminé, ou si la racine calculée n'est pas un dossier contenant `tests\revit_addin`, le script s'arrête avec un message clair, sans rien créer.
3. Test ajouté dans `test_chatouf_essai.ps1` : copier le script dans une arborescence factice `<tmp>\depot\tests\revit_addin\poste\`, le lancer par `powershell.exe -NoProfile -ExecutionPolicy Bypass -File … -Action Preparer` **sans** `-Racine` ni `-Coffre`, et vérifier que les dossiers sont créés sous `<tmp>\depot\sorties\lot5b-chatouf` et nulle part ailleurs ; puis `-Action Etat` voit un coffre factice placé dans `<tmp>\Coffre BIM`.

Ne touche à rien d'autre. Ne supprime rien hors du dossier temporaire de tes tests. Ne lance ni Chatouf ni Revit, ne commite rien, ne lis aucun `.env` ni `jeton.txt`. Termine par un résumé, les modifications, les résultats de tests et les problèmes rencontrés.
