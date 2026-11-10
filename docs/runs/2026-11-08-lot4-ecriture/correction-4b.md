# Correction 4b — Lot 4 (D-036) : sauvegarde liée à l'année

Suite de la correction 4 (`correction-4.md`), après la revue finale (`needs-attention`). Objet unique : le constat ci-dessous, dans `tests/revit_addin/poste/poste_lot4.ps1` et `tests/revit_addin/poste/test_poste_lot4.ps1`. Ne touche à rien d'autre (ni csproj, ni `.cs`, ni `STATUS.md`, ni `docs/decisions.md`). Ne commite rien, n'installe rien, ne lance pas Revit.

## Constat de la revue

La sauvegarde `avant-lot4` est commune aux deux années et `pret.txt` ne mémorise pas l'année. Après `Installer -AnneeRevit 2027 -Variante net10`, un `Desinstaller` lancé sans `-AnneeRevit` vise `Addins\2026` : il y supprime les fichiers Chatouf, y restaure la sauvegarde faite pour 2027, efface la sauvegarde, et laisse l'essai 2027 installé.

## À faire

1. `Installer` écrit dans la sauvegarde l'année visée, de façon lisible sans ambiguïté (par exemple un fichier `annee.txt` contenant `2026` ou `2027`, écrit avant `pret.txt`).
2. `Desinstaller` lit cette année **avant toute suppression** et refuse, sans rien modifier, si elle diffère de `-AnneeRevit` ; le message nomme l'année attendue et la commande à relancer. Une sauvegarde ancienne sans ce fichier est traitée comme `2026` (comportement d'avant la correction 4).
3. `Installer` garde son refus actuel si une sauvegarde existe déjà, quelle que soit l'année.
4. Tests dans `test_poste_lot4.ps1`, en dossiers isolés, sans toucher au vrai `%APPDATA%` : installation 2027, puis `Desinstaller` avec l'année 2026 refusé, fichiers factices de `Addins\2026`, installation 2027 et sauvegarde tous intacts ; puis `Desinstaller` avec 2027 réussi, état précédent de `Addins\2027` restauré, sauvegarde retirée. Vérifie aussi qu'une sauvegarde sans fichier d'année est acceptée pour 2026 et refusée pour 2027.
5. Dans `test_poste_lot4.ps1`, le bloc de contrôle « cible 2027 et refus net8 » est présent deux fois à l'identique : n'en garde qu'un.

## Vérification

Lance `tests/revit_addin/poste/test_poste_lot4.ps1` si ton environnement le permet, sinon dis-le ; Claude le relancera avec `verifier_lot4.ps1`.

Ne lis pas et n'affiche pas `.env`. Termine par un résumé, les modifications, les résultats de tests et les problèmes rencontrés.
