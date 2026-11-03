# Phase 3 — Source A : coffre-fort documentaire

Date : 2026-11-01. Coffre consulté en lecture seule : `C:\Users\sabin\Desktop\Toufik AI\Cerveau\Feriak Cerveau`. Aucun fichier du coffre n'a été modifié.

**Légende :** `CONFIRMÉ` écrit dans une source primaire ou décidé par l'utilisateur · `DÉCLARÉ` affirmé par une source, jamais testé · `DÉDUCTION` raisonnement du wiki ou de Claude · `HYPOTHÈSE` à valider · `MANQUE` absent du coffre.

## En bref

- Le coffre contient un projet qui correspond au nom du dossier : **BIM x IA / Revit x IA** (`wiki/projects/bim-ia-revit.md`). Le mot « chatouf » n'y apparaît nulle part : le lien entre les deux est une `HYPOTHÈSE`.
- **Rien n'a été testé.** Le coffre décrit des solutions existantes, mais aucune expérience ni aucun résultat de l'utilisateur.
- **Le besoin le moins couvert est l'interface intégrée à Revit.** Les trois serveurs documentés passent par un client externe (Claude Desktop, Claude Code ou Cursor).
- **Autodesk Assistant, intégré à Revit, n'a pas été étudié** dans le coffre. C'est le principal angle mort.
- **La confidentialité des maquettes clients n'est pas tranchée** (OL-203). Elle conditionne l'architecture.

## 1. Besoins exprimés

Source : `wiki/projects/bim-ia-revit.md` (objectif repris de `SETUP_LLM_WIKI.md` §2.2). `CONFIRMÉ` comme intention, sans priorité ni cas d'usage précis.

Permettre à une IA de :

1. comprendre une maquette BIM ;
2. interroger Revit ;
3. sélectionner ou analyser des éléments ;
4. exécuter des actions contrôlées ;
5. automatiser des tâches BIM ;
6. assister les utilisateurs depuis une interface intégrée à Revit.

## 2. Contraintes et décisions existantes

| Point | Contenu | Statut | Source |
|---|---|---|---|
| Versions | Revit 2024 et plus ; 2023 est exclu | `CONFIRMÉ` (D7) | `wiki/decisions.md` |
| Frameworks | .NET Framework 4.8 jusqu'à 2024, .NET 8 pour 2025-2026, .NET 10 pour 2027 | `DÉCLARÉ` | `wiki/projects/bim-ia-revit.md` |
| Plateforme | Windows, Revit complet ; LT et Mac exclus | `DÉCLARÉ` (source commerciale pour LT et Mac) | `wiki/workflows/connexion-claude-revit-mcp-pyrevit.md` |
| Confidentialité | Les données appartiennent aux clients ; rien ne définit ce qui peut sortir | Ouvert (OL-203) | `wiki/open-loops.md` |
| Architecture | Briques explorées, agencement non documenté | Ouvert (OL-201) | `wiki/open-loops.md` |
| Compétences | C#, Visual Studio, Python, IronPython, Dynamo, FastAPI | `DÉCLARÉ` par l'utilisateur | `wiki/projects/bim-ia-revit.md` |
| Premier test prévu | `mcp-server-for-revit-python`, modèle non confidentiel, lecture seule | Proposé, non réalisé | `wiki/projects/bim-ia-revit.md` |

## 3. Solutions documentées

Toutes les lignes sont `DÉCLARÉ` : **aucune n'a été testée**. Relevé du 2026-10-25, à actualiser par la source B.

| | `mcp-server-for-revit-python` | `mcp-servers-for-revit` | Revit Public MCP Server |
|---|---|---|---|
| Éditeur | Communauté | Communauté | Autodesk |
| Statut | Candidat au Marketplace, non certifié | v1.0.0, dernier push le 2026-04-05 | Technical Preview |
| Revit | 2024 à 2027, via pyRevit | 2024 à 2026 dans la cible | 2027.2 uniquement |
| Composant dans Revit | Extension pyRevit + Routes | Add-in C# | Module Autodesk |
| Licence | MIT | MIT | Sous licence Revit 2027 |

### Couverture des besoins selon le coffre

| Besoin | pyRevit | Add-in C# | Autodesk |
|---|---|---|---|
| 1-2. Comprendre, interroger | Oui, outils de lecture de base | Oui (liste à vérifier) | Oui : `Query Model`, `Get Element Data` |
| 3. Sélectionner | **Non** : `get_selected_elements` annoncé, pas disponible | À vérifier | Oui : `Select Elements`, `Zoom to Elements` |
| 4. Actions contrôlées | Validation dans Revit | Activation commande par commande, aucune validation décrite | Serveurs Write et Experimental ; mécanisme à vérifier |
| 5. Automatiser | Code IronPython non isolé | Code C# | À vérifier |
| 6. Interface intégrée | **Non** | **Non** | **Non**, mais Autodesk Assistant existe à part |

Ce tableau est une `DÉDUCTION` à partir des listes d'outils du coffre.

## 4. Idée d'architecture déjà présente

`wiki/concepts/contrat-storyboard-json.md` transpose à Revit un pattern déjà utilisé dans un autre projet (`DÉDUCTION` du wiki) :

```text
demande en langage naturel → analyse → PLAN D'ACTION (fichier) → exécution Revit
└────────── LLM, faillible ──────────┘  └── contrat ──┘  └─ déterministe, testable ─┘
```

Une source commerciale décrit une logique voisine : un fichier de format impose la forme des plans proposés (`wiki/sources/2026-10-25-archaiflow-revit-interior-staging.md`).

`wiki/concepts/paliers-economiques-vs-jalons-techniques.md` fixe un critère de réussite utile : non pas « l'add-in interroge la maquette », mais « une tâche BIM réelle prend deux fois moins de temps ».

## 5. Risques relevés dans les sources primaires

- **Code non isolé.** « Python execution is NOT sandboxed » : la fenêtre de validation est un contrôle humain, pas une restriction technique (`SECURITY.md`).
- **Portée limitée de l'appairage.** Il protège des appels distants non appairés, pas des autres programmes lancés par le même utilisateur Windows (`SECURITY.md`). Ce point n'apparaît pas dans les deux pages de synthèse lues.
- **Dépassement de délai.** Il ne prouve pas que l'opération s'est arrêtée : ne jamais relancer une écriture automatiquement (`SECURITY.md`).
- **Données transmises.** Noms de projet et de client, chemins, paramètres, positions et images de vues peuvent partir chez le fournisseur d'IA (`PRIVACY.md`).
- **Déconnexion.** Elle n'annule ni les modifications faites, ni les réponses déjà transmises (`PRIVACY.md`).
- **Dépendance à pyRevit Routes.** Son API est « in draft form and subject to change » (README). Ce point n'apparaît pas dans les deux pages de synthèse lues.
- **Revit 2027.** « Automated checks do not prove Revit 2027 behavior » (`SECURITY.md`) : le ✅ du comparatif vaut moins qu'il n'y paraît.
- **Changements d'Autodesk.** Les fonctions et les outils peuvent changer avant la version finale (aide Autodesk).

## 6. Écarts à corriger dans le coffre

Simple signalement : **rien n'a été modifié**, cela reste votre décision.

1. `serveurs-mcp-revit.md` donne « Claude Desktop, Cursor » comme clients d'Autodesk. L'aide accepte tout client MCP local en STDIO. Claude Code devrait donc fonctionner (`DÉDUCTION`, non testé).
2. `index-revit-workflow.md` indique « 2027 » pour Autodesk, alors que l'aide limite la préversion à **2027.2**.
3. `bim-ia-revit.md` affiche `last_verified: 2026-09-06` alors que la page a été enrichie le 2026-10-25.

## 7. Informations manquantes

| Manque | Pourquoi c'est important | Qui peut répondre |
|---|---|---|
| Lien entre « Revit chatouf » et `bim-ia-revit` | Détermine tout le périmètre | Utilisateur |
| Utilisateurs visés : vous, une équipe ou un produit à vendre | Change le déploiement, le support et la licence | Utilisateur |
| Cas d'usage prioritaires | Le coffre ne contient qu'une liste générale | Utilisateur |
| Versions de Revit réellement installées | Écarte des solutions, notamment Autodesk si absence de 2027.2 | Utilisateur |
| Données pouvant sortir de la machine | OL-203 | Utilisateur |
| Expériences déjà réalisées | Le coffre les déclare, sans en donner le contenu | Utilisateur |
| Autodesk Assistant : fonctions, disponibilité, prix, données | Concurrent possible, à confronter avant de construire | Source B |
| Outils des serveurs Write et Experimental d'Autodesk | Page non capturée | Source B |
| Panneau de chat dans Revit : technique, threads, conflits de dépendances | Besoin 6, absent du coffre | Sources B et C |
| Fiabilité des LLM sur des données BIM | Aucune mesure dans le coffre | Source B |
| Conditions d'Autodesk et des fournisseurs d'IA | Non documentées | Source B |

## 8. Traçabilité de la lecture

Le coffre compte 46 fichiers `.md` contenant « revit » (926 occurrences). Tous n'ont pas été lus en entier.

**Lus en entier :**

- `wiki/projects/bim-ia-revit.md`
- `wiki/moc/index-revit-workflow.md`
- `wiki/moc/moc-bim-automation.md`
- `wiki/comparisons/serveurs-mcp-revit.md`
- `wiki/workflows/connexion-claude-revit-mcp-pyrevit.md`
- `wiki/decisions.md`
- `wiki/sources/2026-10-25-github-mcp-servers-for-revit.md`
- `raw/articles/Revit Workflow/autodesk-help-revit-public-mcp-server.md`
- `raw/articles/Revit Workflow/autodesk-blog-introducing-revit-public-mcp-server.md`
- `raw/articles/Revit Workflow/github-mcp-server-for-revit-python-SECURITY.md`
- `raw/articles/Revit Workflow/github-mcp-server-for-revit-python-PRIVACY.md`

**Lus en partie :**

- `wiki/concepts/contrat-storyboard-json.md` (à partir de la ligne 30)
- `wiki/workflows/amenagement-interieur-revit-higgsfield.md` (lignes 30 à 74)
- `raw/articles/Revit Workflow/github-mcp-server-for-revit-python-README.md` (lignes 15 à 104, plus une recherche)
- `wiki/open-loops.md`, `SETUP_LLM_WIKI.md`, `wiki/queries/2026-09-06-elements-directement-utiles-par-projet.md`, `wiki/overview.md`, `wiki/log.md` et `wiki/concepts/paliers-economiques-vs-jalons-techniques.md` (extraits trouvés par recherche)

**Non lus, jugés secondaires pour ce besoin :**

- `wiki/workflows/walkthrough-video-revit-fbx-colormap.md`
- les quatre fiches `wiki/sources/2026-10-25-archaiflow-*` et leurs articles bruts
- le README brut de `mcp-servers-for-revit` et la documentation pyRevit
- les pages `wiki/sources/` de `mcp-server-for-revit-python` et du serveur Autodesk (extraits seulement)

**Limite :** le coffre n'est pas un dépôt git. L'absence de modification repose sur le fait qu'aucune opération d'écriture n'y a été lancée.

## 9. Suite

Ces constats ont été confrontés aux sources B et C dans `docs/research/2026-11-01-synthese-phase3.md`, qui fait foi en cas d'écart. Aucune hypothèse n'est retenue avant votre validation en phase 4.
