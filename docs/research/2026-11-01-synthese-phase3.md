# Phase 3 — Synthèse croisée (coffre, Perplexity, expertise)

> **Note du 2026-11-01 :** cette recherche a été faite avant la lecture de `Revit_Etude_Besoin.md`. Sa conclusion et ses options ne répondent pas à ce besoin. Voir `docs/study/00-diagnostic-initial.md`, qui indique ce qui reste réutilisable.

Date : 2026-11-01. Prépare la phase 4. **Rien ici n'est validé par l'utilisateur.**

## Niveaux de preuve

| Étiquette | Sens |
|---|---|
| `CONFIRMÉ` | Lu sur la page de la source primaire ou relevé sur l'API officielle ce jour, via un outil d'extraction |
| `RECOUPÉ` | Vu dans des résultats de recherche, page complète non lue |
| `NON VÉRIFIÉ` | Affirmé par Perplexity ou une source secondaire, sans contrôle réussi |
| `DÉDUCTION` | Raisonnement de Claude à partir des sources |
| `EXPERTISE` | Connaissance de Claude (source C), non sourcée ici |
| `À VALIDER` | Décision ou information qui revient à l'utilisateur |

## 1. Conclusions

1. **Un chat générique dans Revit se distingue peu.** Autodesk Assistant est intégré à Revit 2027 et des add-ins de chat existent déjà pour environ 10 à 15 $. `DÉDUCTION`
2. **Il reste de la place sur quatre points :** Revit 2024 à 2026, confidentialité, écritures validées avant exécution, outils propres à votre métier. Leur intérêt réel reste à vérifier. `DÉDUCTION`
3. **L'IA ne peut pas modifier une maquette sans contrôle.** Les meilleurs résultats vérifiés sont de 56 % en interrogation et de 49,5 % en édition, avec au plus 3,4 % de tâches d'édition entièrement réussies. Ils portent sur IFC, pas sur Revit natif. `CONFIRMÉ`
4. **Tester avant de construire.** Un test en lecture seule, sur une tâche réelle et une maquette non confidentielle, coûte peu et peut invalider le besoin d'un add-in. Recommandation.
5. **Deux réponses de votre part peuvent changer l'architecture :** usage interne ou produit à vendre, et données autorisées à sortir de la machine. `À VALIDER`

## 2. Ce que la vérification a corrigé

Perplexity a donné des erreurs sur des points importants. **Ses réponses brutes ne doivent pas être citées sans ce tableau.**

| Perplexity (`sonar`) | Vérification |
|---|---|
| `mcp-servers-for-revit` : aucune release trouvée, dépôt actif fin octobre 2026 | v1.0.0 du 2026-02-26 ; **dernier push le 2026-04-05** (API GitHub) `CONFIRMÉ` |
| `mcp-server-for-revit-python` : mis à jour le 2026-10-30 | Dernier push le 2026-10-26, aucune release GitHub (API GitHub) `CONFIRMÉ` |
| `mcp-server-for-revit-dotnet` : actif, mis à jour le 2026-10-13 | Dernier push le **2025-10-31**, 7 étoiles, licence non détectée (API GitHub) `CONFIRMÉ` |
| `LuDattilo/revit-mcp-server` : actif le 2026-10-31 | Dernier push le **2026-07-03**, v2.2.1 du 2026-04-09, Revit 2023 à 2026 (API GitHub) `CONFIRMÉ` |
| Étude de 2026-05 : 80 % avec 29 outils | Ces 80 % sur 99 requêtes viennent d'un **travail antérieur**. L'étude elle-même obtient **56 % au mieux** sur 514 questions de test `CONFIRMÉ` |
| Liste des outils Autodesk introuvable | Liste obtenue sur la page Autodesk (section 3) `CONFIRMÉ` |
| Rétention d'Anthropic déduite de la politique pour non-utilisateurs | Source inadaptée ; voir section 6 `CONFIRMÉ` |
| 48,3 % d'échecs liés à l'API et 238 erreurs sur 31 tâches Revit | Article inaccessible (403) ; **chiffres à ne pas citer** `NON VÉRIFIÉ` |

Les réponses Q3, Q6 et Q7 ont aussi été coupées par la limite de 1 500 tokens. La fin de Q6, sur le RGPD, est inexploitable.

## 3. Solutions existantes

### Serveurs MCP (état au 2026-11-01)

| | `mcp-server-for-revit-python` | `mcp-servers-for-revit` | Revit Public MCP Server |
|---|---|---|---|
| Activité | Push le 2026-10-26, 222 étoiles, 30 issues et PR ouvertes | Push le 2026-04-05, 417 étoiles, 28 issues et PR ouvertes | Technical Preview |
| Version | Aucune release GitHub | v1.0.0, Revit 2020 à 2026 | Revit 2027.2 uniquement `RECOUPÉ` |
| Validation humaine | Dans Revit, écritures et code `DÉCLARÉ` | Aucune décrite | « Review the proposed changes » ; confirmation citée pour `delete_elements` et les retraits de filtres, tris et regroupements de nomenclature |
| Créer des éléments de bâtiment | `place_family` | Murs, sols, niveaux, etc. | **Aucun outil de ce type dans la liste** `DÉDUCTION` |

### Outils Autodesk

Liste lue sur la page *Tools and Language Support*, via un outil d'extraction : 39 outils. `CONFIRMÉ`, à relire sur la page avant d'en dépendre.

- **Read (8) :** `get_running_revit_instances`, `get_active_context`, `query_model`, `get_element_data`, `select_elements`, `show_elements`, `open_view`, `export_views`.
- **Write (ajoute 3) :** `modify_element_parameters`, `move_elements`, `rotate_elements`.
- **Experimental (ajoute 28) :** notamment `delete_elements`, `tag_elements`, `create_sheet`, `create_section_view`, `create_plan_views`, `create_schedule`, `get_rooms`, `get_room_boundaries`, `export_ifc`, `export_gbxml`.

### Assistants dans Revit

| Produit | Ce qui est établi | Niveau |
|---|---|---|
| Autodesk Assistant | Aide, interrogation du modèle, modification (« Create a floor plan for Level 2 ») ; compte Autodesk requis ; la page lue ne décrit ni confirmation ni annulation | `CONFIRMÉ` |
| Autodesk Assistant | Revit 2027 et plus ; historique stocké dans le cloud ; pas d'entraînement chez les fournisseurs tiers ; prix autonome non trouvé | `NON VÉRIFIÉ` (FAQ en 403) |
| DWD AI Assistant | Chat intégré ou serveur MCP local, 9,95 $/mois, clé OpenAI personnelle pour le chat | `CONFIRMÉ` (fiche du Marketplace) |
| BIM X Board | Panneau IA, 15 $, clé OpenAI ou Azure personnelle | `RECOUPÉ` |
| Glyph Copilot, Pele | Cités par des comparatifs | `NON VÉRIFIÉ` |

**Non couvert :** cette liste n'est pas exhaustive, et aucun de ces produits n'a été essayé.

## 4. Fiabilité des IA sur le BIM

| Étude | Tâche | Résultat | Niveau |
|---|---|---|---|
| BIM-Edit, arXiv 2606.20146 (prépublication) | 324 éditions IFC | 49,5 % de score moyen au mieux ; au plus 3,4 % de tâches entièrement résolues | `CONFIRMÉ` |
| Hellin et al., arXiv 2605.01698 (TU Munich) | 514 questions de test sur IFC, modèles GLM uniquement | 56 % au mieux ; modèle plus petit : 15 à 31 % | `CONFIRMÉ` |
| Alwashah et al., *Automation in Construction*, 2026 | 31 tâches de modélisation | Fiabilité de 0,49 à 0,60 ; 46 % de temps en moins, mais 32 % de corrections en plus par rapport au script manuel | `RECOUPÉ` |
| ISARC 2026 | Banc propre aux auteurs | Jusqu'à 90 % | `NON VÉRIFIÉ` |

**Limites :** ces bancs ne sont pas comparables entre eux. Ils portent surtout sur IFC, pas sur l'API Revit, et Hellin et al. n'ont testé que des modèles GLM, sur une seule exécution. Ils ne prédisent donc pas le résultat de votre cas. Les auteurs de l'étude de Munich jugent aussi leur plafond insuffisant pour un usage sans supervision dans des tâches critiques.

**Conséquences :** `DÉDUCTION`

- Une tâche ne doit compter comme réussie qu'après contrôle du résultat dans la maquette.
- Le gain à mesurer inclut le temps de correction, comme le montre l'étude d'Alwashah.
- Un modèle local plus petit risque de perdre nettement en qualité : l'étude de Munich va dans ce sens, mais elle ne teste pas les modèles que vous utiliseriez.
- La maquette ne tient pas dans le contexte : il faut des outils de requête ciblés. `EXPERTISE`, cohérent avec les études citées par Perplexity.

## 5. Sécurité des écritures

| Point | Contenu | Niveau |
|---|---|---|
| Serveurs MCP locaux | Consentement et commande affichée avant installation en un clic ; `stdio` recommandé pour limiter l'accès ; isolation conseillée (version 2025-11-25 de la spécification) | `CONFIRMÉ` |
| Pas de norme d'approbation trouvée | La page de sécurité lue ne définit ni « dry run » ni approbation de chaque appel d'outil | `CONFIRMÉ` pour cette page |
| Transactions Revit | Écriture impossible hors transaction ; `TransactionGroup` annule un ensemble ; `Assimilate` regroupe l'annulation | `NON VÉRIFIÉ` ici, cohérent avec `EXPERTISE` |
| Injection de consignes | Un résultat d'outil peut manipuler l'agent | `NON VÉRIFIÉ` ici (page Microsoft citée), cohérent avec `EXPERTISE` |

**Risque propre à ce projet :** un nom de famille, un commentaire ou un paramètre d'une maquette reçue peut contenir une consigne cachée. Ces textes doivent être traités comme des données, jamais comme des instructions. `EXPERTISE`

**Garde-fous recommandés :**

1. Lecture seule par défaut.
2. Outils d'écriture bornés, sans exécution de code libre.
3. Plan d'action affiché et validé avant toute écriture : c'est le contrat déjà envisagé dans le coffre.
4. Exécution dans un `TransactionGroup`, annulée en bloc en cas d'échec.
5. Aucun enregistrement ni synchronisation automatique, et aucune relance automatique d'une écriture.
6. Journal local de chaque action.

## 6. Confidentialité (OL-203)

| Service | Établi | Niveau |
|---|---|---|
| API et offres commerciales Anthropic | Pas d'entraînement par défaut, sauf retour volontaire ou accord explicite | `CONFIRMÉ` (page du 2026-08-18) |
| API Anthropic | Suppression sous 30 jours ; jusqu'à 2 ans en cas de violation des règles d'usage | `CONFIRMÉ` (page du 2026-07-01) |
| Zéro rétention Anthropic | Sur accord et par organisation ; API éligibles et Claude Code Enterprise ; pas les offres grand public | `CONFIRMÉ` |
| Claude Free, Pro, Max | Régime distinct ; jusqu'à 5 ans si l'amélioration du modèle est activée | `NON VÉRIFIÉ` |
| API OpenAI | Pas d'entraînement par défaut ; zéro rétention sous conditions | `NON VÉRIFIÉ` (403) |
| Azure OpenAI | Dépend des fonctions activées ; source : réponse Microsoft Q&A | `NON VÉRIFIÉ` |
| AWS | Rien d'exploitable | Lacune |
| Ollama | Appel d'outils, appels parallèles et streaming documentés ; aucune donnée sur le matériel ou la fiabilité | `CONFIRMÉ` |
| RGPD | Rien d'exploitable dans la recherche | Lacune : avis juridique à prévoir |

**Point de vigilance :** Claude Desktop avec un abonnement personnel ne relève pas du même régime que l'API. Les workflows du coffre passent justement par Claude Desktop. `DÉDUCTION`

Les contrats de vos clients peuvent être plus stricts que les politiques des fournisseurs. Ils n'ont pas été étudiés. `À VALIDER`

## 7. Conditions d'Autodesk

Pages légales inaccessibles à la lecture directe (403). **Tout ce qui suit est `RECOUPÉ` par des extraits et n'est pas un avis juridique.**

- Les API servent en principe à développer **pour un usage interne**. Un usage commercial, par exemple un produit vendu, demande une licence développeur distincte.
- Autodesk interdit d'utiliser ses offres pour copier ou rétroconcevoir ses produits, y compris par entraînement d'un modèle. Selon son annonce, l'entraînement sur vos propres modèles et données reste permis sous cette réserve.
- Aucune clause explicite trouvée sur l'envoi de données Revit à une IA tierce.

**À faire si le projet vise la vente :** lire les textes en vigueur (Conditions générales section 8.3, *Acceptable Use*, *APS Terms*) et prendre un avis juridique.

## 8. Technique d'un panneau de chat

| Sujet | Constat | Niveau |
|---|---|---|
| Interface | Panneau ancrable WPF (`IDockablePaneProvider`) : voie documentée | `NON VÉRIFIÉ` ici, cohérent avec `EXPERTISE` |
| WebView2 | Possible, mais problèmes d'interopérabilité signalés dans un panneau ; conflit avec CEF sur Revit 2025 et antérieurs | `RECOUPÉ` |
| Appels à Revit | Via `ExternalEvent`, jamais depuis le thread de l'IA | `NON VÉRIFIÉ` ici, cohérent avec `EXPERTISE` |
| Frameworks | Revit 2027 : .NET 10 ; coffre : .NET Framework 4.8 pour 2024, .NET 8 pour 2025-2026 | `RECOUPÉ` |
| Conflits de DLL | Isolation optionnelle depuis Revit 2026 (`UseRevitContext`, `ContextName`) ; partage étendu en 2027 ; **rien d'équivalent côté Autodesk pour 2024-2025** dans les sources trouvées ; un développeur signale un échec sur 2026.1 | `RECOUPÉ` |

**Conséquence :** couvrir Revit 2024 à 2027 revient à maintenir trois cibles .NET et à tester quatre versions. C'est le principal coût d'un add-in maison. `DÉDUCTION`

**Architecture à envisager si un add-in se justifie :** `EXPERTISE`

```text
Panneau WPF ── service IA asynchrone (fournisseur interchangeable)
     │                    │ propose
     └── validation ◄── PLAN D'ACTION
                 │ approuvé
                 ▼
     ExternalEvent ──► outils bornés ──► TransactionGroup ──► Revit
                 ▲
     Serveur MCP local (optionnel, mêmes outils)
```

DWD montre qu'un même add-in peut offrir un chat intégré et un serveur MCP.

## 9. Options pour la phase 4

| Option | Pour | Contre | Quand |
|---|---|---|---|
| **A. Tester l'existant** (serveur MCP + client Claude) | Très peu de développement, mesure rapide | Pas d'interface dans Revit ; données envoyées au fournisseur | Toujours en premier |
| **B. Acheter ou adopter** (Assistant, DWD) | Immédiat | Peu de contrôle ; Assistant lié à Revit 2027 ; fournisseur imposé | Si le besoin est générique |
| **C. Étendre un serveur MCP** avec vos outils | Réutilise un code MIT | Dépend de pyRevit ou d'un dépôt peu actif | Si le client externe suffit |
| **D. Add-in maison** | Maîtrise complète | Le plus coûteux à maintenir ; licence à vérifier si vente | Si A à C laissent un écart mesuré |

**Recommandation :** commencer par A en lecture seule, sur une ou deux tâches réelles, avec une mesure du temps gagné. C'est aussi le premier test déjà prévu dans le coffre et le critère de réussite qu'il propose. Choisir ensuite B, C ou D selon le résultat.

## 10. Décisions et informations à obtenir

Questions à poser progressivement en phase 4. `À VALIDER`

1. « Revit chatouf » est-il bien le projet BIM x IA du coffre, et que recouvre le nom ?
2. Pour qui : vous seul, une équipe, ou un produit à vendre ?
3. Quelles tâches réelles, et combien de temps prennent-elles aujourd'hui ?
4. Quelles versions de Revit utilisez-vous vraiment ? Avez-vous accès à 2027.2 ?
5. Quelles données peuvent sortir de la machine, et sous quel contrat client ?
6. L'interface dans Revit est-elle indispensable ou seulement souhaitée ?
7. Quels sont le budget mensuel et le temps de maintenance acceptables ?

## 11. Limites de cette recherche

- **Rien n'a été testé dans Revit.**
- **Pages inaccessibles (403) :** FAQ Autodesk Assistant, conditions d'Autodesk, article MDPI, page OpenAI.
- **Extraction :** les pages ont été lues par un outil de synthèse, pas intégralement à la main. Les citations légales ou chiffrées doivent être relues sur l'original avant tout usage formel.
- **Modèle :** seul `sonar` a été utilisé. La vérification s'est faite avec les outils web de Claude Code, dont le coût éventuel n'a pas été mesuré.
- **Date :** ces produits évoluent vite ; ces constats valent au 2026-11-01.

## 12. Sources

**Coffre :** voir `docs/research/2026-11-01-source-a-coffre.md`. **Réponses brutes :** `docs/research/perplexity/resultats/`.

**Autodesk**
- [Tools and Language Support](https://help.autodesk.com/cloudhelp/ENU/ADSKMCP-RevitMcp/files/revitmcp_tools.html)
- [Revit Public MCP Server](https://help.autodesk.com/cloudhelp/ENU/ADSKMCP-RevitMcp/files/ADSKMCP_RevitMcp_revit_mcp_server_html.html)
- [Autodesk Assistant in Revit](https://help.autodesk.com/cloudhelp/2027/ENU/Revit-Assistant/files/GUID-620ECD98-53F7-47F1-B700-EEE84F15EBF7.html)
- [Conditions générales](https://www.autodesk.com/company/terms-of-use/en/general-terms) · [Acceptable Use](https://www.autodesk.com/company/terms-of-use/en/acceptable-use) · [APS Terms](https://www.autodesk.com/company/legal-notices-trademarks/terms-of-service-autodesk360-web-services/forge-platform-web-services-api-terms-of-service) · [Annonce sur les conditions](https://adsknews.autodesk.com/en/news/autodesk-terms-changes/)
- [Nouveautés API 2026](https://rvtdocs.com/2026/whats-new/) · [Nouveautés API 2027](https://rvtdocs.com/2027/whats-new/) · [Forum : isolation sur 2026](https://forums.autodesk.com/t5/revit-api-forum/context-isolation-in-revit-2026/td-p/13661248) · [Forum : panneau et Chromium](https://forums.autodesk.com/t5/revit-api-forum/dockablepane-hosting-chromium-browser-in-wpf-page-breaks-desired/td-p/9804954) · [WebView2 et CEF](https://resources.imaginit.com/installation/revit-crashes-when-opening-manage-links-on-some-workstations)

**Produits et dépôts**
- [DWD AI Assistant](https://marketplace.autodesk.com/apps/5ab6f031-389d-4a28-93d0-93435af119ee) · [BIM X Board](https://marketplace.autodesk.com/apps/25c0b608-63d8-4134-a102-4da027236b41)
- [mcp-server-for-revit-python](https://github.com/mcp-servers-for-revit/mcp-server-for-revit-python) · [mcp-servers-for-revit](https://github.com/mcp-servers-for-revit/mcp-servers-for-revit) · [LuDattilo/revit-mcp-server](https://github.com/LuDattilo/revit-mcp-server)

**Études**
- [BIM-Edit](https://www.alphaxiv.org/abs/2606.20146) · [Hellin et al.](https://ar5iv.labs.arxiv.org/html/2605.01698) · [Alwashah et al.](https://digitalcommons.mtu.edu/michigantech-p2/2484/)

**Sécurité et données**
- [MCP, bonnes pratiques de sécurité](https://modelcontextprotocol.io/specification/2025-11-25/basic/security_best_practices)
- [Anthropic, rétention](https://privacy.claude.com/en/articles/7996866-how-long-do-you-store-my-organization-s-data) · [Anthropic, entraînement](https://privacy.claude.com/en/articles/7996868-is-my-data-used-for-model-training) · [Anthropic, zéro rétention](https://privacy.claude.com/en/articles/8956058-i-have-a-zero-data-retention-agreement-with-anthropic-what-products-does-it-apply-to)
- [Ollama, appel d'outils](https://docs.ollama.com/capabilities/tool-calling)
