# Correction 2 — Lot 5B : consignes de `chatouf_essai.ps1`

Constats de l'essai réel du 2026-11-11 (voir `verdict.md`) :

1. Les clés d'API saisies dans Chatouf sont chiffrées dans `api-keys.json` **du dossier de données** (`clone/forge/src/main/index.ts:164`, `src/main/keyStore.ts`). Avec `FORGE_DATA_DIR`, le dossier séparé ne les a pas : les modèles Eiffage sont proposés mais non sélectionnables tant que la clé n'est pas saisie dans le Chatouf d'essai.
2. L'outil `skill_trigger_eval` n'est proposé qu'une fois le skill-creator invoqué dans le fil (`clone/forge/src/engine/runner.ts:246-248`, `:277-282`, `:1146`).
3. Le budget par fil (0,25 $ par défaut) peut couper une mesure en cours ; un nouveau fil par mesure évite ce risque.

À corriger, dans `tests/revit_addin/poste/chatouf_essai.ps1` et son test seulement : la fonction `Consignes` affiche, en plus des lignes actuelles, trois lignes en français :

- « Réglages, clés d'API : saisir la clé du fournisseur Eiffage dans ce Chatouf d'essai (elle est stockée chiffrée dans <donnees>\api-keys.json, à supprimer après l'essai). » — avec le chemin réel du dossier de données ;
- « Mesure du déclenchement : commencer le message par $skill-creator, sinon skill_trigger_eval n'est pas proposé. » ;
- « Ouvrir un nouveau fil pour chaque mesure (budget par fil). »

Le script ne lit, ne copie ni n'écrit aucune clé. Ajoute à `test_chatouf_essai.ps1` une vérification que la sortie de `Preparer` contient ces trois consignes et le chemin du dossier de données.

Ne touche à rien d'autre. Ne supprime rien hors du dossier temporaire de tes tests. Ne lance ni Chatouf ni Revit, ne commite rien, ne lis aucun `.env`, `jeton.txt` ni `api-keys.json`. Ne lis pas et n'affiche pas `.env`. Termine par un résumé, les modifications, les résultats de tests et les problèmes rencontrés.
