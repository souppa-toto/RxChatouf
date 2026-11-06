# Correction 3 — Lot 3 (exception D-030)

À lire d'abord : `docs/runs/2026-11-05-lot3-connexion/brief.md`, `verdict.md` (passage 3) et `revue.md`. Mêmes contraintes. Ne relance pas `dotnet` : NuGet est bloqué chez toi, et Claude exécutera tout.

Fichiers autorisés : `src/revit_addin/Chatouf.Revit.Core/FileRevit.cs`, `src/revit_addin/Chatouf.Revit.Core/ServeurHttp.cs`, `tests/revit_addin/Chatouf.Revit.Tests/Program.cs`. Rien d'autre. Ne change rien d'autre que ces deux points et leurs tests.

## 1. File bornée par passage — `FileRevit.cs`, `ExecuterEnAttente`

Constat confirmé : la boucle `while (true)` traite aussi les demandes arrivées pendant l'exécution ; un client qui relance sans cesse peut garder le fil de Revit indéfiniment.

Attendu : un passage traite **au plus le nombre de demandes présentes à son entrée** (relevé sous le verrou), y compris celles écartées comme expirées, annulées ou abandonnées, puis rend la main. Les demandes arrivées pendant le passage restent en file. Le réveil suivant existe déjà : `Idling` relance tant que `ADesDemandes` est vrai, et FauxRevit interroge toutes les 100 ms. N'ajoute pas d'autre mécanisme. Garde tout le reste : contrôles avant exécution, résultats, journal, `catch`.

## 2. Surveillance de déconnexion — `ServeurHttp.cs`, `SurveillerDeconnexionAsync`

Constat confirmé : si la lecture renvoie des octets au lieu de 0, la surveillance s'arrête sans annuler, et une fermeture ultérieure n'est plus détectée.

Attendu : une seule requête par connexion, donc **tout octet reçu après le corps déclaré annule l'appel**, comme une fermeture. Annule dès qu'une lecture se termine, qu'elle renvoie 0 ou plus. Garde : l'arrêt de la surveillance par son jeton ne doit rien annuler, et aucune exception ne sort.

## 3. Tests console — `Program.cs`

Ajoute, sans retirer l'existant :

- **File bornée :** une `FileRevit` avec 2 demandes en file et un lecteur de test qui, à chaque lecture, ajoute une nouvelle demande par `LireAsync`. Un seul appel à `ExecuterEnAttente`, protégé par un délai de 5 s : il doit **revenir**, avec exactement 2 lectures. La file doit encore contenir des demandes. Un second appel en traite à nouveau 2 au plus. Termine proprement les demandes restantes.
- **Octet en trop puis fermeture :** sur le modèle de « déconnexion annule la lecture en attente », envoie un `tools/call` complet suivi d'**un octet supplémentaire**, attends que la demande soit en file, ferme la connexion, puis appelle `ExecuterEnAttente` : le lecteur ne doit **pas** être exécuté, et la place doit être rendue.

## Sécurité

Ne lis pas et n'affiche pas `.env`. Ne modifie rien dans `00 - WIP\clone`. Pas de sous-agent : tout doit être écrit avant ta fin de tâche. Ne commite rien.

Termine par un résumé, les modifications, les résultats de tests et les problèmes rencontrés.
