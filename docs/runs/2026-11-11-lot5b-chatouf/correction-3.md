# Correction 3 — Lot 5B : écritures hors de `Racine` (revue finale)

Autorisée par l'utilisateur le 2026-11-11, au-delà des deux corrections du workflow. Constats de la revue (`revue.md`) :

1. **Lancer contourne la garde contre les jonctions.** La vérification des `ReparsePoint` n'existe que dans `Preparer`. Si `donnees` (ou `espace`, `Racine`, ou l'un de leurs ancêtres) devient une jonction ou un lien après `Preparer`, `Lancer` passe `FORGE_DATA_DIR` vers la cible.
2. **Variables Git héritées.** `git -C $espace init` respecte `GIT_DIR`, `GIT_WORK_TREE`, `GIT_OBJECT_DIRECTORY`, `GIT_INDEX_FILE`, `GIT_COMMON_DIR`, `GIT_ALTERNATE_OBJECT_DIRECTORIES` et `GIT_CEILING_DIRECTORIES` éventuellement définies : le dépôt peut être créé ailleurs.

À corriger, dans `tests/revit_addin/poste/chatouf_essai.ps1` et son test seulement :

1. Factoriser la garde contre les jonctions dans une fonction appliquée à `Racine`, `donnees`, `espace`, `espace\.forge`, `mcp.json` et à tous leurs ancêtres, **dans `Preparer` et dans `Lancer`**, avant toute création ou tout démarrage de processus. Message clair, rien de créé ni lancé en cas de refus.
2. Lancer `git init` dans un processus dont l'environnement est débarrassé des variables `GIT_*` listées ci-dessus (sans modifier l'environnement de la session appelante de façon durable : restaurer les valeurs ensuite, ou passer par `ProcessStartInfo`). Après l'init, vérifier que `espace\.git` existe et est un dossier ; sinon arrêter avec un message clair.
3. Tests ajoutés à `test_chatouf_essai.ps1`, uniquement dans le dossier temporaire :
   - après `Preparer`, remplacer `donnees` par une jonction (`New-Item -ItemType Junction`) vers un dossier témoin temporaire, puis `Lancer` (exécutable factice) : refus, exécutable factice non démarré, dossier témoin inchangé ;
   - même test avec `Racine` elle-même remplacée par une jonction ;
   - `Preparer` lancé avec `GIT_DIR` et `GIT_OBJECT_DIRECTORY` pointant vers des dossiers témoins temporaires hors de `Racine` : `espace\.git` créé, dossiers témoins vides, et les variables de la session de test restaurées après coup.
   - Le test refuse de s'exécuter si un vrai processus `Chatouf` tourne, comme aujourd'hui ; il ne le ferme pas.

Ne touche à rien d'autre. Ne supprime rien hors du dossier temporaire de tes tests (et supprime d'abord les jonctions elles-mêmes, sans suivre leur cible). Ne lance ni Chatouf ni Revit, ne commite rien, ne lis aucun `.env`, `jeton.txt` ni `api-keys.json`. Ne lis pas et n'affiche pas `.env`. Termine par un résumé, les modifications, les résultats de tests et les problèmes rencontrés.
