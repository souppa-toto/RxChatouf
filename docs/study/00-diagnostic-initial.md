# Chatouf × Revit : diagnostic initial

**Validé par l'utilisateur le 2026-11-01.** Version texte de `00-diagnostic-initial.pdf`. Réponse à la section 12 de `Revit_Etude_Besoin.md`.

La validation porte sur ce constat, cette analyse et cette démarche. Les avis et hypothèses de ce document restent à vérifier brique par brique.

**Rectification :** une première recherche a été lancée sans connaître le besoin, en supposant que le projet était celui du coffre (un panneau de chat dans Revit). Le besoin réel est de **faire évoluer l'application Chatouf pour qu'elle lise des plans et modélise dans Revit selon la charte BIM de l'utilisateur.**

## 1. Constat

### Environnement

| Élément | Constat |
|---|---|
| Règles actuelles | `CLAUDE.md` interdit tout développement avant validation, ce qui va dans le sens du document de besoin |
| Revit sur ce PC | Aucune trace dans `C:\Program Files\Autodesk` ni dans les dossiers d'add-ins et de pyRevit. Pas de recherche ailleurs |
| Fichiers métier | Aucun `.rte`, `.rvt`, `.rfa` ou `.dwg` sur le Bureau (7 niveaux de dossiers explorés) |

### Chatouf

**Emplacement confirmé par l'utilisateur :** `00 - WIP\clone\forge`. `Desktop\AI\chatouf` est vide et `Desktop\AI\teste chatouf` ne contient que trois fichiers de test.

C'est une application de bureau Windows pour agents de **code** (Electron, TypeScript, environ 21 000 lignes hors tests). Audit partiel à ce stade : `STATUS.md`, l'architecture et des extraits de code.

| Besoin | Dans Chatouf | Conséquence |
|---|---|---|
| Se connecter à des outils | Client MCP intégré, local et distant ; délai d'un outil réglable jusqu'à 1 h | **Point fort :** Revit pourrait s'y brancher sans reconstruire l'application (à tester) |
| Charger des règles selon la tâche | Skills chargés à la demande | **Point fort :** proche de l'idée de l'utilisateur |
| Validation et budget | Approbations par serveur MCP, plafonds de dépense | Réutilisable, mais les outils d'un serveur stdio tournent hors du bac à sable |
| Plusieurs agents | Sous-agents limités aux fichiers, sans commande ni Internet | Accès à MCP à vérifier |
| **Voir un plan** | Une image renvoyée par MCP n'est **pas transmise au modèle** (`hub.ts:155-157`) ; `read_file` ne lit que du texte ; aucune trace de PDF, DWG ou image envoyés au modèle | **Principal manque** |
| Revoir le travail | Revue basée sur Git et les diffs de fichiers | Inadaptée à une maquette Revit : une autre revue sera nécessaire |

**Autre point :** `STATUS.md` de Chatouf indique qu'il devient d'abord une version interne Eiffage. Cela joue sur la confidentialité et les conditions d'Autodesk.

### Coffre-fort

- **Utile :** comparatif des serveurs MCP, risques de sécurité, idée d'un « plan d'action » entre l'IA et l'exécution, critère de réussite basé sur le temps gagné.
- **Absent :** Chatouf (aucune mention), charte BIM, gabarit, familles, règles de modélisation, analyse de DWG. Les occurrences de « gabarit » et « convention de nommage » relues n'ont rien à voir avec le BIM.
- **Écart à arbitrer :** la décision D7 du coffre vise Revit 2024 et plus, le document de besoin vise 2026 et plus.

### Outils de recherche

| Source | État |
|---|---|
| A, coffre | Accessible en lecture |
| B, Perplexity | Fonctionne, mais **l'utilisateur doit lancer le script lui-même** (refus du contrôle de permissions). Environ 4,86 $ de crédits selon un calcul de Claude, sans plafond sur la clé. Coût annoncé avant chaque lot |
| C, expertise de Claude | Disponible, toujours signalée comme telle |
| D, Claude sur Chrome | L'extension répond ; navigation non essayée |
| Recherche web de Claude Code | Disponible |

### Que garder de la recherche déjà faite

| Contenu | Sort |
|---|---|
| Serveurs MCP, outils Autodesk, corrections de Perplexity | **Gardé**, pour la brique 1 (à actualiser) |
| Sécurité des écritures, chiffres de fiabilité | **Gardé**, pour les briques 4 à 6. Ces chiffres portent surtout sur IFC, pas sur Revit |
| Confidentialité, conditions d'Autodesk | **Gardé**, à refaire pour Eiffage |
| « Un chat se distingue peu », options A à D, panneau dans Revit | **Écarté :** cela répondait à une autre question |
| DWG et PDF, modélisation, base de connaissances, orchestration | **Jamais étudié :** tout reste à faire |

## 2. Analyse préliminaire

**La vision semble atteignable si elle est découpée, mais pas d'un seul bloc.** Avis de Claude, encore à vérifier :

1. **« Modéliser dans Revit à partir de données structurées »** est le plus sûr : des outils déterministes peuvent créer des murs, des sols et des niveaux.
2. **« Comprendre un plan »** est le plus incertain. Un DWG bien organisé par calques donne une géométrie exploitable sans IA. Un PDF vectoriel en donne moins, un scan ou une image encore moins.
3. **Le lien entre les deux** devrait être une étape relue par un humain : plan → **relevé structuré avec niveaux de confiance** → validation → modélisation → contrôle. Une erreur de lecture peut ainsi être corrigée avant d'entrer dans la maquette.

**Point à discuter :** une organisation multi-agents n'est pas forcément utile. Un seul agent avec de bons outils et des règles chargées à la demande pourrait suffire. À tester à la brique 4.

## 3. Principales inconnues et risques

| N° | Inconnue ou risque | Pourquoi c'est important |
|---|---|---|
| 1 | Qualité réelle des DWG (calques, blocs, échelle) | Décide de ce qui peut être automatisé |
| 2 | Charte, gabarit et familles : existent-ils, et sous quelle forme ? | Sans eux, la brique des connaissances reste théorique |
| 3 | Sur quel PC et quelle version tester Revit ? | Rien ne semble installé ici : aucun essai réel possible pour l'instant |
| 4 | Plans et maquettes envoyés à un fournisseur d'IA | Confidentialité client et règles Eiffage |
| 5 | Installer un add-in sur un poste d'entreprise | Droits et accord de la DSI |
| 6 | Conditions d'Autodesk pour un outil interne ou vendu | Lues seulement par extraits, avis juridique à prévoir en cas de vente |
| 7 | Erreurs de modélisation discrètes | Une maquette peut sembler juste et être fausse : le contrôle doit comparer aux plans |
| 8 | Consignes cachées dans un plan ou une famille reçus | Une IA pourrait les suivre : à traiter comme de simples données |
| 9 | Maintenance d'une version de Revit à l'autre | Revit 2026 et 2027 n'utilisent pas le même .NET (.NET 8 et .NET 10, selon les recherches) |

## 4. Démarche validée

**Étape préalable, cadrage (courte) :** choisir **un cas de référence réel** (un petit projet, ses DWG, le gabarit, un extrait de charte) et une mesure de réussite. Toutes les briques seront jugées sur ce cas.

**Ordre d'étude :**

| Ordre | Brique | Raison |
|---|---|---|
| 1 | **1. Connexion** Chatouf ↔ Revit | Tout en dépend, et le MCP déjà présent permet d'avancer vite |
| 2 | **2. Lecture des plans** | Le plus gros risque : le résultat fixe ce que la suite recevra |
| 3 | **5. Moteur de modélisation** | Dépend de la connexion et du format issu de la lecture |
| 4 | **3. Connaissances BIM** | Se conçoit mieux en sachant quels outils appliqueront les règles |
| 5 | **6. Contrôle qualité** | Vérifie les règles et les plans, donc vient après eux |
| 6 | **4. Orchestration** | Assemble le tout, donc se décide en dernier |

Viennent ensuite la revue globale de cohérence (section 9 du document de besoin), puis le rapport PDF (section 10).

**Pour chaque brique :** les 6 étapes de la section 7 du document de besoin, une question à la fois, et aucune suite sans validation explicite. Chaque constat indique s'il est confirmé, supposé, théorique, opérationnel, recommandé ou à tester.

**Suivi :** une note par brique dans `docs/study/`, les décisions validées dans `docs/decisions.md`.

**Toujours exclus à ce stade :** développement, installation, modification de Chatouf ou du coffre, cahier des charges, appel payant sans annonce du coût, commit sans accord de l'utilisateur.
