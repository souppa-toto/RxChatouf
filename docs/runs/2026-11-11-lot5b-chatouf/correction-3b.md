# Correction 3b — Lot 5B : variables Git au lancement de Chatouf

Autorisée par l'utilisateur le 2026-11-11, en complément de la correction 3. Constat de la revue de contrôle (`revue.md`, dernière partie) : `Lancer` transmet encore à Chatouf les variables de redirection Git, que Chatouf garde dans ses appels Git (`clone/forge/src/engine/git.ts:26`, instantané `runner.ts:1299`).

À corriger, dans `tests/revit_addin/poste/chatouf_essai.ps1` et son test seulement :

1. Retirer de `$info.EnvironmentVariables` (lancement de Chatouf) les sept mêmes variables que pour `git init` : `GIT_DIR`, `GIT_WORK_TREE`, `GIT_OBJECT_DIRECTORY`, `GIT_INDEX_FILE`, `GIT_COMMON_DIR`, `GIT_ALTERNATE_OBJECT_DIRECTORIES`, `GIT_CEILING_DIRECTORIES`. Une seule liste partagée par les deux usages.
2. Test : définir ces sept variables dans la session de test (valeurs vers des dossiers témoins temporaires), lancer `Lancer` avec l'exécutable factice, vérifier qu'aucune n'apparaît dans les variables reçues par l'exécutable factice, que `FORGE_DATA_DIR` et `CHATOUF_REVIT_JETON` sont toujours reçus, et que les variables de la session de test sont intactes puis restaurées à leur état d'origine.

Ne touche à rien d'autre. Ne supprime rien hors du dossier temporaire de tes tests. Ne lance ni Chatouf ni Revit, ne commite rien, ne lis aucun `.env`, `jeton.txt` ni `api-keys.json`. Ne lis pas et n'affiche pas `.env`. Termine par un résumé, les modifications, les résultats de tests et les problèmes rencontrés.
