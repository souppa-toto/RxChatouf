# Correction 3c — Lot 5B : garde sur `espace\.git` (dernière correction)

Autorisée par l'utilisateur le 2026-11-11, comme dernière correction ; vérification par les tests seulement, sans nouvelle revue. Constat (`revue.md`, dernière partie) : `VerifierChemins` omet `espace\.git` ; une jonction ou un fichier `.git` contenant `gitdir:` vers l'extérieur passe les contrôles.

À corriger, dans `tests/revit_addin/poste/chatouf_essai.ps1` et son test seulement :

1. Ajouter `espace\.git` à la liste vérifiée par `VerifierChemins` (s'il existe : pas de ReparsePoint).
2. Dans `Preparer` (après l'init) et dans `Lancer` (avant tout démarrage), exiger que `espace\.git` soit un **dossier** sans ReparsePoint ; un fichier `.git` est refusé avec un message clair.
3. Tests, uniquement dans le dossier temporaire :
   - après `Preparer`, remplacer `espace\.git` par une jonction vers le `.git` d'un dépôt témoin temporaire : `Lancer` refuse, l'exécutable factice n'est pas démarré, le dépôt témoin est inchangé ;
   - après `Preparer`, remplacer `espace\.git` par un fichier contenant `gitdir: <dépôt témoin>` : `Preparer` et `Lancer` refusent, rien n'est démarré, le dépôt témoin est inchangé.

Ne touche à rien d'autre. Ne supprime rien hors du dossier temporaire de tes tests (supprime les jonctions elles-mêmes, sans suivre leur cible). Ne lance ni Chatouf ni Revit, ne commite rien, ne lis aucun `.env`, `jeton.txt` ni `api-keys.json`. Ne lis pas et n'affiche pas `.env`. Termine par un résumé, les modifications, les résultats de tests et les problèmes rencontrés.
