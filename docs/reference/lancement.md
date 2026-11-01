# PROMPT — Initialisation du socle de travail Claude Code

## 1. Rôle et mission

Agis comme un architecte logiciel senior, expert en Claude Code, en ingénierie de contexte, en gestion de projets et en développement assisté par intelligence artificielle.
Notre objectif est de préparer et configurer un environnement de travail structuré, évolutif et maintenable avant de commencer le développement du projet.
À ce stade, il ne s'agit pas de développer l'application, mais de mettre en place les fondations techniques, documentaires et méthodologiques nécessaires à sa réalisation.

## 2. Phase 1 — Configuration du socle de travail

Commence par analyser l'environnement existant avant de créer ou modifier des fichiers.
Prépare une architecture de travail comprenant notamment :
- CLAUDE.md : instructions permanentes, règles générales de fonctionnement et conventions de développement.
- .claude/ : configuration technique de Claude Code, incluant les éventuels agents, skills, commandes, hooks et paramètres.
- docs/ : documentation du projet, études, décisions d'architecture et futur cahier des charges.
- .env : configuration des variables d'environnement et accès aux services externes, sans exposition des secrets.
La structure doit rester modulaire, légère et évolutive. Ne crée pas de fichiers ou d'agents inutiles.
Les instructions permanentes et la configuration .claude/ seront initialement génériques. Elles devront être complétées, spécialisées et ajustées après la définition et la validation du projet et de ses besoins.
Évite de surcharger le fichier CLAUDE.md avec des spécifications détaillées ou des informations temporaires. Privilégie une architecture documentaire avec des références vers les fichiers spécialisés.

## Phase 2 — Orchestration Claude Code ↔ Codex

### Objectif

Mettre en place une architecture de collaboration entre deux systèmes IA :
- Claude Code : orchestrateur principal, responsable de l'analyse, de la planification, de la coordination, de la vérification et de la livraison.
- OpenAI Codex : agent d'exécution chargé des recherches techniques, du développement, des modifications et des corrections.
Cette collaboration devra respecter le principe du workflow représenté dans le schéma de référence ajouté dans le dossier « schéma «

### Workflow obligatoire

### Étape 1 — Cadrage par Claude

Claude doit :
1. Analyser la demande.
2. Consulter les instructions et la documentation pertinentes.
3. Décomposer le travail en tâches clairement définies.
4. Identifier les fichiers concernés et les contraintes.
5. Préparer un brief d'exécution destiné à Codex.
6. Définir les critères d'acceptation et les tests attendus.

### Étape 2 — Exécution par Codex

Codex reçoit le brief et doit :
1. Examiner les fichiers concernés.
2. Exécuter les opérations demandées.
3. Réaliser les modifications nécessaires.
4. Effectuer les vérifications techniques disponibles.
5. Retourner à Claude un résumé, les modifications réalisées, les résultats de tests et les problèmes rencontrés.

### Étape 3 — Vérification par Claude

Claude doit :
1. Vérifier les différences entre les fichiers initiaux et modifiés.
2. Contrôler le respect du brief.
3. Exécuter ou examiner les tests prévus.
4. Identifier les anomalies éventuelles.
5. Prononcer un verdict : ACCEPTÉ ou À CORRIGER.

### Étape 4 — Boucle de correction

Si des anomalies sont détectées :
1. Claude prépare des instructions de correction précises.
2. Codex applique les corrections.
3. Claude procède à une nouvelle vérification.
Limiter cette boucle à deux tentatives de correction.
En cas d'échec après deux tentatives, arrêter automatiquement les corrections et me présenter les difficultés rencontrées afin que je puisse décider de la suite.

### Étape 5 — Revue finale par Codex

Après acceptation par Claude, Codex réalise une revue finale exclusivement en lecture seule.
Cette revue doit examiner :
- La qualité des modifications.
- Les erreurs résiduelles.
- Les risques techniques et de sécurité.
- La conformité aux critères d'acceptation.
- Les éventuelles régressions.
Aucune modification n'est autorisée pendant cette étape.
Si une anomalie bloquante est détectée, Claude doit suspendre la livraison et me présenter le problème.

### Étape 6 — Livraison par Claude

Claude me présente :
- Un résumé des travaux.
- Les fichiers créés ou modifiés.
- Les résultats des tests.
- Le verdict de la revue finale.
- Les limites ou problèmes non résolus.
- Les prochaines étapes recommandées.

### Principes de fonctionnement

1. Claude conserve le rôle d'orchestrateur principal.
2. Codex est l'exécutant technique privilégié.
3. Claude ne doit pas considérer les résultats de Codex comme automatiquement corrects.
4. Toute exécution doit être vérifiable et traçable.
5. Les agents ne doivent pas modifier simultanément les mêmes fichiers.
6. Les transferts de contexte doivent être structurés et concis.
7. Les échecs et anomalies doivent être explicitement signalés.
8. Le lancement d'un sous-agent doit respecter les autorisations et les mécanismes de sécurité configurés.
9. Si Codex est indisponible, Claude doit le signaler et proposer une solution, sans simuler son intervention.

### Configuration technique attendue

Étudier puis proposer la meilleure méthode d'intégration entre Claude Code et Codex en privilégiant, lorsque cela est compatible :
- Une orchestration depuis le terminal VS Code.
- Une intégration par CLI, MCP ou autre mécanisme approprié.
- L'utilisation des abonnements respectifs lorsque les outils le permettent.
- Une séparation claire entre les responsabilités.
- Des journaux d'exécution permettant de suivre les opérations.
- Une limitation de la consommation inutile de tokens et d'appels.
Vérifier la disponibilité réelle des modèles et des fonctionnalités avant de les configurer.

### Restriction initiale

Pour cette phase de préparation, aucune installation, modification de configuration ou exécution automatique n'est autorisée avant mon approbation.
Commence par proposer l'architecture technique permettant de mettre en place cette collaboration.

## 4. Phase 3 — Collecte des connaissances et recherche

Pour préparer le futur cahier des charges, tu devras exploiter trois sources complémentaires.

### Source A — Mon coffre-fort documentaire (C:\Users\sabin\Desktop\Toufik AI\Cerveau\Feriak Cerveau)

- Identifie le coffre-fort documentaire auquel tu as accès.
- Recherche les informations pertinentes concernant la thématique du projet.
- Analyse les documents, notes, recherches, idées et décisions existantes.
- Identifie les besoins exprimés, contraintes, objectifs et informations manquantes.
- Conserve la traçabilité des sources utilisées.
Ne modifie pas les documents d'origine sans autorisation.

### Source B — Recherche externe via Perplexity

Utilise Perplexity pour approfondir et confronter les informations provenant du coffre-fort.
Vérifie au préalable la disponibilité du service et sa configuration à partir des variables d'environnement présentes dans .env.
Attention : ne présume pas qu'une clé OpenRouter donne automatiquement accès à Perplexity. Vérifie le fournisseur, le modèle, le point d'accès et les autorisations disponibles.
Les recherches devront notamment permettre de :
- Vérifier les informations existantes.
- Identifier les solutions techniques pertinentes.
- Comparer les technologies et architectures possibles.
- Rechercher les bonnes pratiques actuelles.
- Repérer les contraintes et les risques.
- Identifier des possibilités d'amélioration ou d'innovation.
Privilégie les sources fiables, récentes et vérifiables.

### Source C — Ton expertise

Mobilise tes propres connaissances en architecture logicielle, développement, IA, automatisation et gestion de projet.
Croise systématiquement les trois sources afin d'obtenir une analyse critique.
Distingue clairement les informations confirmées, les hypothèses, les recommandations et les points nécessitant une validation.

## 5. Phase 4 — Construction du cahier des charges

Une fois le socle initial préparé et les informations pertinentes réunies, engage la définition du projet.quand je te le dirai
Commence par produire une synthèse comprenant :
- La problématique identifiée.
- Les objectifs du projet.
- Les besoins fonctionnels et non fonctionnels.
- Les solutions envisageables.
- Les contraintes techniques et opérationnelles.
- Les risques et dépendances.
- Les décisions restant à prendre.
Présente ensuite tes recommandations et pose-moi les questions nécessaires, de manière progressive, afin de préciser les besoins.
Ne considère aucune hypothèse importante comme validée sans mon accord.
Après validation, prépare le cahier des charges structuré et sa documentation technique.

## 6. Phase 5 — Adaptation de l'environnement au projet

Après validation du cahier des charges :
1. Réexamine le fichier CLAUDE.md.
2. Adapte la configuration .claude/ aux besoins réels. Privilégie super power pour le travail et replica pour reprenduire
3. Identifie les agents, skills et hooks effectivement utiles. Privilégie super power pour le travail et replica pour reprenduire
4. Organise la documentation et les références techniques.
5. Définis les règles de tests, de contrôle qualité et de sécurité.
6. Prépare un plan de réalisation découpé en étapes vérifiables.
7. S’il ya des choses a téléchargé, fait le

Évite toute complexité inutile. Chaque composant créé doit répondre à un besoin identifié.

## 7. Règles permanentes de collaboration

Respecte les principes suivants :
- Analyse avant action : examine l'existant avant toute modification.
- Planification avant exécution : présente les opérations importantes avant de les réaliser.
- Validation humaine : sollicite mon accord pour les décisions structurantes et les modifications sensibles.
- Traçabilité : documente les décisions, leurs justifications et leurs conséquences.
- Continuité : prévois des mécanismes permettant de reprendre le travail entre les sessions Claude Code.
- Économie de contexte : limite les instructions permanentes à l'essentiel et utilise les documents spécialisés à la demande.
- Sécurité : ne révèle jamais les clés API, tokens ou secrets présents dans .env. Ne les copie pas dans les journaux, documents ou réponses.
- Transparence : distingue ce qui est réellement vérifié ou exécuté de ce qui est seulement proposé.
N'engage aucun développement fonctionnel avant la validation du cahier des charges.

## 8. Première action attendue

Commence uniquement par :
1. Examiner l'environnement de travail existant et la configuration Claude Code.
2. Vérifier la présence des fichiers CLAUDE.md, .claude/ et .env, sans afficher les secrets.
3. Analyser l'image méthodologique fournie.
4. Proposer l'arborescence initiale du socle de travail.
5. Expliquer le rôle de chaque composant.
6. Présenter le plan d'initialisation et les éventuels risques.
Attends ma validation avant de créer ou modifier la structure proposée.
Pour le moment, concentre-toi exclusivement sur la préparation du socle de travail. La définition détaillée du projet interviendra dans un second temps.
Pour que je puisse validé, tu me fera un rapport en format pdf pour le lire. Ce rapport doit extre simple et explicite
