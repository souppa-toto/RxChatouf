# Correction 1 — Lot 3

À lire d'abord : `docs/runs/2026-11-05-lot3-connexion/brief.md` et `verdict.md` (mêmes contraintes). Claude a compilé et exécuté ton code : les défauts ci-dessous sont **reproduits**. Corrige-les tous, sans rien changer d'autre. Ne relance pas `dotnet` : NuGet est bloqué chez toi, et Claude exécutera tout.

Fichiers autorisés : `src/revit_addin/`, `tests/revit_addin/`, et le nouveau `NuGet.Config` à la racine du dépôt.

## 1. Réponses perdues (grave) — `ServeurHttp.cs`

Quand le serveur répond sans avoir lu tout ce que le client a envoyé, la fermeture provoque une remise à zéro TCP et le client perd la réponse. Mesure : 401 reçu 2 à 10 fois sur 40, sinon `ECONNRESET`.

Attendu, pour **toutes** les réponses servies dans `ServirAsync` :

1. Écrire la réponse.
2. `Socket.Shutdown(SocketShutdown.Send)`.
3. Lire et jeter ce qui arrive, sans le conserver, jusqu'à la fin de flux, **2 s au plus** et **2 Mio au plus**, puis fermer. Le corps refusé reste « non lu » au sens où il n'est ni stocké ni interprété. L'arrêt du serveur interrompt cette attente.

La surveillance de déconnexion ne doit pas se concurrencer avec cette lecture : elle est terminée avant.

Pour le **503 de la boucle d'acceptation**, même principe, mais sans bloquer l'acceptation plus de **250 ms** et sans créer de tâches en nombre illimité.

Aucune exception ne doit sortir. La limite de 8 connexions reste vraie pendant cette attente.

## 2. Marqueur de démarrage — FauxRevit et `conformite_client.mjs`

Remplace `PRÊT` par le marqueur ASCII `PRET`, des deux côtés. Mets à jour le README si nécessaire.

## 3. Analyseur — projet de tests

`Chatouf.Revit.Tests/Program.cs:40` : CA1416, car la garde `OperatingSystem.IsWindows()` ne s'applique pas dans le lambda. Corrige dans le code, **sans désactiver l'analyseur ni `TreatWarningsAsErrors`**, et sans laisser d'autre CA1416 dans ce fichier.

Fais aussi afficher par `Test(...)` le type réel de l'exception en cas d'échec, jamais son message : `(Exception)` ne permet pas de diagnostiquer.

## 4. Noms exacts dans le JSON

`ResultatLecture.Succes` et `LecteurContexte.Lire` utilisent l'encodeur par défaut, qui échappe `+` et les accents. Ces noms doivent rester lisibles à la lettre. Utilise une seule option partagée, avec `JavaScriptEncoder.UnsafeRelaxedJsonEscaping` : ce JSON n'est jamais inséré dans du HTML, et un commentaire doit le dire.

## 5. Reproductibilité

- Crée `NuGet.Config` à la racine : `<clear />`, puis `nuget.org` (`https://api.nuget.org/v3/index.json`) comme seule source.
- Fige les deux paquets à la version exacte `2026.4.10`, à la place de `2026.*`.

## 6. Nouveaux contrôles

Dans `conformite_client.mjs`, après le refus du mauvais jeton :

- **Réponse garantie :** `fetch` natif, `POST /mcp` avec un mauvais jeton, corps de 40, 4 000 et 200 000 octets, **40 essais par taille**. Exiger 401 à chaque essai, corps de réponse lu entièrement.
- **Corps trop grand :** une déclaration de 2 Mio avec un bon jeton : exiger 413, sans erreur de connexion, en envoyant réellement le corps.
- **Noms exacts :** ajoute à `FauxLecteur` un type de sol `EC_DALLE_DAP_16+5+2` et une valeur accentuée. Exiger que le texte brut renvoyé par `callTool` contienne ces deux chaînes telles quelles.

Dans les tests console, ajoute un test du corps non lu : requête complète avec mauvais jeton, lecture de la réponse sans erreur ; puis une connexion suivante acceptée normalement.

## 7. README

Remplace la section « État de vérification » par une phrase renvoyant à `docs/runs/2026-11-05-lot3-connexion/verdict.md`, et retire le récit de ta session. Retire aussi la dernière phrase sur les documents de suivi et le périmètre du brief. Indique que Chatouf installé lit son `.env` dans son dossier de données (`<userData>\.env`, lu dans `src/main/engine.ts` de Chatouf), sans donner de valeur. Corrige les commandes pour qu'elles fonctionnent avec `NuGet.Config`. Pas d'autre réécriture.

## Sécurité

Ne lis pas et n'affiche pas `.env`. Ne modifie rien dans `00 - WIP\clone`. Pas de sous-agent : tout doit être écrit avant ta fin de tâche. Ne commite rien.

Termine par un résumé, les modifications, les résultats de tests et les problèmes rencontrés.
