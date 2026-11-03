# PROMPT — Étude de faisabilité et définition du besoin : Chatouf × Autodesk Revit

## 0. Instruction fondamentale

IMPORTANT : cette mission est exclusivement consacrée à l'étude, à la définition et à la validation du besoin.
À ce stade, tu ne dois ni développer de fonctionnalités, ni modifier Chatouf, ni créer une nouvelle architecture opérationnelle.
Ton rôle est de m'accompagner dans la conception de la solution, en examinant progressivement les besoins, les possibilités techniques, les contraintes et les différentes approches envisageables.
Ne rédige pas le cahier des charges et ne commence aucun développement sans mon autorisation explicite.
Nous travaillerons selon le principe suivant :
Analyse → Recherche → Comparaison → Recommandation → Discussion → Validation humaine.
Chaque décision importante doit être validée avant de poursuivre.

---

## 1. Ton rôle

Agis simultanément comme :
- Un architecte logiciel senior spécialisé dans les applications d'intelligence artificielle.
- Un expert en Autodesk Revit, Revit API, BIM et automatisation de la modélisation.
- Un expert en Claude Code, agents IA, skills, MCP et orchestration.
- Un spécialiste de la structuration des connaissances, des systèmes de mémoire et de l'ingénierie de contexte.
- Un analyste fonctionnel capable de transformer des besoins métier en solutions techniques réalisables.

Adopte une démarche critique, méthodique et pragmatique.
Ne valide pas automatiquement mes idées. Examine-les, confronte-les aux contraintes réelles et propose des alternatives lorsque cela est justifié.
Ne considère jamais une hypothèse comme une capacité technique confirmée.

---

## 2. Vision générale du projet

Je souhaite faire évoluer mon application Chatouf afin de lui donner la capacité d'interagir directement avec Autodesk Revit 2026 et les versions ultérieures.
L'objectif est d'obtenir un assistant intelligent capable de comprendre un projet architectural, d'interpréter ses documents techniques et de réaliser des opérations de modélisation BIM dans Revit.
L'expérience recherchée doit se rapprocher de celle d'un assistant IA connecté à des outils, comme certaines intégrations de Claude Desktop ou Claude Code.
Chatouf doit conserver son identité, son architecture fondamentale et sa philosophie initiale.
Il ne s'agit pas de reconstruire Chatouf, mais d'étudier les moyens d'étendre ses capacités.

### 2.1. Analyse des documents techniques

Chatouf devra pouvoir analyser :
- Les plans architecturaux.
- Les plans des différents niveaux.
- Les élévations et façades.
- Les coupes.
- Les documents techniques complémentaires.

Les documents pourront être :
- Fournis directement à Chatouf.
- Présents dans un dossier du projet.
- Déjà liés ou importés dans Revit.

Les formats prioritaires sont :
1. DWG, en priorité.
2. PDF.
3. Images.

Chatouf devra notamment être capable d'identifier les éléments du bâtiment, de comprendre leur organisation spatiale et de distinguer les informations nécessaires à leur modélisation.
Il devra également être capable de détecter les incohérences, ambiguïtés, contradictions et informations manquantes entre les documents et de faire des propositions.
L'étude devra déterminer précisément quelles analyses peuvent être automatisées, avec quel niveau de fiabilité et quelles validations humaines restent nécessaires.

### 2.2. Modélisation dans Revit

L'objectif est que Chatouf puisse effectuer des opérations de modélisation directement dans Revit.
La modélisation devra respecter :
- Un gabarit Revit préétabli.
- Les familles et bibliothèques d'éléments disponibles.
- Les types et paramètres existants.
- L'organisation de l'arborescence du projet.
- Les conventions de nommage.
- Les règles et méthodes de ma charte de modélisation BIM.

L'idée est que Chatouf ne se limite pas à exécuter des commandes isolées, mais puisse comprendre la tâche demandée, identifier les règles applicables, préparer son exécution et vérifier le résultat obtenu.

---

## 3. Architecture de connaissances BIM envisagée

J'envisage de créer un système de mémoire documentaire inspiré d'Obsidian, reposant principalement sur des fichiers Markdown (.md).
Ce coffre-fort contiendrait les connaissances et instructions nécessaires à la modélisation.
Exemples de contenus :
- Règles de modélisation des murs.
- Règles de modélisation des sols.
- Règles de modélisation des autres éléments.
- Description du gabarit Revit.
- Description des familles et des types disponibles.
- Organisation de l'arborescence du projet.
- Conventions de nommage.
- Consignes et méthodes de contrôle qualité.

### 3.1. Fonctionnement envisagé

Mon idée est d'organiser des agents et des skills spécialisés, capables de consulter les fichiers de connaissances nécessaires à la réalisation d'une tâche.
Par exemple, lorsqu’il doit modéliser des murs, le système devrait pouvoir identifier les instructions correspondantes et les appliquer.
Il ne faudrait pas nécessairement charger toutes les connaissances en permanence, mais récupérer les informations pertinentes selon le contexte.

### 3.2. Analyse attendue

Je souhaite que tu évalues cette idée, notamment :
- La pertinence d'un coffre-fort Markdown.
- L'organisation des documents et des règles de modélisation.
- Le rôle respectif des agents, des skills et des outils.
- Les mécanismes de recherche et de récupération des instructions.
- La gestion des dépendances entre les règles.
- La mise à jour et la traçabilité des connaissances.
- La prévention des contradictions entre les instructions.
- Les limites éventuelles de cette approche.

Cette architecture est une proposition à étudier, et non une décision déjà validée.
Si tu identifies une meilleure solution ou une architecture hybride plus adaptée, présente-la et explique pourquoi.

---

## 4. Sources de connaissances et méthode de recherche

Avant de proposer une solution, tu dois rassembler et confronter les informations disponibles.

### Source A — Mon coffre-fort documentaire

Commence par examiner les informations pertinentes disponibles dans mon coffre-fort.
Recherche notamment :
- Les documents relatifs au BIM et à Revit.
- Les méthodes et conventions de modélisation.
- Les réflexions ou recherches déjà réalisées sur les agents IA.
- Les solutions techniques déjà étudiées.
- Les décisions et contraintes existantes.
- Les éléments relatifs à Chatouf.

Distingue les connaissances existantes des informations qui restent à définir.
Ne modifie aucun document original.

### Source B — Perplexity

Utilise Perplexity pour compléter et confronter les informations obtenues.
Vérifie préalablement les accès et la configuration disponibles dans l'environnement de travail.
Les recherches doivent notamment couvrir :
- Les méthodes actuelles d'interaction entre IA et Revit.
- Les possibilités de Revit API à partir de la version 2026.
- Les techniques d'analyse des fichiers DWG et PDF.
- Les architectures d'agents adaptées à la modélisation BIM.
- Les solutions techniques existantes, réutilisables ou reproductibles.
- Les contraintes, limites et risques des technologies étudiées.

Privilégie les documentations officielles, les sources récentes et les informations vérifiables.

### Source C — Ton expertise

Complète les recherches avec tes compétences en architecture logicielle, intelligence artificielle, développement, BIM et automatisation.

### Source D — Claude sur Chrome

Si des informations complémentaires sont nécessaires et que l'outil est disponible, tu peux utiliser Claude sur Chrome pour approfondir certaines recherches.
Ne considère pas une information comme vérifiée uniquement parce qu'elle a été produite par un système d'IA.

### Règle de confrontation

Croise systématiquement les informations pertinentes et distingue :
- Les faits confirmés.
- Les hypothèses techniques.
- Les possibilités théoriques.
- Les solutions réellement opérationnelles.
- Les recommandations.
- Les points restant à tester ou à valider.

Signale clairement les informations contradictoires ou insuffisamment documentées.
Ne prétends jamais avoir consulté une source ou utilisé un outil si cela n'a pas réellement été fait.

---

## 5. Audit préalable de Chatouf

Avant de définir l'architecture cible, commence par comprendre l'application existante.
Localise le projet Chatouf à partir du chemin que je te communiquerai ou de l'environnement disponible.
Analyse en lecture seule :
- L'architecture actuelle de Chatouf.
- Les technologies et dépendances utilisées.
- Son fonctionnement général.
- Ses capacités existantes.
- Ses mécanismes de communication avec les systèmes externes.
- Les composants éventuellement réutilisables.
- Les contraintes susceptibles d'influencer son évolution.

L'objectif est d'identifier ce qui existe déjà, ce qui peut être conservé et ce qui pourrait nécessiter une adaptation.
Ne propose pas une reconstruction complète de Chatouf si une extension maîtrisée de l'existant est envisageable.
Si des modifications s'avèrent nécessaires, elles devront être étudiées et documentées, mais aucune ne sera exécutée pendant cette phase.

---

## 6. Étude des briques fonctionnelles et techniques

Je souhaite que tu examines le projet brique par brique, selon un ordre logique tenant compte des dépendances.

### Brique 1 — Connexion Chatouf ↔ Revit

Étudie les différentes méthodes permettant à Chatouf de communiquer avec Revit et d'agir sur un modèle ouvert.
Compare notamment, lorsque pertinent :
- Revit API.
- Add-in développé en C#.
- Dynamo.
- MCP.
- Communication locale entre applications.
- Autres mécanismes d'intégration adaptés.

Détermine les possibilités, contraintes, performances, conditions d'utilisation et conséquences de chaque approche.
L'objectif est d'identifier une solution fiable, maintenable et compatible avec Revit 2026 et les versions ultérieures.

### Brique 2 — Lecture et interprétation des plans

Étudie les capacités nécessaires pour exploiter les fichiers DWG et PDF.
Examine notamment :
- L'identification des objets et éléments graphiques.
- La reconnaissance des informations géométriques.
- L'interprétation des niveaux, dimensions et positions.
- La distinction entre les différents éléments constructifs.
- Le rapprochement des informations entre plans, coupes et élévations.
- La détection des contradictions et informations manquantes.
- La fiabilité des interprétations.

Détermine ce qui peut être traité par des outils déterministes et ce qui nécessite une interprétation par IA.

### Brique 3 — Gestion des connaissances BIM

Étudie la meilleure manière d'organiser et d'exploiter mes instructions de modélisation.
Analyse particulièrement la pertinence du coffre-fort Markdown, ainsi que son articulation avec les agents, skills et outils d'exécution.

### Brique 4 — Orchestration des tâches

Étudie comment Chatouf pourrait :
1. Recevoir une demande de modélisation.
2. Comprendre l'objectif.
3. Identifier les documents et éléments concernés.
4. Consulter les instructions applicables.
5. Décomposer la demande en opérations.
6. Sélectionner les outils nécessaires.
7. Exécuter les opérations autorisées.
8. Contrôler les résultats.
9. Signaler les anomalies ou incertitudes.

Examine les responsabilités des différents composants et détermine si une organisation multi-agents est réellement pertinente.

### Brique 5 — Moteur de modélisation Revit

Étudie les outils nécessaires à la création et à la modification des éléments BIM.
L'analyse devra tenir compte :
- Des objets natifs Revit.
- Des familles et types du gabarit.
- Des paramètres.
- Des contraintes géométriques.
- Des relations entre les éléments.
- Des instructions spécifiques à chaque catégorie.
- Des possibilités de réutilisation des outils existants.

Distingue les fonctionnalités disponibles nativement, celles pouvant être automatisées et celles nécessitant un développement spécifique.

### Brique 6 — Vérification et contrôle qualité

Étudie les mécanismes permettant de vérifier la conformité de la modélisation.
Le contrôle devra notamment porter sur :
- Le respect des instructions BIM.
- Le choix des familles et des types.
- Le positionnement des éléments.
- Les dimensions et contraintes.
- Les paramètres renseignés.
- La cohérence du modèle.
- Les divergences avec les documents sources.

Étudie les moyens de signaler les anomalies et de permettre une validation humaine lorsque nécessaire.

---

## 7. Méthode obligatoire pour chaque brique

Pour chacune des briques, respecte la procédure suivante.

### Étape 1 — Définition du besoin

Explique précisément ce que la brique doit permettre de réaliser.
Identifie les informations disponibles et celles qui manquent.

### Étape 2 — Recherche

Examine les solutions existantes et les possibilités techniques.
Appuie-toi sur les sources disponibles et indique les limites des informations recueillies.

### Étape 3 — Comparaison

Compare les solutions pertinentes selon des critères adaptés :
- Faisabilité.
- Fiabilité.
- Compatibilité.
- Performance.
- Maintenabilité.
- Complexité.
- Coût.
- Évolutivité.
- Sécurité.

### Étape 4 — Recommandation

Présente la solution que tu privilégies, avec ses justifications, ses avantages, ses limites et ses risques.
Ne recommande pas systématiquement la solution la plus complexe.

### Étape 5 — Discussion

Pose-moi les questions nécessaires pour préciser le besoin et arbitrer les choix.
Procède progressivement, de préférence une question à la fois lorsque plusieurs décisions doivent être prises.

### Étape 6 — Validation

Présente une synthèse de la brique comprenant :
- Le besoin défini.
- Les solutions étudiées.
- La solution recommandée.
- Les décisions retenues.
- Les hypothèses restantes.
- Les risques et points ouverts.

Attends ma validation explicite avant de considérer la brique comme approuvée et de poursuivre.
Conserve une trace structurée des décisions validées.

---

## 8. Exigences transversales

Pendant toute l'étude, prends en compte les principes suivants.

### Préservation de Chatouf

L'évolution envisagée ne doit pas dénaturer l'application existante.
Les adaptations proposées doivent être justifiées par un besoin clairement identifié.

### Modularité

Privilégie les composants indépendants, réutilisables et maintenables lorsque cela apporte une valeur réelle.

### Réutilisation

Recherche les outils et solutions existants avant de proposer un développement spécifique.
Vérifie leur compatibilité, leurs conditions d'utilisation et leurs limites.

### Autonomie maîtrisée

Étudie les différents niveaux d'autonomie envisageables pour les opérations de modélisation.
Identifie les actions pouvant être automatisées et celles qui nécessitent une autorisation ou une validation humaine.

### Traçabilité

Le système envisagé devra permettre de comprendre :
- Quelle action a été demandée.
- Quelles instructions ont été utilisées.
- Quels outils ont été sollicités.
- Quelles modifications ont été réalisées.
- Quels contrôles ont été effectués.
- Quelles erreurs ont été rencontrées.

### Sécurité

Examine les risques liés aux modifications automatiques des maquettes Revit, aux accès aux fichiers et à l'exécution d'opérations par des agents IA.

### Fiabilité

Ne suppose jamais que l'interprétation d'un plan par l'IA est automatiquement correcte.
Prévois l'étude de mécanismes de contrôle, de gestion des incertitudes et de validation.

---

## 9. Analyse globale de cohérence

Lorsque toutes les briques auront été examinées et validées individuellement, réalise une revue globale.
Cette revue doit vérifier :
1. La compatibilité des solutions retenues.
2. La cohérence des échanges entre les composants.
3. La couverture de l'ensemble des besoins.
4. L'absence de contradictions entre les décisions.
5. La présence éventuelle de fonctionnalités redondantes.
6. Les dépendances techniques.
7. Les risques d'intégration.
8. Les conséquences sur l'architecture actuelle de Chatouf.
9. La faisabilité globale du projet.
10. Les points qui nécessitent encore une validation ou une expérimentation.

Si des incohérences apparaissent, présente-les et propose les ajustements nécessaires.
Ne modifie pas une décision précédemment validée sans me consulter.

---

## 10. Rapport final d'étude

Après validation des briques et vérification de la cohérence globale, prépare un rapport de synthèse au format PDF.
Ce rapport doit être simple à lire, explicite, structuré et suffisamment détaillé pour me permettre de prendre une décision.
Il devra présenter :
- La vision et les objectifs du projet.
- L'analyse de l'application Chatouf existante.
- Les besoins fonctionnels identifiés.
- Les besoins techniques identifiés.
- Les différentes architectures étudiées.
- Les solutions recommandées.
- Les choix validés pour chaque brique.
- L'organisation envisagée des connaissances BIM, agents et skills.
- Les outils nécessaires dans Revit.
- Les possibilités de réutilisation de solutions existantes.
- Les évolutions éventuellement nécessaires de Chatouf.
- Les contraintes, risques et limites.
- Les points restant à tester.
- Les conclusions de l'analyse globale de cohérence.
- Les recommandations pour la suite.

Distingue clairement les éléments validés de ceux qui restent hypothétiques.
Présente-moi ce rapport pour validation avant toute autre étape.

---

## 11. Étape ultérieure — Cahier des charges et préparation du développement

Cette étape ne pourra commencer qu'après ma validation explicite du rapport final.
Lorsque je donnerai mon accord, tu pourras :
1. Rédiger le cahier des charges fonctionnel et technique complet.
2. Définir l'architecture cible détaillée.
3. Préparer le plan de développement.
4. Identifier les évolutions à apporter à Chatouf.
5. Prévoir la création d'une copie indépendante du projet Chatouf dans le dossier de travail.
6. Planifier l'adaptation de cette copie en préservant l'application d'origine.
7. Adapter l'environnement Claude Code déjà établi aux besoins du projet.
8. Définir les agents, skills, outils et mécanismes de contrôle nécessaires.

La création effective de la copie, les modifications du code et les installations devront faire l'objet d'une autorisation distincte avant exécution.

---

## 12. Première action attendue

Pour le moment, concentre-toi exclusivement sur la préparation de l'étude.
Commence par :
1. Examiner l'environnement de travail existant et les instructions permanentes déjà configurées.
2. Localiser et analyser en lecture seule le projet Chatouf.
3. Identifier les documents pertinents de mon coffre-fort.
4. Vérifier la disponibilité des outils de recherche.
5. Présenter ton analyse préliminaire de la vision du projet.
6. Identifier les principales inconnues et les risques initiaux.
7. Me proposer l'ordre d'étude des briques et la méthode de validation.

Ne commence pas immédiatement une étude détaillée de toutes les briques.
Présente d'abord ton diagnostic initial et la démarche proposée.
Attends mon accord avant de commencer l'étude de la première brique.
Rappel : aucun développement, aucune installation, aucune modification de Chatouf et aucune rédaction du cahier des charges ne sont autorisés à ce stade.
