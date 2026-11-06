# Correction 2 — Lot 3 (dernière)

À lire d'abord : `docs/runs/2026-11-05-lot3-connexion/brief.md`, `correction-1.md`, puis `verdict.md` (passage 2). Mêmes contraintes. Ne relance pas `dotnet` : Claude exécutera tout.

Fichiers autorisés : `src/revit_addin/Chatouf.Revit.Core/ServeurHttp.cs`, `tests/revit_addin/Chatouf.Revit.Tests/Program.cs`, `tests/revit_addin/conformite_client.mjs`. Rien d'autre.

## 1. Évacuation — `ServeurHttp.cs`, `TerminerEnvoiAsync`

`client.GetStream()` est appelé après `client.Client.Shutdown(SocketShutdown.Send)` et lève `InvalidOperationException` : l'évacuation n'a jamais lieu. Obtiens le flux **avant** `Shutdown`, sans rien changer d'autre à cette méthode (limites de 2 s et 2 Mio, `catch` final, appel depuis la boucle d'acceptation avec 250 ms).

## 2. Test console — `Program.cs`

Le test « corps refusé sans perte de réponse » utilise 200 000 octets, ce qui ne détecte pas le défaut. Ajoute un cas, sans retirer l'existant : mauvais jeton, corps déclaré et réellement envoyé de **1 500 000 octets**, **20 essais** ; exiger à chaque essai le statut 401 et une réponse lue entièrement, sans exception.

## 3. Conformité — `conformite_client.mjs`

- Ajoute la taille **1 000 000** octets aux réponses 401 (40 essais, comme les autres).
- Répète le contrôle du 413 de 2 Mio **20 fois**, chaque réponse lue entièrement.

## Sécurité

Ne lis pas et n'affiche pas `.env`. Ne modifie rien dans `00 - WIP\clone`. Pas de sous-agent : tout doit être écrit avant ta fin de tâche. Ne commite rien.

Termine par un résumé, les modifications, les résultats de tests et les problèmes rencontrés.
