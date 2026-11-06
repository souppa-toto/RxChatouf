# Lot 3 — Revue finale de Codex (2026-11-05)

Commande : `adversarial-review --wait --scope working-tree --model gpt-6-astra`, après le verdict ACCEPTÉ (passage 3). Revue statique, sans exécution.

# Codex Adversarial Review

Target: working tree diff
Verdict: needs-attention

Livraison déconseillée : deux défauts résiduels de concurrence et d’annulation. Corrections 1 et 2 présentes. Revue statique du diff réel ; tests non relancés et comportement dans Revit non vérifié.

Findings:
- [medium] La file peut monopoliser indéfiniment le fil Revit (src/revit_addin/Chatouf.Revit.Core/FileRevit.cs:98-105)
  ExecuterEnAttente traite la file jusqu’à son vidage, y compris les demandes arrivées pendant son exécution. Les continuations libèrent les places après chaque résultat, permettant à des clients authentifiés de renouveler continuellement les demandes. Si les lectures prennent suffisamment de temps, la file peut rester non vide et le gestionnaire ne rend jamais la main à Revit. La limite de quatre demandes et les délais individuels ne bornent pas cette occupation du fil UI. Ce scénario découle du code, sans reproduction dans Revit.
  Recommendation: Limiter chaque invocation à un nombre fixe de lectures ou au lot présent à son entrée, puis rendre la main et reprogrammer les demandes restantes. Ajouter un test qui réalimente la file pendant les lectures et vérifie que le gestionnaire retourne.
- [medium] Un octet supplémentaire désactive la surveillance de déconnexion (src/revit_addin/Chatouf.Revit.Core/ServeurHttp.cs:183-185)
  SurveillerDeconnexionAsync effectue une seule lecture. Si un client envoie un octet après le corps déclaré, cette lecture retourne 1 et la surveillance se termine sans annuler l’appel. Une fermeture ultérieure n’est plus détectée : la demande conserve sa place jusqu’au délai ou s’exécute lorsque Revit redevient disponible, malgré la déconnexion. Le test existant ferme une connexion sans octet supplémentaire et ne couvre pas ce chemin.
  Recommendation: Dans ce transport à une requête par connexion, annuler aussi l’appel dès réception de données supplémentaires, ou maintenir une surveillance bornée jusqu’à EOF. Tester un tools/call suivi d’un octet supplémentaire puis d’une fermeture, et vérifier qu’aucune lecture différée ne s’exécute.

Next steps:
- Corriger ces deux chemins et ajouter leurs tests de régression.
- Relancer les tests console et la conformité MCP, puis effectuer les essais prévus sur Revit 2026.5.

## Contrôle de Claude

Les deux constats sont **confirmés par lecture du code**, non reproduits par un essai.

1. **File** : `ExecuterEnAttente` boucle `while (true)` jusqu'à une file vide, sans borne. Il faut un client muni du jeton, qui renvoie des demandes en continu, avec des lectures assez longues. Chatouf seul ne le fait pas en usage normal. L'effet serait toutefois un Revit figé, sans réponse.
2. **Déconnexion** : une seule lecture d'un octet. Il faut un client muni du jeton qui envoie des octets après le corps déclaré. Le SDK MCP de Chatouf ne le fait pas. L'effet : une demande exécutée malgré la déconnexion, ou qui garde sa place jusqu'au délai, soit 45 s au plus.

Aucun constat ne touche à la sécurité d'accès : les deux scénarios demandent le jeton. Livraison suspendue, décision de l'utilisateur attendue : la limite de deux corrections est atteinte.

## Revue limitée après correction 3 (D-030)

Commande : `adversarial-review --wait --scope working-tree --model gpt-6-astra`, limitée aux changements de `correction-3.md`.

### Résultat

Target: working tree diff
Verdict: approve

Approbation limitée au périmètre D-030 : les deux défauts de revue.md sont corrigés. Le passage traite uniquement les demandes présentes à l’entrée ; tout octet supplémentaire annule l’appel. Les deux nouveaux tests couvrent ces régressions. Aucun nouveau risque matériel identifié. Fichiers réels inspectés en lecture seule ; tests non relancés.

No material findings.

Next steps:
- Confirmer sur Revit 2026.5 le réveil par Idling des demandes laissées au passage suivant.
