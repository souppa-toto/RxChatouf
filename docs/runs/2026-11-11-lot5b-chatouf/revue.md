# Revue finale Codex — Lot 5B (2026-11-11)

Commande : `adversarial-review --wait --scope working-tree --model gpt-6-astra`, limitée à `chatouf_essai.ps1` et `test_chatouf_essai.ps1`, contre brief.md, correction-1.md et correction-2.md.

## Codex Adversarial Review

Target: working tree diff
Verdict: needs-attention

Ne pas livrer : deux chemins permettent des écritures hors de Racine. Revue statique ; suite non exécutée dans cet environnement en lecture seule.

Findings:
- [high] Lancer contourne la protection contre les jonctions (tests/revit_addin/poste/chatouf_essai.ps1:77-80)
  La vérification des ReparsePoint n'existe que dans Preparer. Si donnees est remplacé ensuite par une jonction vers les données habituelles de Chatouf, les contrôles de présence de Lancer passent et FORGE_DATA_DIR désigne cette jonction. Chatouf peut alors modifier les données habituelles malgré l'isolation annoncée. Aucun test ne couvre cette substitution entre préparation et lancement.
  Recommendation: Appliquer également avant Lancer le contrôle des jonctions et des ancêtres de Racine, donnees et espace. Ajouter un test remplaçant donnees par une jonction vers un dossier témoin temporaire et vérifier le refus avant tout démarrage.
- [medium] L'environnement Git peut rediriger les écritures hors de Racine (tests/revit_addin/poste/chatouf_essai.ps1:69-71)
  git -C change le répertoire courant mais ne neutralise pas GIT_DIR ou GIT_OBJECT_DIRECTORY hérités. La documentation Git installée confirme que ces variables redirigent respectivement le dépôt et son stockage d'objets. Dans un terminal où elles sont définies, Preparer peut donc créer ou réinitialiser des fichiers ailleurs que dans espace, puis annoncer une préparation réussie sans avoir créé espace\.git. Les tests utilisent le même environnement et n'inspectent que leur arborescence temporaire.
  Recommendation: Exécuter Git avec un environnement enfant débarrassé des variables de redirection, puis vérifier que le dépôt créé est bien espace\.git. Ajouter des tests avec GIT_DIR et GIT_OBJECT_DIRECTORY pointant vers des dossiers témoins temporaires extérieurs à Racine et vérifier leur absence de modification.

Next steps:
- Corriger ces deux défauts et exécuter la suite enrichie sous Windows PowerShell 5.1, avec uniquement des dossiers et un exécutable factices.

## Revue de contrôle après la correction 3 (2026-11-11)

Suite de tests complète réussie par Claude, Chatouf fermé (`test_chatouf_essai.ps1`, sortie 0 : environnement Git isolé et restauré, jonctions données/racine refusées, chemins par défaut, syntaxe, BOM, refus, confidentialité).

Verdict Codex : **needs-attention**. Les deux constats précédents sont corrigés. Nouveau constat :

- [medium] `Lancer` transmet encore les variables de redirection Git à Chatouf (`chatouf_essai.ps1:101-106`). Seul `git init` en est débarrassé ; Chatouf garde `process.env` dans ses appels Git (`clone/forge/src/engine/git.ts:26`) et fait un instantané au début de chaque tour (`runner.ts:1299`, `git.ts:125-126`), ce qui peut écrire des objets hors de `Racine` si `GIT_OBJECT_DIRECTORY` est défini. Recommandation : retirer aussi les sept variables de `$info.EnvironmentVariables`, avec un test.

## Revue de contrôle après la correction 3b (2026-11-11)

Suite complète réussie par Claude, Chatouf fermé ; variables Git retirées de `git init` et du lancement de Chatouf par une liste unique (`chatouf_essai.ps1:11`, `:79-80`, `:105`).

Verdict Codex : **needs-attention**. Les trois constats précédents sont corrigés. Nouveau constat :

- [medium] La garde omet `espace\.git` (`chatouf_essai.ps1:40-44`) : remplacé après `Preparer` par une jonction vers le `.git` d'un autre dépôt, ou par un fichier `.git` contenant `gitdir:` vers l'extérieur, il passe les contrôles ; l'instantané de Chatouf à chaque tour écrirait alors dans ce dépôt extérieur. Recommandation : inclure `espace\.git` dans la garde, exiger un dossier sans ReparsePoint dans `Lancer` aussi, avec deux tests.
