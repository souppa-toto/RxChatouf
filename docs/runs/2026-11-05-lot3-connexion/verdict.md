# Lot 3 — Verdicts de Claude

## Passage 1 (2026-11-05) : À CORRIGER

Codex a écrit le code sans pouvoir compiler ni lancer les tests (NuGet bloqué dans son environnement), et il l'a signalé. Claude a tout exécuté lui-même.

| Contrôle | Résultat |
|---|---|
| Restauration NuGet | Échec sans `--source` : aucune source configurée sur ce PC |
| Add-in, `net8.0-windows` et `net10.0-windows` | Compilent sans avertissement, avec `Nice3point` 2026.4.10 ; aucune DLL Revit en sortie |
| Projet de tests | **Échec de compilation** : règle CA1416, ligne 40. Compilé avec les analyseurs coupés, pour la seule mesure |
| Tests console | **47 sur 55** |
| Conformité avec le client MCP de Chatouf | **Échec au démarrage de FauxRevit** |
| Appels interdits dans `src/revit_addin/` | Aucun |
| Fichiers hors périmètre, dossier `ChatoufRevit` réel | Aucune modification |

### Défauts reproduits

1. **Réponses perdues (grave).** Le serveur répond à un refus sans lire le corps, puis ferme : Windows envoie une remise à zéro. Mesure avec `fetch` de Node et un mauvais jeton, 40 essais par taille : 401 reçu 10 fois sur 40 (40 octets), 5 fois (4 000 octets), 2 fois (200 000 octets). Le reste : `ECONNRESET` ou `UND_ERR_RES_CONTENT_LENGTH_MISMATCH`. Chatouf afficherait donc le plus souvent une panne au lieu de « vérifie le jeton ». Cause probable des 8 échecs de tests.
2. **`PRÊT` illisible.** FauxRevit écrit en OEM quand sa sortie est redirigée (`5052d254`), alors que le client attend de l'UTF-8.
3. **Noms altérés (relecture).** `System.Text.Json` échappe par défaut `+` et les accents : `EC_DALLE_DAP_16+5+2`, alors que ces noms doivent rester exacts pour le modèle.
4. **Environnement non reproductible.** Pas de source NuGet, et version flottante `2026.*`.
5. **README périmé.** Sa section d'état décrit la session de Codex.

Non essayé : tout ce qui demande Revit. Le code de `LecteurContexte` compile, mais il n'a jamais été exécuté.

## Passage 2 (2026-11-05, après correction 1) : À CORRIGER

Correction 1 terminée seule à 13:25 (deuxième `task_complete` du journal Codex), malgré la coupure du lanceur à 13:22. Aucun fichier modifié après. Claude a tout exécuté.

| Contrôle | Résultat |
|---|---|
| Compilation de la solution, .NET 8 et .NET 10, avec `NuGet.Config` | Réussie, 0 avertissement, analyseurs actifs ; aucune DLL Revit en sortie |
| Paquets | Figés à `2026.4.10` |
| Tests console | **56 sur 56** |
| Conformité : client MCP, liste, lecture, refus 401 | Réussie |
| Conformité : 3 × 40 réponses 401 complètes (40, 4 000, 200 000 octets) | Réussie |
| Conformité : 413 pour 2 Mio | **Échec** |
| Marqueur `PRET`, type d'exception affiché, encodeur partagé, README | Conformes |

### Défaut reproduit et cause prouvée

**L'évacuation après réponse n'a jamais lieu.** `TerminerEnvoiAsync` appelle `client.GetStream()` *après* `Shutdown(SocketShutdown.Send)`. `TcpClient.GetStream()` lève alors `InvalidOperationException` (« not allowed on non-connected sockets »), avalée par le `catch` vide. Prouvé par une trace ajoutée à une copie dans le scratchpad, pas dans le dépôt. Les petits corps passaient par chance : les données étaient déjà reçues.

Mesures avec `fetch`, 10 essais : 401 complet 7 fois sur 10 à 1 Mio, 413 complet 2 fois sur 10 à 2 Mio ; socket brut : rien reçu, `ECONNRESET` ou `ECONNABORTED` en 2 à 4 ms.

Dans la copie, avec `GetStream()` déplacé avant `Shutdown` : 413 complet 10 sur 10 à 1 Mio + 1 et à 2 Mio, socket brut correct, conformité entière réussie. À 4 Mio, au-delà de la limite d'évacuation de 2 Mio fixée par la consigne, la perte reste possible (6 sur 10) : comportement accepté.

Le test console du corps non lu utilise 200 000 octets : il n'a pas détecté le défaut.

### Remarque sans correction

L'enveloppe JSON-RPC (`ProtocoleMcp.cs`, lignes 93 et 95) garde l'encodeur par défaut : `+` y est échappé en `\u002B`. Le texte reste exact après lecture JSON, ce que vérifie la conformité ; aucune correction demandée.

## Passage 3 (2026-11-05, après correction 2) : ACCEPTÉ

Codex n'a modifié que les trois fichiers autorisés. Le changement de `ServeurHttp.cs` est identique à celui essayé dans la copie (flux obtenu avant `Shutdown`). Claude a tout exécuté.

| Contrôle | Résultat |
|---|---|
| Compilation .NET 8 et .NET 10, analyseurs actifs | Réussie ; aucune DLL Revit en sortie |
| Tests console | **57 sur 57** |
| Nouveau test (1 500 000 octets, 20 essais) sur l'ancien code, dans la copie | Échoue (`IOException`) : il détecte bien le défaut |
| Conformité : client MCP, liste, lecture, 401 | Réussie |
| Conformité : 4 × 40 réponses 401 complètes (40 o à 1 000 000 o) | Réussie |
| Conformité : 20 réponses 413 complètes pour 2 Mio | Réussie |
| Noms exacts, jeton absent du journal | Réussis |

Limite acceptée : au-delà de 2 Mio envoyés, la réponse peut encore être perdue (limite d'évacuation de la consigne). Chatouf n'envoie pas de tels corps.

Non essayé : tout ce qui demande Revit. `LecteurContexte` compile, mais n'a jamais été exécuté.

## Passage 4 (2026-11-05, après correction 3, D-030) : ACCEPTÉ

Codex n'a modifié que les trois fichiers autorisés : `FileRevit.cs` (passage limité aux demandes présentes à l'entrée), `ServeurHttp.cs` (toute lecture terminée annule l'appel, sauf arrêt de la surveillance), `Program.cs` (deux tests).

| Contrôle | Résultat |
|---|---|
| Compilation .NET 8 et .NET 10 | Réussie, 0 avertissement |
| Tests console | **59 sur 59** |
| Nouveaux tests sur l'ancien code, dans la copie du scratchpad | Les deux échouent (`TimeoutException`, `InvalidOperationException`) : ils détectent les défauts |
| Conformité avec le client MCP de Chatouf | Réussie, tous contrôles |

Relecture : l'ordre de la file est conservé ; les nouvelles demandes sont ajoutées après celles du passage ; une demande retirée entre-temps est sautée. Le réveil suivant repose sur `Idling`, déjà en place, non essayé dans Revit.
