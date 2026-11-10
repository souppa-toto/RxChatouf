# Correction 4 — Lot 4 (D-036) : cible Revit 2027

Exception à la limite de deux corrections, autorisée par l'utilisateur le 2026-11-10. Objet unique : pouvoir compiler et installer la compilation d'essai pour **Revit 2027** (version 27.3, .NET 10), installé sur ce PC dans `C:\Program Files\Autodesk\Revit 2027`. La compilation pour Revit 2026 doit rester strictement identique. Ne change aucune logique de l'add-in (`*.cs` de `src/revit_addin/` intouchés, sauf si la compilation 2027 l'exige : dans ce cas, arrête-toi et explique, sans contourner). Ne commite rien, n'installe rien, ne lance pas Revit.

La zone de travail contient déjà le lot 4 non commité : c'est normal, ne le réorganise pas.

## 1. `src/revit_addin/Chatouf.Revit.Addin/Chatouf.Revit.Addin.csproj`

- Nouvelle propriété `AnneeRevit`, valeur par défaut `2026`.
- `AnneeRevit=2026` : comportement actuel inchangé (paquets `Nice3point.Revit.Api.*` 2026.4.10, mêmes dossiers de sortie et intermédiaires).
- `AnneeRevit=2027` :
  - aucune référence de paquet Nice3point ; à la place, deux `<Reference>` vers `$(DossierRevit)\RevitAPI.dll` et `$(DossierRevit)\RevitAPIUI.dll`, avec `<Private>false</Private>` ; `DossierRevit` vaut par défaut `C:\Program Files\Autodesk\Revit 2027` et peut être remplacé en ligne de commande ;
  - `<Error>` clair avant compilation si l'une des deux DLL est absente, ou si `CibleAddin` n'est pas `net10.0-windows` ;
  - sorties et dossiers intermédiaires séparés de ceux de 2026, avec et sans `Ecriture` : `bin/Revit2027/Release/net10.0-windows/` et `bin/Revit2027/Ecriture/Release/net10.0-windows/`, `obj/Revit2027/...` de même (les `project.assets.json` des deux années ne doivent pas se mélanger).
- Les cibles `ReferencesRevitSansCopie` et `VerifierAbsenceDllRevit` restent actives pour les deux années : aucune DLL Autodesk dans la sortie.
- Toute autre valeur de `AnneeRevit` : `<Error>`.

## 2. `tests/revit_addin/poste/poste_lot4.ps1`

- Nouveau paramètre `[ValidateSet('2026','2027')][string]$AnneeRevit = '2026'`, utilisé pour `$dossierAddins` (`Addins\<année>`). Rien d'autre ne dépend de l'année.
- Avec `-AnneeRevit 2027`, `Installer` exige `-Variante net10` (message clair sinon).
- Toutes les gardes existantes restent identiques (Revit fermé, sauvegarde, liens refusés, DLL Autodesk interdite, etc.). Mets à jour l'en-tête du script.

## 3. `tests/revit_addin/verifier_lot4.ps1`

- Après les quatre compilations actuelles, si `C:\Program Files\Autodesk\Revit 2027\RevitAPI.dll` existe : deux compilations supplémentaires `-p:AnneeRevit=2027 -p:CibleAddin=net10.0-windows` (`Ecriture` vrai et faux), avec les mêmes contrôles (aucune `RevitAPI*.dll` en sortie, présence ou absence des quatre noms d'outils). Sinon, écrire que la compilation 2027 est sautée.
- Message final adapté au nombre réel de compilations.

## 4. Tests et documentation

- `tests/revit_addin/poste/test_poste_lot4.ps1` : doit continuer à réussir ; ajoute un contrôle que `-AnneeRevit 2027` vise `Addins\2027` et refuse `-Variante net8`, sans toucher au vrai dossier `%APPDATA%`.
- `src/revit_addin/README.md` : quelques lignes sur `AnneeRevit` et la commande de compilation 2027.

## 5. Vérification

Le SDK est ici : `%LOCALAPPDATA%\Microsoft\dotnet\dotnet.exe`. Lance `tests/revit_addin/verifier_lot4.ps1` si ton environnement le permet ; sinon dis-le clairement, Claude le relancera. Le dossier `tests/revit_addin/Chatouf.Revit.Tests/bin/lot4/essais` appartient à un compte isolé et peut bloquer ce script : ne le supprime pas, signale-le. N'ajoute aucun dossier temporaire sous `tests/revit_addin/`.

## Critères d'acceptation

1. Les quatre compilations 2026 produisent les mêmes dossiers qu'avant, sans avertissement.
2. Les deux compilations 2027 réussissent sans avertissement, sans paquet téléchargé, sans DLL Autodesk en sortie.
3. Les tests console (87) et `test_poste_lot4.ps1` réussissent.
4. Aucun fichier `.cs` de `src/revit_addin/` modifié.

Ne lis pas et n'affiche pas `.env`. Termine par un résumé, les modifications, les résultats de tests et les problèmes rencontrés.
