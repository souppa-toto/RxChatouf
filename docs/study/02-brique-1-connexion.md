# Brique 1 — Connexion Chatouf ↔ Revit (étude en cours, non validée)

Date : 2026-11-01. Étapes 1 à 4 de la méthode. **Rien n'a été testé dans Revit, et aucun dépôt n'a été essayé.**

## Niveaux de preuve

| Étiquette | Sens |
|---|---|
| `LU` | Code de Chatouf lu directement |
| `SOURCE` | Page officielle ou page du dépôt, lue à travers un outil de synthèse |
| `RECOUPÉ` | Résumé de résultats de recherche ou forum, page complète non relue |
| `EXPERTISE` | Connaissance de Claude, non sourcée ici |
| `DÉDUCTION` | Raisonnement de Claude à partir de ce qui précède |

## 1. Besoin

Chatouf doit pouvoir, sur un modèle ouvert dans Revit 2026 puis dans les versions suivantes :

- lire le contexte : document, niveaux, types, éléments ;
- créer et modifier des éléments, dans une écriture annulable ;
- recevoir un résultat exploitable pour le contrôle, y compris les erreurs ;
- ne rien écrire sans votre validation.

**Disponible :** le code de Chatouf, le besoin validé et le cas de référence.

**Manquant :** la version exacte de Revit (2026.x), la place de Chatouf par rapport à l'autre poste, et tout test réel.

## 2. Ce que la recherche établit

### Contraintes communes

| Constat | Niveau |
|---|---|
| Le client MCP de Chatouf gère stdio et HTTP, l'approbation outil par outil, et un délai de 60 s par défaut, réglable jusqu'à 3600 s (`src/engine/mcp/config.ts:64-65`) | `LU` |
| HTTP non chiffré accepté seulement sur la machine locale (`config.ts:241`) | `LU` |
| Sans annotation du serveur, un outil est traité comme pouvant modifier, et demande une approbation (`config.ts:258-264`) | `LU` |
| Une image renvoyée par MCP n'est pas transmise au modèle (`src/engine/mcp/hub.ts:155-157`) | `LU` |
| L'API Revit ne s'appelle pas depuis un autre fil ou une fenêtre non modale ; le passage standard est `ExternalEvent` | `RECOUPÉ` |
| Un programme externe doit donc passer par un composant chargé dans Revit | `RECOUPÉ` |
| Revit traite la demande quand il est disponible : une boîte de dialogue ouverte ou un mode d'édition peut la retarder | `EXPERTISE` |
| Écriture impossible hors transaction ; `TransactionGroup` permet d'annuler un ensemble | `EXPERTISE` |

### Versions

| Version | Constat | Niveau |
|---|---|---|
| Revit 2026 | .NET 8 ; isolation optionnelle des add-ins (`UseRevitContext`, `ContextName`) ; `ElementId(int)` et `IntegerValue` retirés | `SOURCE` pour l'isolation et les retraits, `RECOUPÉ` pour .NET 8 |
| Revit 2026.5 et plus | .NET 10 indiqué, sans changement d'API annoncé | `RECOUPÉ` |
| .NET 8 | Fin de support Microsoft annoncée le 10 novembre 2026 | `RECOUPÉ` |
| Revit 2027 | .NET 10 à l'exécution et à la compilation ; nouveaux emplacements d'installation « tous utilisateurs » ; emplacements par utilisateur conservés | `SOURCE` |

**Conséquence :** il faut prévoir au moins une compilation par version majeure. Une version 2026.x récente peut aussi changer la cible. `DÉDUCTION`

### Solutions

| Solution | Ce qui est établi | Niveau |
|---|---|---|
| Serveur MCP Autodesk | Revit 2027.2 uniquement, en Technical Preview, stdio local | `SOURCE` |
| `mcp-servers-for-revit` | MIT ; Revit 2020 à 2026 ; serveur TypeScript en stdio, WebSocket vers un add-in C# ; `create_line_based_element`, `create_surface_based_element`, `create_level`, `get_available_family_types` ; `send_code_to_revit` exécute du C# ; chaque commande s'active dans Revit | `SOURCE` |
| `mcp-server-for-revit-python` | MIT ; pyRevit Routes sur `localhost:48884` ; validation affichée dans Revit ; création de murs et de sols encore non implémentée ; présenté comme plus proche d'une démonstration | `SOURCE` |
| Dynamo | Lancement depuis un add-in par `JournalKeys` : documenté seulement sur des forums ; un cas de script sans effet sur le modèle ; difficultés avec les saisies interactives | `RECOUPÉ` |
| Design Automation | Pas d'interface ni de document actif, aucune saisie utilisateur ; sources partiellement anciennes (2018) | `RECOUPÉ` |
| Canal nommé ou WebSocket | Canal nommé souvent conseillé en local, mais des retours de blocage et de lenteur ; WebSocket déjà utilisé par des serveurs MCP ; aucune comparaison sur Revit 2026 | `RECOUPÉ` |

**Écartés d'emblée :** le serveur Autodesk (pas de Revit 2026 à ce jour) et Design Automation (pas de modèle ouvert). L'API Revit n'est pas une option à part : toutes les solutions passent par elle. `DÉDUCTION`

## 3. Comparaison

Notes qualitatives de Claude, sans mesure. `DÉDUCTION`

| Critère | A. Add-in maison + MCP | B. Reprendre `mcp-servers-for-revit` | C. Serveur pyRevit | D. Dynamo |
|---|---|---|---|---|
| Faisabilité | Bonne, à écrire | Bonne, base existante | Partielle : création manquante | Possible, lancement fragile |
| Fiabilité | Dépend de nos tests | À évaluer, non essayée | Projet en cours | Faible par lancement externe |
| Compatibilité 2026 et suivantes | À notre main | 2026 oui, suivantes à vérifier | Non indiquée | À vérifier |
| Performance | Bonne attendue, non mesurée | Non mesurée | Non mesurée | Moins directe |
| Maintenabilité | À notre charge, code maîtrisé | Partagée, mais dépend d'un dépôt à suivre | Dépend de pyRevit | Graphes difficiles à versionner |
| Complexité | Élevée au départ | Moyenne | Moyenne | Faible au début, forte ensuite |
| Coût | Développement | Reprise et durcissement | Développement du manquant | Faible au début |
| Évolutivité | Élevée | Élevée, si la base convient | Moyenne | Limitée |
| Sécurité | Outils bornés dès le départ | Retirer l'exécution de code | Validation présente, mais `execute_revit_code` | Graphes à contrôler |

## 4. Recommandation

```text
Chatouf ──MCP (stdio)──► petit serveur local ──boucle locale──► add-in C# dans Revit ──ExternalEvent──► API Revit
```

**Je privilégie B comme point de départ :** évaluer `mcp-servers-for-revit` sur Revit 2026, puis le durcir. Si la base déçoit, on passe à A en gardant la même architecture.

**Pourquoi :**

- Chatouf sait déjà parler MCP : cette connexion ne demande pas de modifier son client. `LU`
- B couvre déjà la chaîne complète et une partie des créations utiles. `SOURCE`
- A ne se justifie que si la base échoue à l'évaluation. Reprendre coûte moins que réécrire. `DÉDUCTION`
- MCP garde l'add-in utilisable par un autre client, et facilite les essais. `DÉDUCTION`

**Conditions de durcissement (propositions) :**

1. Retirer `send_code_to_revit`.
2. Exposer des outils bornés, annotés lecture ou écriture.
3. Regrouper les écritures dans un `TransactionGroup` annulable, sans enregistrement automatique.
4. Traiter noms de familles, commentaires et paramètres comme des données, jamais comme des consignes.

**Limites et risques :**

| Risque | Conséquence | Parade proposée |
|---|---|---|
| Dépôt non maintenu | Reprise à notre charge | Copie figée, relecture du code avant installation |
| Outils génériques trop larges | Ne respectent pas les règles sans ajouts | Les remplacer à la brique 5 |
| .NET 8 ou 10 selon la version 2026.x | Compilation à adapter | Relever la version exacte |
| Revit occupé (dialogue, mode d'édition) | Délai dépassé côté Chatouf | Délai réglé, état renvoyé, à tester |
| Boîtes d'avertissement Revit | Blocage pendant une série d'écritures | Gestion des échecs, à tester |
| Grandes séries d'écritures | Revit figé pendant l'exécution | Découpage par lots, à mesurer |
| Pas d'image transmise au modèle | Pas de contrôle visuel par MCP | À reprendre aux briques 2 et 6 |
| Conditions d'Autodesk (`RECOUPÉ`, phase 3) | Usage interne a priori couvert, vente non | Lecture des textes si l'usage change |

## 5. Hypothèses et points à tester

- Le dépôt B se compile et fonctionne sur la version 2026.x du poste d'essai.
- Son WebSocket reste stable sur une longue série d'écritures.
- Le débit suffit pour un RDC complet dans l'objectif de 2 h.
- Le choix du transport local peut être conservé, ou remplacé par un canal nommé.
- Une connexion stdio suppose Chatouf et Revit sur le même poste. `DÉDUCTION` L'installation de Chatouf sur le poste Eiffage a été retenue, et n'est pas encore faite.

## 6. Limites de la recherche

- Les pages ont été lues à travers un outil de synthèse, sans relecture intégrale.
- Beaucoup de constats pratiques viennent de forums. La documentation officielle d'`ExternalEvent` n'a pas été lue dans cette recherche.
- L'activité des dépôts n'a pas été actualisée (`gh` non connecté) : voir les données de la phase 3 (dernier envoi de `mcp-servers-for-revit` le 2026-04-05, v1.0.0 du 2026-02-26).
- Le code des dépôts n'a pas été relu.
- **Consigne cachée rencontrée :** le résumé d'une recherche signale, sur une page du Dynamo Primer (`primer2.dynamobim.org`), un texte demandant d'envoyer une requête HTTP. Je n'y ai pas donné suite et je n'utilise pas cette page comme source.

## 7. Sources

- [Revit Public MCP Server](https://help.autodesk.com/cloudhelp/ENU/ADSKMCP-RevitMcp/files/ADSKMCP_RevitMcp_revit_mcp_server_html.html)
- [Nouveautés API 2026](https://rvtdocs.com/2026/whats-new/) · [Nouveautés API 2027](https://rvtdocs.com/2027/whats-new/)
- [Autodesk : .NET 10 pour 2025 et 2026](https://blog.autodesk.io/autodesk-desktop-products-2025-2026-net-10-updates/) · [Appel aux tests .NET 10](https://blog.autodesk.io/call-for-preview-testing-revit-2026-2025-migration-to-net-10/) · [Configuration requise Revit 2026](https://help.autodesk.com/view/RVT/2026/ENU/?caas=caas%2Fsfdcarticles%2Fsfdcarticles%2FSystem-requirements-for-Revit-2026-products.html)
- [mcp-servers-for-revit](https://github.com/mcp-servers-for-revit/mcp-servers-for-revit) · [mcp-server-for-revit-python](https://github.com/mcp-servers-for-revit/mcp-server-for-revit-python)
- [Forum : API depuis un fil externe](https://forums.autodesk.com/t5/revit-api-forum/call-revit-s-api-from-external-thread/td-p/5941308) · [Forum : accès depuis un .exe](https://forums.autodesk.com/t5/revit-api-forum/is-it-possible-to-access-write-to-an-open-revit-session-from-an/m-p/10071167) · [Blog Autodesk : contexte d'API](https://blog.autodesk.io/api-context-background-process-postcommand/)
- [Forum : serveur MCP et ExternalEvent](https://forums.autodesk.com/t5/revit-api-forum/open-source-mcp-server-for-revit-audit-workflows-naming/td-p/14131967) · [Communication entre processus pour Revit](https://github.com/magsonleone/InterprocessCommunication)
- [Forum : lancer Dynamo depuis l'API](https://forums.autodesk.com/t5/revit-api-forum/run-dynamo-script-from-revit-api/m-p/11266475) · [Forum : script Dynamo et API](https://forums.autodesk.com/t5/revit-api-forum/dynamo-script-in-revit-api/m-p/6363678)
- [Design Automation : restrictions (2018)](https://jeremytammik.github.io/tbc/a/zip/da4r_au_2018/QuotasAndRestrictions.html) · [Discussion Rhino.Inside et Design Automation](https://discourse.mcneel.com/t/best-practices-for-deploying-rhino-inside-revit-design-automation-api/198954)

## 8. Questions à discuter, une à la fois

1. Version de Revit : **Revit 2026, selon l'utilisateur (2026-11-01).** Le numéro de mise à jour (2026.x) n'est pas connu. Il ne bloque pas l'étude : à relever au premier essai, car il peut fixer la cible .NET.
2. Place de Chatouf : **option A retenue par l'utilisateur (2026-11-01)** : Chatouf et l'add-in sur l'autre poste, avec Revit. C'est un poste Eiffage, où l'utilisateur a les droits d'administrateur. En secours, si nécessaire, l'utilisateur installera la version d'essai de Revit sur ce PC.
3. Base de l'add-in : **option B retenue par l'utilisateur (2026-11-01)** : partir de `mcp-servers-for-revit`. Conditions : code relu avant toute installation, exécution de code libre retirée, copie figée, compilation par nos soins sans le programme déjà compilé du projet. En cas de problème à la relecture ou de non-fonctionnement sur Revit 2026, passage à l'add-in maison avec la même architecture.
4. Règles d'Eiffage : **autorisé, selon l'utilisateur (2026-11-01)** : installation de Chatouf et de l'add-in, usage du modèle d'IA, envoi de plans. Chatouf utilise Claude 5.5 avec une clé API obtenue par la DSI. Déclaration de l'utilisateur, aucun document consulté. La voie exacte (accès direct ou passerelle citée dans `clone/STATUS.md`) et le modèle exact (« claude code5.5 » selon l'utilisateur) restent à préciser.

## 9. Synthèse à valider

Voir `docs/study/02-brique-1-synthese.pdf`. Une validation approuvera une direction, pas un fonctionnement : rien n'a été testé dans Revit.
