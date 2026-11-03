# Vérification des briques validées (2026-11-02)

Demandée par l'utilisateur après la validation de la brique 4 : vérifier avec Perplexity et Claude sur Chrome. **Les réponses de Perplexity ne valent pas preuve (D-006).**

## 1. Claude sur Chrome et lecture directe : fait

| Point | Résultat | Effet |
|---|---|---|
| Model Checker, page officielle | Toujours refusée dans Chrome (`AccessDenied`) | Non vérifiable à la source |
| Model Checker, [forum Autodesk](https://forums.autodesk.com/t5/revit-api-forum/model-checker-api-in-revit-2026-no-longer-supported/m-p/13812836) | Réponse acceptée d'avril 2025, lue dans Chrome jusqu'au début : retrait de la prise en charge des API à l'avenir ; suite coupée par l'outil | D-013 confortée, sur la seule foi du forum. État 2026-2027 non vérifié |
| Solibri, [formats pris en charge](https://help.solibri.com/hc/en-us/articles/1500003935681-Supported-File-Formats) | Aide officielle lue : formats natifs SMC et SMCT ; import IFC, IFCZIP, ZIP, DWG (géométrie 3D seulement), PDF, XLS/XLSX, nuages de points. RVT absent de la liste | Le passage par IFC monte d'`EXPERTISE` à `LU`. Un module Revit n'est ni confirmé ni exclu par cette page |
| Text2BIM, [arXiv 2408.08054](https://arxiv.org/html/2408.08054) | Version HTML actuelle : 25 consignes, 3 passages, 3 LLM, 534 modèles IFC, y compris intermédiaires ; 30 règles dans Solibri ; moyennes le plus souvent au-dessus de 0,95, avec des cas à 0,8889 ou 0,90 ; lue à travers un outil de synthèse | **Correction :** les 99,4 % et 99,2 % du rapport de la brique 4 venaient d'extraits et ne figurent pas dans le résumé relu de cette version |
| Text2BIM, comparaison | Pas de témoin à agent unique. Pas de comparaison à un plan source : l'adhésion à la consigne est jugée par des experts | Conforte l'absence de comparaison (D-014) et la nécessité de comparer au plan (D-013) |
| Text2BIM, IDS | Selon les auteurs, IDS couvre l'information sémantique, sans conditions géométriques complètes, à la date de l'article | Conforte l'écart de l'option IFC + IDS (D-013) |
| [mcp-servers-for-revit](https://github.com/mcp-servers-for-revit/mcp-servers-for-revit) | README : Revit 2020-2026, licence MIT ; une seule version publiée, v1.0.0 ; 16 tickets et 13 demandes de fusion ouverts ; `send_code_to_revit` présent, avec un mode de transaction récent. Date du dernier commit non relevée | **Revit 2027 non indiqué :** à traiter au regard de l'exigence « 2026 et versions ultérieures ». Le retrait de l'exécution de code libre (D-009) reste nécessaire |
| Solibri Autorun | Guide officiel non trouvé : l'adresse essayée, supposée par Claude, renvoie une 404. Seules les notes de version restent lues | Inchangé |

Ces lectures ne remettaient aucune décision en cause. La section 2 apporte une question sur D-009.

## 2. Perplexity : lancé par l'utilisateur, réponses contrôlées

6 requêtes (`V1` à `V6`), résultats dans `docs/research/perplexity/resultats/`. **Coût réel : 0,03796 $** (somme des coûts enregistrés), pour un majorant annoncé de 0,0420 $.

| Requête | Réponse de Perplexity | Contrôle | Effet |
|---|---|---|---|
| V5 | Alternative `KenLP/RevitMCPServer`, Revit 2025-2027 | **API GitHub et README lus :** MIT, créé le 2026-04-15, dernier envoi le 2026-10-25, 16 étoiles, 0 ticket ouvert. README : C# dans Revit avec `IExternalEventHandler`, serveur stdio ; pas d'exécution de code libre ; simulation, jeton, boucle locale, journal, relecture, validation facultative, lots atomiques. R2025 non testé sur une installation réelle. **Code non relu** | **À soumettre à l'utilisateur :** candidat à comparer à la base de D-009 |
| V5 | Dépôt retenu « actif en novembre 2026 » | **Faux ou non établi :** API GitHub : dernier envoi le 2026-04-05, licence MIT, 423 étoiles, 29 tickets et demandes de fusion ouverts, non archivé | Maintenance à considérer comme ralentie depuis 7 mois. Réponse de Perplexity écartée |
| V2 | Solibri : fédération de modèles Revit natifs | **Confirmé :** [offres Solibri](https://www.solibri.com/our-offerings) : à partir d'Essential ; RVT absent de la [page de l'aide](https://help.solibri.com/hc/en-us/articles/1500003935681-Supported-File-Formats) | **Correction de D-013 à noter :** l'IFC n'est pas la seule voie, selon l'offre. L'offre de l'utilisateur n'est pas connue. Option retenue inchangée : Solibri reste sur un autre poste |
| V2 | Règles personnalisées et Autorun selon l'offre | **Confirmé :** règles à partir d'Advanced ; [Autorun](https://www.solibri.com/solutions/automated-workflows) dans Advanced, Premium, Security+ et l'ancien Solibri Office, 100 jetons par exécution réussie | Utile si le contrôle Solibri s'étend plus tard |
| V3 | `TransactionGroup` ne permet pas d'annuler plus tard après validation | **Non confirmé à la source**, cohérent avec `EXPERTISE` | **Conséquence pour `annuler_lot` (D-011) :** prévoir la suppression des éléments notés au lot, et le retour des niveaux et des types. À tester |
| V3 | Traitement des boucles internes par `Floor.Create` : incertain | Cohérent avec la brique 5 : non documenté dans ce qui a été lu | Reste à tester |
| V3 | Les jonctions ne remplacent pas `LocationCurve.Curve` | Non confirmé à la source. Cohérent avec la limite notée en D-013 | À tester |
| V1 | Citation d'Autodesk : API non prise en charge à partir de la v10.0, outils gratuits pour les utilisateurs de Revit | Page officielle toujours refusée. Le forum va dans le même sens | D-013 confortée. Revit 2027 non confirmé |
| V4 | Aucune comparaison directe entre agent unique et plusieurs agents, ni mesure de fausses alarmes | Même constat que nos recherches ; une absence ne prouve pas qu'aucune étude n'existe | D-013 et D-014 inchangées |
| V4 | Text2BIM : environ 70 % des problèmes résolus | Non contrôlé | Chiffre non repris |
| V6 | Méthode vectorielle : F1 de 98,1 % pour les lignes de mur et 84,9 % pour les murs | **Chiffres confirmés dans Chrome** ([Li et al., 2025](https://www.mdpi.com/2075-5309/15/22/4048), résumé). Perplexity la range parmi les méthodes à règles, mais le résumé mentionne un découpage de données d'environ 8:1:1 : méthode et données à lire | **Risque pour D-010 :** résultat étranger à nos fichiers, mais 84,9 % reste sous le seuil d'exactitude de 90 % du cadrage. La fiche validée reste indispensable |
| V6 | Causes d'échec : calques, coupures, blocs, murs à une seule ligne | Plausible, sources mêlant articles et retours techniques | À intégrer aux doutes de `analyser_plan` et aux essais |
| V6 | Géométrie à règles souvent au-dessus de 95 %, parfois 99-100 % | **Non contrôlé**, protocoles variables | Chiffre non repris |

**Bilan :** aucune décision n'est modifiée à ce stade. Une question à l'utilisateur sur D-009, et des corrections à reporter au rapport final : Text2BIM, Solibri et Revit, `annuler_lot`, seuil d'exactitude.

## 3. Relecture ciblée des deux dépôts (D-015)

Branche `main`, le 2026-11-02. **Relecture ciblée sur la connexion, la sécurité et les créations de voiles et de sols, pas la relecture complète exigée par D-009.** Lignes marquées `LU` : relevées directement dans le code public. Le reste : lu à travers un outil de synthèse. Rien n'a été installé ni exécuté.

| Point | `mcp-servers-for-revit` | `KenLP/RevitMCPServer` |
|---|---|---|
| Écoute réseau | **`new TcpListener(IPAddress.Any, _port)`, port 8080 fixe** (`plugin/Core/SocketService.cs:87`, `:105`, `LU`) : toutes les interfaces | **`http://127.0.0.1:{_port}/`** (`src/RevitAddin/Server/McpHttpServer.cs:58`, `LU`) : poste local seulement |
| Authentification | **Aucune trouvée** dans `SocketService.cs` (recherche `LU`) | Jeton aléatoire de 32 octets, créé au démarrage (`src/RevitAddin/App.cs:82`, `:304`, `LU`), écrit en clair dans `%APPDATA%` |
| Exécution de code libre | **Oui**, compilation Roslyn sans bac à sable (`ExecuteCodeEventHandler.cs`) | Aucune d'après le README ; packs facultatifs, chargés par `LoadFromAssemblyPath` (`src/RevitAddin/Packs/PackLoader.cs:59`, `LU`) |
| Validation et simulation | Non relevées | Simulation ; mode `preview_required` désactivé par défaut (`WriteGate.cs`) |
| Type de voile ou de sol | Premier type si absent ou introuvable (brique 5) | Premier type si le nom manque ; erreur si le nom est introuvable |
| Haut de voile par contrainte | Non | Non : hauteur libre, décalage nul |
| Trémies dans le sol | Non | Non : une seule boucle |
| Relecture après écriture | Non relevée | Longueur et niveau du voile, ni le type ni la hauteur |
| Versions | README : 2020-2026 | Doc : 2026 et 2027 « testés », méthode non décrite ; 2025 compilé seulement |

**Constats (`DÉDUCTION`) :**

- **Risque sérieux sur la base de D-009 :** tel quel, tout poste capable de joindre le port 8080 pourrait envoyer des commandes à Revit, y compris du code C#, sauf blocage par un pare-feu, non vérifié. Retirer l'exécution de code, comme le prévoit D-009, ne suffit pas : il faut aussi limiter l'écoute au poste local et ajouter une authentification. **Ce dépôt ne doit pas être installé tel quel.**
- **Second candidat :** son transport est nettement plus sûr. Restent à traiter : la vérification que les outils ne dépassent pas le besoin, l'absence de contrôle d'origine dans le serveur HTTP (le jeton reste exigé), la désactivation des packs, et un projet récent porté par peu de personnes. Une copie figée limite ce dernier risque.
- **Dans les deux cas,** les outils de création ne respectent pas nos règles : les 13 outils métier restent à développer (D-011, D-013, D-014).
