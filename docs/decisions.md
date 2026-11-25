# Décisions

## D-001 — Arborescence du socle (2026-11-01)

- **Décision :** adopter l'arborescence du rapport d'initialisation.
- **Raison :** validée par l'utilisateur, **à titre temporaire**.
- **Conséquence :** à compléter ou corriger après le lancement du projet.

## D-002 — Exclusion du `CLAUDE.md` parent (2026-11-01)

- **Décision :** exclure `00 - WIP/CLAUDE.md` via `claudeMdExcludes` dans `.claude/settings.local.json`.
- **Raison :** ce fichier décrit un autre projet (AI Content Factory). Validé par l'utilisateur.
- **Conséquence :** réglage local à cette machine, à recréer sur un autre poste.

## D-003 — Intégration Claude ↔ Codex (2026-11-01)

- **Décision :** appeler directement `codex-companion.mjs`, le script du plugin Codex. Passer les briefs par `--prompt-file`, avec `--effort medium` par défaut. Faire la revue finale avec `adversarial-review`. Laisser le « review gate » désactivé.
- **Raison :** choix délégué à Claude par l'utilisateur, avec priorité à l'économie et à la performance.
  - L'appel direct évite le relais Sonnet du sous-agent `codex-rescue`.
  - `/codex:review` n'accepte aucune consigne, alors que `adversarial-review` prend en compte les critères d'acceptation et force la lecture seule.
  - Le « review gate » consommerait du quota à chaque arrêt de Claude.
- **Alternatives écartées :** serveur MCP ou script maison (complexité inutile), `/codex:review` (critères non contrôlables).
- **Conséquence :** écart assumé avec le schéma, qui indique `/codex:review`. La commande `review` du plugin n'a pas d'option `--effort` : l'effort de la revue reste celui de `~/.codex/config.toml` (`high`).

## D-004 — Modèle Codex (2026-11-01)

- **Décision :** utiliser `gpt-6-astra` pour toutes les interventions de Codex, à la place du défaut `gpt-6.1-sol`.
- **Raison :** conforme au schéma. Validé par l'utilisateur.
- **Conséquence :** le modèle est passé par `--model` dans `/codex-workflow` ; `~/.codex/config.toml` reste inchangé. Exécution **NON TESTÉE** à ce jour.

## D-005 — Protection de `.env` et du coffre-fort (2026-11-01)

- **Décision :** règles de refus dans `.claude/settings.json`, consigne de sécurité dans `CLAUDE.md` et dans chaque brief Codex.
- **Raison :** `lancement.md` interdit d'exposer les secrets et de modifier le coffre-fort.
- **Limite :** selon la documentation de Claude Code, ces règles ne bloquent pas un script qui ouvre lui-même un fichier. Elles ne s'appliquent pas non plus à Codex, qui peut techniquement lire `.env` dans le projet : seule la consigne du brief l'en dissuade. Seul un sandbox au niveau du système apporterait un blocage complet.

## D-006 — Méthode de recherche de la phase 3 (2026-11-01)

- **Décision :** l'utilisateur lance lui-même le script qui lit `.env` (`docs/research/perplexity/run_queries.py`). Les réponses de Perplexity ne valent pas preuve : les points importants sont contrôlés sur les sources primaires avec les outils web de Claude Code, et chaque constat porte son niveau de preuve.
- **Raison :** le contrôle de permissions de Claude Code a refusé à Claude l'exécution de ce script et la modification de ses propres permissions. La vérification a ensuite révélé des erreurs de `perplexity/sonar`, notamment sur l'activité des dépôts GitHub et un score d'étude.
- **Alternatives écartées :** contourner le refus par un autre shell (non conforme) ; remplacer Perplexity par la recherche web de Claude Code (écart avec `lancement.md`). Codex n'a pas été utilisé : `lancement.md` lui confie les recherches techniques, mais demande Perplexity pour cette phase, et l'utilisateur n'a pas répondu à la proposition de lui faire reprendre le script.
- **Conséquence :** le script n'a eu ni revue Codex, ni autre test que ses contrôles hors ligne et son exécution réelle. Toute nouvelle requête payante devra être lancée par l'utilisateur.

## D-007 — Cadre de l'étude Chatouf × Revit (2026-11-01)

- **Décision :** `Revit_Etude_Besoin.md` encadre désormais le travail, à la place de la phase 4 de `lancement.md`. Le Chatouf de référence est `00 - WIP\clone\forge`. Après un cadrage sur un cas réel, les briques sont étudiées dans l'ordre 1, 2, 5, 3, 6, 4.
- **Raison :** validé par l'utilisateur avec le diagnostic `docs/study/00-diagnostic-initial.pdf`. La recherche de la phase 3 était partie d'une hypothèse erronée (un panneau de chat dans Revit). Cet ordre traite tôt la lecture des plans, le risque qui peut remettre le reste en cause.
- **Conséquence :** la conclusion et les options de la synthèse de phase 3 sont écartées, le reste est réutilisé selon le diagnostic. Le cahier des charges n'est rédigé qu'après validation du rapport final de l'étude. Chaque brique attend une validation explicite. Chatouf et le coffre restent en lecture seule.

## D-008 — Cadrage de l'étude (2026-11-01)

- **Décision :** adopter le cadrage de `docs/study/01-cadrage.pdf`, dont les quatre propositions de sa section 5. Premier essai : bâtiment A, RDC, gros œuvre, sur Revit 2026. Référence : le même RDC modélisé à la main et chronométré. Quatre critères de réussite : exactitude, respect des règles, honnêteté, temps gagné.
- **Raison :** validé par l'utilisateur. Le cas réel rend les critères mesurables et les règles métier précises.
- **Conséquence :** les seuils restent des propositions sans mesure à l'appui. Le contenu des DWG et du gabarit reste à vérifier. L'étude de la brique 1 est autorisée. Aucun développement ni installation n'est autorisé par cette décision.

## D-009 — Brique 1, connexion Chatouf ↔ Revit (2026-11-01)

- **Décision :** Chatouf passe par son client MCP (stdio) vers un petit serveur local, puis un add-in C# dans Revit, via `ExternalEvent`. Base : `mcp-servers-for-revit`, code relu avant toute installation, exécution de code libre retirée, copie figée, compilation par nos soins. Repli : add-in maison, même architecture. Chatouf et l'add-in sur le poste Eiffage, avec Revit 2026 ; en secours, version d'essai sur le PC actuel, installée par l'utilisateur.
- **Raison :** validé par l'utilisateur (`docs/study/02-brique-1-synthese.pdf`). Le client MCP existe déjà dans Chatouf, et le dépôt couvre la chaîne complète. Écartés : serveur Autodesk (Revit 2027.2 uniquement), Design Automation (pas de modèle ouvert). Non retenus : serveur pyRevit, Dynamo.
- **Conséquence :** direction d'étude, sans preuve technique : rien n'a été testé dans Revit, le code du dépôt n'a pas été relu. Aucune installation ni développement n'en découle. L'autorisation d'Eiffage repose sur la déclaration de l'utilisateur. Modèle et voie d'accès exacts à préciser avec la DSI. L'étude de la brique 2 est autorisée.

## D-010 — Brique 2, lecture des plans (2026-11-02)

- **Décision :** lire le DXF par calcul, reconnaître les motifs par calcul, réserver l'IA aux cas ambigus sans qu'elle modifie de coordonnée, et faire valider une fiche avant Revit. Pour l'essai, export DXF manuel par l'utilisateur. Essais limités aux voiles et aux sols. Sur le mur extérieur 20 + 3 + 11 cm, le voile est la couche de 20 cm. Les cotes de niveau désignent le dessus de la dalle brute.
- **Raison :** validé par l'utilisateur (`docs/study/03-brique-2-synthese-v2.pdf`). Les 11 DXF du bâtiment A donnent des coordonnées exactes, mais ni poteau, ni poutre, ni matériau, et l'utilisateur n'a pas de plan de structure. Écartés : lecture d'une image par l'IA (perte de précision), DXF brut donné à l'IA (coût, erreurs difficiles à repérer). Non retenus pour l'essai : conversion automatique (non testée), DWG importé dans Revit (accès aux textes incertain).
- **Conséquence :** direction d'étude : aucun voile reconstruit, aucun test dans Revit, aucune IA essayée sur ces fichiers. Deux points restent à vérifier auprès de l'architecte avant de modéliser le RDC : l'écart de 60 cm de `EST-PIGNION` et l'emplacement de la partie à −0,65. Aucune dalle à −0,65 et aucune altitude pour la partie concernée par `EST-PIGNION` sans confirmation. Les épaisseurs de dalle (20 et 23 cm) viennent d'une seule coupe. Aucun développement ni installation n'en découle. L'étude de la brique 5 est autorisée.

## D-011 — Brique 5, moteur de modélisation Revit (2026-11-02)

- **Décision :** option B de `docs/study/04-brique-5-synthese.pdf` : garder le serveur, l'add-in et le passage par `ExternalEvent` de `mcp-servers-for-revit`, et remplacer les outils de création par 8 outils métier stricts (`lire_contexte`, `ajuster_niveaux`, `preparer_types_ai`, `creer_voiles`, `creer_sols`, `annuler_lot`, `rapport_lot`, `promouvoir_types`). Arbitrages de l'utilisateur :
  - `Gabarit.rte` est le gabarit de référence, et ses noms de types font foi (`EC_VOILE_BA_20`, doublon `AI_EC_VOILE_BA_20`).
  - Essai limité au sol du RDC (−0,95), sans la dalle à +1,75.
  - Altitudes saisies en NGF : RDC 48,80, R+1 51,50, R+2 54,20.
  - Voiles et dalles marqués structurels.
  - Chatouf laisse Revit joindre les murs ; l'utilisateur reprend les jonctions à la main en renseignant le mode constructif, et le rapport de lot le rappelle.
  - Chatouf propose le tracé des joints de dilatation, l'utilisateur le confirme sur la fiche avant création.
  - Pli de dalle hors essai : deux sols arrêtés à leur limite, pli posé à la main, largeur demandée sur la fiche.
- **Raison :** validé par l'utilisateur. Les outils du dépôt peuvent poser le premier type venu ou un niveau voisin, et n'offrent ni contrainte supérieure, ni trémie, ni annulation par lot. Écartés : outils du dépôt tels quels (règles non respectées), code C# généré par l'IA (non reproductible, écarté par D-009).
- **Conséquence :** direction d'étude : rien n'a été testé dans Revit, le gabarit n'y a pas été ouvert et son extraction par script peut être incomplète. La relecture complète du dépôt exigée par D-009 reste à faire, et le développement C# n'est pas chiffré. Aucun sol du RDC sans épaisseur confirmée par l'architecte ; les points ouverts de D-010 restent ouverts. La jonction entre modes constructifs différents, interdite par la charte, n'est pas traitée par Chatouf : elle dépend de la reprise manuelle. Aucun développement ni installation n'en découle. L'étude de la brique 3 est autorisée.

## D-012 — Brique 3, connaissances BIM (2026-11-02)

- **Décision :** option B de `docs/study/05-brique-3-synthese.pdf` : un coffre BIM dédié en Markdown et Git, hors de `Feriak Cerveau`, ouvrable dans Obsidian et lu par les skills de Chatouf, avec les règles vérifiables dans les outils (D-011). Arbitrages de l'utilisateur et propositions validées :
  - L'utilisateur est seul à modifier les règles et à utiliser Chatouf, pour l'instant.
  - Une nouvelle version d'un document qui contredit une décision de l'utilisateur laisse cette décision appliquée, signalée et à reconfirmer.
  - La boucle d'auto-amélioration part d'abord de ses corrections explicites. La comparaison de la maquette avant et après ses reprises ne s'ajoutera que si la brique 6 et les essais la montrent fiable.
  - `Feriak Cerveau` n'est pas connecté à Chatouf : ce qui y est utile est recopié avec sa source.
  - Répartition sur papier de 15 règles : 8 dans les outils, 5 dans les fichiers, 2 chez l'humain.
  - Priorités en cas de conflit : décision de l'utilisateur, gabarit pour les noms, documents d'Eiffage, expertise. Le texte en rouge n'entre que confirmé.
  - Ajout à D-011 : chaque lot note, dans `rapport_lot`, la version Git du coffre et les identifiants des règles appliquées.
- **Raison :** validé par l'utilisateur. Chatouf charge déjà les skills à la demande, et une petite base relue par une seule personne ne justifie pas un moteur de recherche. Écartés : `AGENTS.md` unique (tout est chargé à chaque tour), recherche vectorielle (jugement de proportion, aucune étude directe trouvée sur ce cas), graphe de connaissances (complexité élevée), serveur MCP de règles (serveur à construire sans besoin établi). `Feriak Cerveau` : pas de règles BIM, sujets personnels sur un poste Eiffage, contenus web pouvant cacher des consignes.
- **Conséquence :** direction d'étude : aucun coffre ni skill créé, aucun essai dans Chatouf. La répartition des règles reste un jugement de Claude, et la plupart des règles d'outil dépendent d'un classement fait avant, sur la fiche. L'accès par dossier de skills supplémentaire est déduit du code, non testé ; l'effet des commandes shell de la session de modélisation sur le coffre reste à vérifier. Les tests de skills n'atteignent pas Revit. Les figures devront être décrites en texte et relues. L'envoi des règles d'Eiffage au fournisseur d'IA est à couvrir avec la DSI, et aucun dépôt distant n'est prévu sans accord. Git sur le poste Eiffage et l'emplacement du coffre restent à vérifier ou à fixer. Aucun développement ni installation n'en découle. L'étude de la brique 6 est autorisée.

## D-013 — Brique 6, vérification et contrôle qualité (2026-11-02)

- **Décision :** option A de `docs/study/06-brique-6-synthese.pdf` : des contrôles écrits dans l'add-in relisent Revit par calcul et comparent la maquette à la fiche, aux règles et au plan. L'IA explique les résultats, mais ne décide pas de la conformité. Solibri garde ses règles standard, en étape manuelle facultative sur un autre poste, à partir d'un export IFC. Arbitrages de l'utilisateur et propositions validées :
  - Relecture : une liste dans Chatouf (élément, règle, écart) et une vue dédiée dans Revit, avec les éléments en couleur.
  - Anomalie : Chatouf propose une correction précise et ne l'applique qu'après accord.
  - Tolérance de position par rapport au plan : ± 1 cm pour commencer.
  - Classement : `erreur`, `à vérifier`, `à reprendre` (écarts voulus : jonctions, pli de dalle, mode constructif), `conforme`.
  - Complément à D-011, soit 11 outils : `controler_lot` (lecture libre), `creer_vue_controle` et `appliquer_correction` (validation).
  - `promouvoir_types` refuse si une `erreur` reste ouverte ou si le contrôle est antérieur à la dernière modification du lot ; l'utilisateur peut accepter un écart, avec un motif noté. Le contrôle est relancé après chaque correction.
  - Sur une copie, des erreurs introduites volontairement mesurent les erreurs manquées, et le RDC fait à la main mesure les fausses alarmes.
  - Boucle d'auto-amélioration, phase B : au premier essai, seuls les relevés avant et après reprises sont conservés. Aucune règle n'en découle tant que les essais n'ont pas montré que l'on sépare les corrections de l'utilisateur des effets automatiques de Revit.
- **Raison :** validé par l'utilisateur. Aucun contrôle formel ne couvre aujourd'hui la charte, Solibri n'est pas sur le poste d'essai, et seul un contrôle dans l'add-in accède directement aux contraintes Revit tout en comparant à la fiche et au plan. Écartés pour le premier essai : Model Checker (API plus prise en charge avec Revit 2026 d'après des sources recoupées, page officielle inaccessible), règles propres dans Solibri (autre poste, règles à écrire), IFC + IDS (pas de comparaison géométrique, chaîne d'export en plus), scripts générés par l'IA (non reproductibles, écartés par D-009).
- **Conséquence :** direction d'étude : aucun contrôle, aucune vue en couleur, aucun export IFC et aucun Solibri testés. Le développement C# n'est pas chiffré, et la tolérance n'a aucune mesure à l'appui. La comparaison au DXF n'attrape pas une erreur du plan, et une erreur commune à la lecture et au contrôle reste invisible. Les contrôles prévus ne montrent pas l'effet des jonctions sur la géométrie. Le retrait de la vue de contrôle avant livraison reste à prévoir. *Contenu de la maquette numérique* et *Nomenclature* restent hors contrôle au premier essai. Aucun développement ni installation n'en découle. L'étude de la brique 4 est autorisée.

## D-014 — Brique 4, orchestration des tâches (2026-11-02)

- **Décision :** option B de `docs/study/07-brique-4-synthese.pdf` : un seul agent, celui du fil de Chatouf, guidé par un skill de procédure, avec l'ordre et les refus gardés par les outils. Arbitrages de l'utilisateur et propositions validées :
  - Création : d'abord un petit essai de quelques voiles, puis le reste par catégorie si le résultat est bon.
  - Doutes : arrêt immédiat si le doute bloque la suite, les autres regroupés sur la fiche.
  - Déroulé en 10 étapes de la section 2 du rapport.
  - Complément à D-010, D-011 et D-013, soit 13 outils : `analyser_plan` (lecture libre), `valider_fiche` (validation).
  - `creer_voiles` et `creer_sols` refusent une fiche non validée ou modifiée depuis, ou un doute bloquant encore ouvert. Le reste des voiles et le sol sont refusés tant que le lot d'essai n'a pas été contrôlé et accepté. `appliquer_correction` refuse une correction absente du dernier contrôle.
  - Outils de lecture sans demande, outils d'écriture en mode `prompt`.
  - Petite adaptation de Chatouf, sur une copie : ne pas proposer « Toujours autoriser » sur un outil en `prompt`.
  - Après une interruption, Chatouf commence par `rapport_lot`, et l'utilisateur choisit de poursuivre ou d'annuler le lot.
- **Raison :** validé par l'utilisateur. Les sous-agents actuels de Chatouf n'ont ni MCP ni échange avec l'utilisateur, et un ordre écrit seulement dans un prompt dépend du modèle. Écartés : ordre dans un skill seul, plusieurs agents, parcours figé dans le moteur de Chatouf (modification plus lourde). Aucune comparaison entre agent unique et plusieurs agents n'a été trouvée sur Revit : ce choix est un jugement de proportion.
- **Conséquence :** direction d'étude : ni déroulé, ni gardes, ni réglages d'approbation testés, et l'interface de Chatouf reste à lire pour l'adaptation. Le coût de développement n'est pas chiffré. Une dizaine d'arrêts au moins peut pousser à valider sans lire et réduire le gain de temps. L'empreinte prouve que la fiche n'a pas changé, pas qu'elle a été bien relue. Le comportement de l'add-in en cas de coupure et les plafonds de budget restent à traiter. Aucun développement, aucune installation et aucune modification de Chatouf n'en découlent. La revue globale de cohérence est autorisée.

## D-015 — Second candidat pour la base de connexion (2026-11-02)

- **Décision :** ajouter `KenLP/RevitMCPServer` comme second candidat à côté de `mcp-servers-for-revit`. Le code des deux dépôts est relu avant tout choix, et le résultat figure au rapport final. D-009 reste en vigueur d'ici là.
- **Raison :** validé par l'utilisateur après la vérification du 2026-11-02 (`docs/research/2026-11-02-verification-briques.md`). Le dépôt retenu ne couvre pas Revit 2027 dans son README et n'a reçu aucun envoi depuis le 2026-04-05. Le second annonce Revit 2025 à 2027, sans exécution de code libre, mais il est récent et peu utilisé, et ses atouts viennent de son README.
- **Conséquence :** aucune installation. Aucun changement de base sans nouvelle validation de l'utilisateur.

## D-016 — Connexion écrite par nos soins, en reprenant le meilleur des deux dépôts (2026-11-02)

- **Décision :** l'utilisateur demande de « reproduire le meilleur des deux ». Aucun des deux dépôts n'est installé : la connexion est écrite par nos soins, avec la même architecture que D-009 (client MCP de Chatouf en stdio, petit serveur local, add-in C#, `ExternalEvent`). **À reprendre, après lecture :** de `KenLP/RevitMCPServer`, écoute locale, jeton, simulation, journal, relecture après écriture, lots atomiques ; de `mcp-servers-for-revit`, coloration des éléments et tests dans Revit, non lus à ce jour. **Exclus :** exécution de code libre, chargement d'extensions, écoute sur toutes les interfaces, outils de création génériques.
- **Raison :** `mcp-servers-for-revit` écoute sur toutes les interfaces, sans authentification trouvée, et `KenLP/RevitMCPServer` est récent et peu utilisé. Cette voie correspond au repli prévu par D-009. Elle remplace la base retenue par D-009 et, dans D-011, la reprise du serveur, de l'add-in et du passage par `ExternalEvent` du dépôt. Les 13 outils métier restent inchangés.
- **Conséquence :** plus de développement que prévu, non chiffré. La relecture complète des dépôts n'est plus une condition d'installation : les passages repris sont relus, et notre code passe par `/codex-workflow` le moment venu. Toute reprise conserve les mentions de la licence MIT. Rien n'est testé, et Revit 2027 reste à essayer. Aucun développement ni installation n'en découle.

## D-017 — Revue globale de cohérence (2026-11-02)

- **Décision :** adopter `docs/study/08-revue-globale-synthese.pdf` : les 5 ajustements, la couverture du besoin et l'ordre des essais.
  - A1 : fiche validée, empreinte et journal hors du dossier de travail de l'agent ; gardes dans l'add-in ; refus de toute commande qui toucherait à ces fichiers.
  - A2 : `promouvoir_types` relance lui-même le contrôle et se fonde sur ce résultat. Remplace, dans D-013, la condition sur la date du contrôle.
  - A3 : `annuler_lot` supprime les éléments notés au lot, après comparaison au relevé de création, et refuse puis demande si des éléments ont changé. Niveaux et types traités à part.
  - A4 : relevé des deux maquettes dans un fichier et comparaison hors Revit, à ± 1 cm, avec un outil de mesure de l'essai, hors des 13 outils.
  - A5 : pas de voile intérieur sans épaisseur confirmée de la dalle à +1,75.
  - Essais, dans l'ordre : lecture seule du DXF ; gabarit dans Revit 2026 sur une copie ; connexion minimale ; un voile et un sol avec trémie ; RDC à la main ; petit essai, puis RDC complet.
- **Raison :** validé par l'utilisateur. Revue sur papier, sans contradiction restante une fois D-009 et D-011 corrigées par D-016.
- **Conséquence :** le projet reste plausible pour les voiles et les sols, sans être démontré. PDF, images, éléments liés dans Revit, poteaux, poutres et autres lots restent à étudier. A2 repose sur une connaissance non vérifiée de Revit, et A3 sur une information non confirmée à la source. Aucun développement, aucune installation et aucune modification de Chatouf n'en découlent. Le rapport final peut être rédigé.

## D-018 — Rapport final de l'étude (2026-11-02)

- **Décision :** valider `docs/study/09-rapport-final.pdf` et sa recommandation de continuer par étapes, en commençant par la lecture seule du DXF du RDC.
- **Raison :** validé par l'utilisateur. Le projet est plausible pour les voiles et les sols, mais il n'est pas démontré, et l'essai de lecture peut l'arrêter avant la grosse dépense.
- **Conséquence :** la rédaction du cahier des charges est autorisée (`docs/spec/`). La copie de Chatouf, le code et les installations demandent chacun une autorisation distincte.

## D-019 — Cahier des charges, version 1 (2026-11-03)

- **Décision :** adopter `docs/spec/cahier-des-charges.pdf` : périmètre, exigences, formats d'échange proposés, plan en 7 lots et seuils d'arrêt proposés.
- **Raison :** validé par l'utilisateur.
- **Conséquence :** les seuils et les formats restent sans mesure à l'appui, et peuvent être revus après le lot concerné. Rien n'est lancé : chaque lot, la copie de Chatouf et toute installation demandent une autorisation distincte. Seul le lot 1 a une estimation ; les autres seront chiffrés une fois son résultat connu.

## D-020 — Dépôt distant GitHub (2026-11-03)

- **Décision :** envoyer le dépôt du projet sur `https://github.com/souppa-toto/RxChatouf.git`.
- **Raison :** demandé par l'utilisateur, qui déclare avoir tous les accords et que le dépôt est privé. Cela répond à la condition de D-012 et de l'exigence ES-4.
- **Conséquence :** l'accord et le caractère privé reposent sur la déclaration de l'utilisateur : Claude n'a pu vérifier ni l'un ni l'autre. Le dépôt contient des extraits des règles d'Eiffage et des données du projet. Les DXF, les DWG et `Gabarit.rte` restent hors du dépôt. Le coffre BIM, une fois créé, reste un dépôt distinct, dont l'envoi demandera une décision à part.

## D-021 — Troisième correction du lot 1 (2026-11-04)

- **Décision :** autoriser une troisième correction, au-delà de la limite de deux du workflow. Elle traite les trois constats de la revue finale, réduit la liste de doutes et corrige les voiles manquants. Lorsque trois faces sont espacées de 20 cm, l'outil pose un doute à confirmer, sans créer de second voile.
- **Raison :** choisi par l'utilisateur, sur recommandation de Claude. Les défauts n'ont pas d'effet mesurable sur le RDC actuel, mais peuvent produire un voile en trop ou décalé sur un autre plan. Corriger avant la vérification manuelle évite de refaire ce travail si les identifiants changent.
- **Conséquence :** exception limitée au lot 1 ; la limite de deux corrections reste la règle. Trace : `docs/runs/2026-11-03-lot1-lecture-dxf/correction-3.md`.

## D-022 — Quatrième correction du lot 1 (2026-11-04)

- **Décision :** autoriser une quatrième correction, limitée au voile raccourci sans doute par une copie partielle de face. Les analyses simultanées vers un même dossier sont seulement signalées au README, sans verrou. La revue suivante porte sur ce seul changement.
- **Raison :** choisi par l'utilisateur, sur recommandation de Claude. Le défaut est confirmé et contredit la règle de préférer un doute à une perte silencieuse. Les analyses simultanées ne concernent pas l'usage actuel, avec un seul utilisateur et un lancement manuel.
- **Conséquence :** nouvelle exception limitée au lot 1 ; la limite de deux corrections reste la règle ailleurs. Le risque d'analyses simultanées reste ouvert, et il faudra le réexaminer si l'outil est automatisé ou partagé. Trace : `docs/runs/2026-11-03-lot1-lecture-dxf/correction-4.md`.

## D-023 — Livraison du lot 1 avec réserves (2026-11-04)

- **Décision :** livrer l'outil de lecture du lot 1 sans autre correction, malgré le verdict `needs-attention` de la revue limitée. L'utilisateur vérifie les 96 voiles du RDC.
- **Raison :** choisi par l'utilisateur, sur recommandation de Claude. Les deux constats restants ne changent pas la géométrie retenue sur le RDC, chaque revue trouve des défauts plus étroits, et la correction 4 a déjà créé une régression. Seule la vérification humaine peut dire si la lecture est fiable.
- **Conséquence :** deux défauts connus restent ouverts (`revue.md`). La confiance `forte` ne dispense aucun voile de vérification. Une perte de quelques centimètres répartie entre copies peut rester sans doute de reliquat. Ces défauts sont à reprendre avant tout usage de l'outil sur d'autres plans ou comme entrée de Revit. Le lot n'est ni validé ni commité tant que la vérification n'est pas faite.

## D-024 — Seuil de poursuite après le lot 1 (2026-11-04)

- **Décision :** continuer le projet exige à la fois au moins 90 % de voiles `exact`, aucun voile `invente`, et un rappel d'au moins 90 %, soit `exact / (exact + manquant)`. Cette règle complète le seuil du cahier des charges (D-019).
- **Raison :** choisi par l'utilisateur, sur recommandation de Claude, avant de connaître le résultat de la vérification. Le seuil initial ignore les voiles manquants et pourrait conclure `continuer` avec un plan très incomplet.
- **Conséquence :** aucun changement de code : la conclusion de `bilan` ne porte toujours que sur les voiles retenus, et le rappel s'affiche à part. Il faut donc lire les deux, et un `continuer` accompagné de l'avertissement de rappel ne permet pas de continuer. Le seuil de 90 % reste sans mesure à l'appui.

## D-025 — Liste de vérification du lot 1 remplie par Claude (2026-11-04)

- **Décision :** à la demande de l'utilisateur, « pour cette fois », Claude remplit une copie de la liste par contrôle géométrique, à la place de la vérification manuelle. Résultat : 96 `exact`, 5 `manquant`, `bilan` à `continuer`, rappel de 95,0 %.
- **Raison :** choix de l'utilisateur.
- **Conséquence :** D-024 est satisfaite en chiffres, sur des verdicts de machine et non sur un contrôle humain. Le contrôle est proche de la définition de l'outil et ne juge pas le sens métier (`verdict.md`, passage 6). La référence humaine prévue par D-008 reste à faire, avec le RDC modélisé à la main. Cette décision ne valide pas le lot 1, n'autorise ni commit ni lot 2.

## D-026 — Validation provisoire du lot 1 (2026-11-04)

- **Décision :** l'utilisateur valide le lot 1 à titre provisoire et demande son commit sur `etude/chatouf-revit`.
- **Raison :** choix de l'utilisateur, sur recommandation de Claude, au vu de `verdict.md` (passage 6).
- **Conséquence :** la validation devient définitive seulement après son examen de quatre points : les 4 murs à trois faces, `M0005`, les 7 voiles à ligne traversante, les deux courts murs hors façade ouest. Les défauts ouverts par D-023 restent à reprendre avant tout usage sur d'autres plans ou comme entrée de Revit. Le lot 2 demande toujours une autorisation distincte.

## D-027 — Autorisation du lot 2 (2026-11-04)

- **Décision :** l'utilisateur autorise le lot 2, gabarit dans Revit 2026 sur une copie, et demande son plan. Plan présenté : `docs/runs/2026-11-04-lot2-gabarit/plan-et-liste.pdf`, en attente de sa validation.
- **Raison :** suit l'ordre des essais de D-017 et le plan de D-019.
- **Conséquence :** contrôles faits par l'utilisateur sur le poste d'essai. Aucun code, aucune installation, aucune copie de Chatouf ne découle de cette décision. Le lot 3 demande une autorisation distincte.

## D-028 — Clôture du lot 2 avec trois réserves (2026-11-05)

- **Décision :** l'utilisateur valide la clôture du lot 2 et le rapport `docs/runs/2026-11-04-lot2-gabarit/rapport-lot2.pdf`, dont :
  - Réserve 1 : demander à l'architecte l'épaisseur **et** la nature du sol du RDC, `EC_DALLE_BA_23` (1 couche) et `EC_DALLE_DAP_16+5+2` (3 couches, 23 cm par addition) pouvant correspondre. Aucun sol du RDC sans sa réponse.
  - Réserve 2 : Chatouf refuse `EC_DALLE_DAP_16+5+2` et le signale, sauf décision de l'utilisateur, à réexaminer si l'architecte l'indique pour le RDC.
  - Réserve 3 : famille `PLI DE DALLE` absente du gabarit, à résoudre par l'utilisateur avant de poser un pli à la main au lot 6.
  - `ajuster_niveaux` modifie l'élévation de tous les niveaux, pour conserver les écarts (complément à D-011 et EF-8).
  - Le préfixe « AI » précède uniquement ce que Chatouf modélise.
  - L'extraction par script de `Gabarit.rte` ne sert plus de preuve : `lire_contexte` lira les types et les niveaux directement dans Revit.
- **Raison :** choix de l'utilisateur, sur recommandation de Claude. Dans Revit 2026.5, les voiles, les noms et altitudes des niveaux, le paramètre et le doublon sur un mur sont confirmés. Le seuil demandait un réexamen en cas de type absent : `EC_DALLE_CSP_20` et le pli de dalle ne sont pas créés par Chatouf dans l'essai, d'après D-011.
- **Conséquence :** les notes de la brique 5 restent telles quelles, et ce rapport les corrige sur `EC_DALLE_BA_23` et `PLI DE DALLE`. Résultats fondés sur les relevés manuels de l'utilisateur. Aucune écriture par programme essayée, doublon non dessiné en sol, épaisseurs de `EC_DALLE_BA_23` et `EC_DALLE_DAP_16+5+2` non relevées, base d'élévation non relevée. Le lot 3 demande sa propre autorisation, un chiffrage et un accord pour la copie de Chatouf et les installations.

## D-029 — Autorisation du lot 3 et changement de connexion (2026-11-05)

- **Décision :** l'utilisateur valide `docs/runs/2026-11-05-lot3-connexion/plan.pdf` et autorise le lot 3, connexion en lecture seule avec le seul outil `lire_contexte`, ainsi que ses installations : SDK .NET 10 et paquet `Nice3point.Revit.Api.RevitAPI` sur ce PC, add-in et Chatouf si nécessaire sur le poste d'essai. Deux changements au cahier des charges :
  - Chatouf se connecte directement à l'add-in en HTTP sur `127.0.0.1`, avec un jeton, sans serveur séparé. Repli : petit programme C# en stdio.
  - La copie de Chatouf est reportée au lot 4 ; le lot 3 utilise l'installeur existant, sans modification.
- **Raison :** choix de l'utilisateur, sur recommandation de Claude. Le code de Chatouf accepte déjà cette connexion (`config.ts`, lu), qui n'ajoute ni Python, ni Node, ni exécutable sur le poste. La seule adaptation de Chatouf prévue concerne les outils d'écriture.
- **Conséquence :** remplace le stdio et le serveur local de ET-1, D-009 et D-016, et le point ouvert sur le langage du serveur. Le cahier des charges n'est pas réédité : cette décision prime. Le protocole MCP écrit dans l'add-in reste un risque, et rien n'a été essayé. Le paquet tiers est utilisé sur ce PC seulement, sur décision de l'utilisateur, sans réponse de la DSI consultée ; il reste hors du dépôt et ne sert qu'à compiler. Coût : 0 $ d'API de développement, quota Codex inconnu, environ 2 à 3 h pour l'utilisateur, sans mesure. Tout appel à un modèle payant reste annoncé avant. Le lot 4 demande sa propre autorisation.

## D-030 — Troisième correction du lot 3 (2026-11-05)

- **Décision :** autoriser une troisième correction du lot 3, au-delà de la limite de deux du workflow, limitée aux deux constats de la revue finale (`docs/runs/2026-11-05-lot3-connexion/revue.md`) : file traitée sans borne sur le fil de Revit, surveillance de déconnexion arrêtée après une seule lecture.
- **Raison :** choisi par l'utilisateur, sur recommandation de Claude. Les deux constats sont confirmés par lecture du code ; le premier peut figer Revit ; les deux changements sont petits et testables sans Revit.
- **Conséquence :** exception limitée au lot 3, comme D-021 au lot 1 ; la limite de deux corrections reste la règle. La revue suivante porte sur ces seuls changements. Trace : `correction-3.md`.

## D-031 — Diagnostic temporaire de la lecture des sols (2026-11-08)

- **Décision :** l'utilisateur autorise un diagnostic en lecture seule dans l'add-in, pour expliquer deux écarts relevés sur le poste : `EC_DALLE_BA_23` absent de la lecture, `EC_DALLE_DAP_16+5+2` lu à 2 couches au lieu de 3.
- **Raison :** recommandation de Claude. La connexion est démontrée, mais les lots suivants choisiront les types à partir de cette lecture. La cause n'a pas pu être établie à partir des résultats de l'essai.
- **Conséquence :** code actif seulement dans une compilation distincte (`-p:Diagnostic=true`), sans nouvel outil MCP ; la compilation normale reste sans diagnostic. Le lot 3 reste non conclu. Si un défaut est confirmé, sa correction fera l'objet d'une décision séparée. Trace : `essai-poste.md`, `brief-diagnostic.md`.

## D-032 — Clôture du lot 3 avec cinq réserves (2026-11-08)

- **Décision :** l'utilisateur valide la clôture du lot 3 et le rapport `docs/runs/2026-11-05-lot3-connexion/rapport-lot3.pdf`, avec ces réserves :
  - Réserve 1 : aucun modèle n'a encore appelé `lire_contexte` dans une vraie conversation Chatouf.
  - Réserve 2 : `EC_DALLE_DAP_16+5+2` lu à 2 couches contre 3 sur la capture, cause non établie. Refus par défaut maintenu (D-028, réserve 2).
  - Réserve 3 : `EC_DALLE_BA_23` absent du fichier d'essai et ajouté à la main par l'utilisateur ; aucune lecture après cet ajout, présence à revérifier au lot suivant. L'architecte doit toujours confirmer le sol du RDC (D-028, réserve 1).
  - Réserve 4 : sections `Occupe` et `Port` absentes de `rapport.txt` ; libération du port non prouvée directement.
  - Réserve 5 : `famille_pli` bruité, valeurs de `086EC_Clef ModeConstructif` non lues, variante .NET 10 non essayée.
- **Raison :** connexion, sécurité et lecture démontrées sur Revit 2026.5 ; le diagnostic D-031 n'a montré aucun défaut de lecture.
- **Conséquence :** D-028 est corrigée sur un point : `EC_DALLE_BA_23` n'était pas dans le gabarit, comme l'indiquaient les notes de la brique 5. Le lot 4 demande sa propre autorisation, ainsi qu'un accord pour la copie de Chatouf.

## D-033 — Autorisation du lot 4, essai par script (2026-11-08)

- **Décision :** l'utilisateur autorise le lot 4 et valide `docs/runs/2026-11-08-lot4-ecriture/plan-v2.pdf` : outils `creer_voiles`, `creer_sols`, `rapport_lot` et `annuler_lot`, dans une compilation d'essai distincte de l'add-in, limitée au fichier `ESSAI_LOT4`. Essai par script sur le poste, sans Chatouf ni modèle. Installation autorisée : cette compilation d'essai sur le poste, le temps de l'essai.
- **Raison :** recommandation de Claude. L'objet du lot est la création, la relecture et l'annulation ; le script évite tout appel payant et ne mêle pas ce risque à celui d'une modification de Chatouf.
- **Conséquence :** la copie de Chatouf, reportée au lot 4 par D-029, est de nouveau reportée au premier lot qui lui expose ces outils (lot 5 ou 7), avec sa propre autorisation. La conversation réelle avec un modèle reste ouverte (D-032, réserve 1). Coût : 0 $ d'API, quota Codex inconnu, environ 2 à 3 h pour l'utilisateur, sans mesure. La brique 5 est corrigée : `Floor.Create` a une variante avec `isStructural`.

## D-034 — Essai du lot 4 avec une réserve sur l'annulation (2026-11-09)

- **Décision :** après la correction 2, la revue finale reste `needs-attention` sur un point : `annuler_lot` ne détecte pas une face peinte à la main. La limite de deux corrections étant atteinte, l'utilisateur choisit de lancer l'essai avec cette réserve, sans troisième correction.
- **Raison :** recommandation de Claude. Essai sur une copie, avec trois éléments récents ; la peinture y est improbable et `Ctrl+Z` reste possible. L'essai dans Revit est le vrai risque du lot.
- **Conséquence :** à traiter avant que `annuler_lot` serve sur du vrai travail (lot 7). Le guide demande de ne rien peindre pendant l'essai. Trace : `revue.md`.

## D-035 — Troisième correction du lot 4 (2026-11-09)

- **Décision :** autoriser une troisième correction du lot 4, au-delà de la limite de deux du workflow, limitée à l'annulation d'un sol : `annuler_lot` admet en plus les dépendants internes observés sur le poste (classe exacte `Element`, sans catégorie, hors types), pour un sol seulement.
- **Raison :** choisi par l'utilisateur, sur recommandation de Claude. L'essai du 2026-11-09 montre que la garde refuse l'annulation du sol à cause de l'élément interne 4102168 ; le critère « annulation sans résidu » n'est donc pas atteint.
- **Conséquence :** exception limitée au lot 4, comme D-021 et D-030 ; la limite de deux corrections reste la règle. La nature exacte de cet élément reste inconnue : la réponse d'annulation la documente désormais. Nouvel essai partiel sur le poste : scénarios 1 à 4, 9 (deux modes) et 11. Le texte du scénario 9 est précisé pour éviter un Entrée trop tôt. La réserve D-034 reste ouverte. Trace : `correction-3.md`, `essai-poste.md`.

## D-036 — Essais sur ce PC avec Revit 2027 (2026-11-10)

- **Décision :** à partir du 2026-11-10, les essais dans Revit se font sur le PC de développement, où l'utilisateur a installé Revit 2027. Le projet est mis au point sur 2027, puis réadapté à Revit 2026 une fois qu'il fonctionne.
- **Raison :** choix de l'utilisateur. Les allers-retours avec le poste d'essai (paquet, guide, classeur, renvoi des résultats) ralentissent chaque passe ; ici, Claude peut lancer les scripts et lire les résultats directement.
- **Conséquence :** la cible de mise au point devient Revit 2027 (version 27.3 relevée, .NET 10) ; le poste Revit 2026.5 devient la cible de réadaptation. Les résultats obtenus sur 2027 ne valent pas pour 2026 : un essai de contrôle sur 2026 reste dû avant de clore un lot pour le poste Eiffage. À adapter, sous autorisation : références de l'API Revit (2026.4.10 aujourd'hui), dossier `Addins\2026` des scripts, fichier d'essai à recréer sur ce PC depuis `Exemple plans\Gabarit.rte`. L'installation de l'add-in sur ce PC demande son autorisation. La dernière passe du lot 4 (S2, S3, S4, S11) se fera ici.

### D-036 — Correction 4 autorisée et exécutée (2026-11-10)

Exception explicite à la limite de deux corrections : ajout de la cible de compilation Revit 2027, sans changer les sources C#, ni installer, ni lancer Revit, ni commiter. La cible 2026 reste par défaut, avec ses paquets et dossiers. Pour 2027, références locales marquées ExternallyResolved : Revit fournit ses dépendances internes ; leur exploration transitive produisait des conflits MSB3277. Aucun avertissement masqué. Restauration isolée dans obj/Revit2027 avant import SDK ; exclusion des anciens obj du glob de compilation.

## D-037 — Clôture du lot 4 avec quatre réserves (2026-11-10)

- **Décision :** l'utilisateur clôt le lot 4, après relecture des réserves :
  - Réserve 1 : l'annulation d'un sol n'a abouti que sur Revit 2027. Essai de contrôle dû sur Revit 2026 avant la mise en service sur le poste Eiffage (D-036).
  - Réserve 2 : `annuler_lot` ne détecte pas une face peinte à la main (D-034). À corriger avant le lot 7.
  - Réserve 3 : après une fermeture de Revit sans enregistrement, `creer_*` répond `cree, rejeu: true` sans vérifier que les éléments existent ; le lot reste bloqué jusqu'à une réinitialisation manuelle. À corriger avant le lot 7.
  - Réserve 4 : aucun modèle n'a piloté ces outils dans une vraie conversation Chatouf (D-032, réserve 1, toujours ouverte).
- **Raison :** création, refus, second envoi et annulation démontrés par script ; l'annulation du sol, dernier point bloquant, a réussi le 2026-11-10 sur Revit 2027.3 après la correction 3 (D-035).
- **Conséquence :** rapport `docs/runs/2026-11-08-lot4-ecriture/rapport-lot4.pdf`, validé par l'utilisateur le 2026-11-10. Les réserves 2 et 3 du lot 3 sont levées (D-032). Le lot 5 demande sa propre autorisation, ainsi qu'un accord pour la copie de Chatouf. Code du lot 4 non commité à cette date ; compilation d'essai encore installée dans `Addins\2027`.

## D-038 — Autorisation du lot 5A, contrôles par script (2026-11-10)

- **Décision :** l'utilisateur valide `docs/runs/2026-11-10-lot5-controles/plan.pdf` et autorise le lot 5A : outils `controler_lot` et `creer_vue_controle` dans la compilation d'essai, coffre BIM limité aux voiles et aux sols, essai par script sur ce PC avec Revit 2027 et `ESSAI_LOT5.rvt`. Trois choix validés : découpage du lot 5 en 5A puis 5B ; coffre dans `00 - WIP\Coffre BIM`, dépôt Git local sans dépôt distant ; demande conservée dans la trace du lot comme référence du contrôle. Autorisés aussi : la création de ce dossier et l'installation de la nouvelle compilation d'essai dans Revit 2027, le moment venu.
- **Raison :** recommandation de Claude. Même logique que D-033 : prouver le calcul sans appel payant et sans mêler ce risque à une modification de Chatouf. ES-4 interdit d'envoyer les règles d'Eiffage sur un dépôt distant sans accord.
- **Conséquence :** le critère « skill déclenché au bon moment » relève de 5B, qui demandera ses propres autorisations (copie de Chatouf, appels payants) ; le lot 5 ne sera clos qu'après 5B ou avec une réserve décidée par l'utilisateur. Trois règles (haut des voiles, dalle au nu intérieur, sols disjoints séparés) ne sont pas calculées à ce lot. Coût : 0 $ d'API, quota Codex inconnu, environ 1 h pour l'utilisateur, sans mesure. Détail : `plan-implementation.md`.

## D-039 — Réponses sur les règles du coffre BIM (2026-11-10)

- **Décision :** en réponse aux trois questions de `docs/runs/2026-11-10-lot5-controles/regles-a-relire.pdf`, l'utilisateur : (1) confirme les règles « voile structurel », « sol structurel » et « aucune attache », issues de D-011 et d'EF-9 ; (2) maintient hors du coffre les trois passages en rouge des pages 3 et 4 (murs multicouches autorisés pour la structure, attache avec les calculs du Bandeau Revit, note interne sur `086EC_Clef ModeConstructif`) ; (3) décide que **les prémurs n'échappent pas à la modélisation niveau par niveau**, contrairement à la parenthèse « hormis prémurs » du document (p. 3).
- **Raison :** choix de l'utilisateur. Sa décision passe avant le document (priorités de D-012).
- **Conséquence :** fiche `BIM-VOI-003` en version 2 ; un prémur toute hauteur est une erreur, ce que `controler_lot` calcule déjà. Coffre : `00 - WIP\Coffre BIM`, commit local `ec29ef6`. La relecture ligne à ligne des 19 fiches n'a pas été confirmée par l'utilisateur.

## D-040 — Validation du lot 5A avec cinq réserves (2026-11-11)

- **Décision :** l'utilisateur valide le rapport `docs/runs/2026-11-10-lot5-controles/rapport-lot5a.pdf` et le lot 5A, avec ces réserves :
  - Réserve 1 : la version corrigée (correction 1) n'a été essayée qu'en partie dans Revit ; les gestes E1 à E5 et les vues en couleur datent de la version précédente ; le décalage qui traverse un niveau et le contour de forme différente ne sont prouvés que par les tests sans Revit.
  - Réserve 2 : règles jamais essayées dans Revit : type à plusieurs couches, attache, trémie supprimée de l'esquisse, avertissement Revit, élément illisible, nombreux éléments hors lot.
  - Réserve 3 : trois règles non calculées (haut des voiles, dalle au nu intérieur, sols disjoints séparés), reportées au lot 7 avec la fiche.
  - Réserve 4 : les 19 fiches du coffre BIM n'ont pas été relues ligne à ligne par l'utilisateur.
  - Réserve 5 : résultat valable pour Revit 2027 seulement (D-036) ; les réserves du lot 4 restent ouvertes (D-037).
- **Raison :** cinq erreurs introduites sur cinq détectées, aucune fausse alarme, vue en couleur confirmée à l'écran par l'utilisateur ; quatre constats de la revue Codex corrigés, revue limitée `approve`.
- **Conséquence :** **le lot 5 reste ouvert** : le critère « skill déclenché au bon moment » relève de 5B, qui demande son plan et ses autorisations (copie de Chatouf, appels payants). Code du lot 5A non commité à cette date. Coffre BIM hors de GitHub.

## D-041 — Autorisation du lot 5B, par la passerelle Eiffage (2026-11-11)

- **Décision :** l'utilisateur valide `docs/runs/2026-11-11-lot5b-chatouf/plan.pdf` et autorise le lot 5B, avec une modification : **les appels payants passent par l'API d'Eiffage déjà opérationnelle dans Chatouf** (fournisseur `eiffage`, passerelle LeChat), avec Claude Haiku 5.5, ou Opus 5.5, et non par OpenRouter. Il autorise l'envoi du texte des trois skills au modèle par cette voie, et donne de la marge sur le budget si Claude le juge nécessaire.
- **Raison :** choix de l'utilisateur. Les règles d'Eiffage passent ainsi par la passerelle de l'entreprise plutôt que par un intermédiaire tiers.
- **Conséquence :** pas de copie de Chatouf : le Chatouf installé est lancé avec un dossier de données séparé ; ES-3 (« Toujours autoriser ») reporté au lot 7. Modèle retenu par Claude : Haiku 5.5 pour la mesure et la conversation ; Opus 5.5 seulement si Haiku ne suffit pas, après annonce du coût. Les tarifs réels de la passerelle sont inconnus : Chatouf compte aux tarifs publics, pris comme estimation. Cible : environ 1 $ ; au-delà de 2 $, Claude annonce le dépassement et sa raison avant de poursuivre. Écart au plan, proposé par Claude : mode d'approbation `writes` (lectures libres, écritures soumises à accord) au lieu de `prompt`, conforme à D-014. La clé `COMPANY_AI_API_KEY` reste dans le `.env` de Chatouf, jamais lu par Claude.

## D-042 — Essais du lot 5B : contrôle sans chargement des règles accepté comme réserve (2026-11-11)

- **Contexte :** essais dans le Chatouf installé, dossier de données séparé, Claude Haiku 5.5 par la passerelle Eiffage (détail dans `docs/runs/2026-11-11-lot5b-chatouf/verdict.md`). Mesure du déclenchement en deux passages : 31/38 demandes réussies, aucun déclenchement à tort sur 36 demandes « non ». Les descriptions des trois skills ont été corrigées entre les deux passages, avec l'accord de l'utilisateur (coffre, commit local `221c172`). Conversation réelle : constats fidèles (3 sur 3) ; une seule écriture, approuvée une fois ; mais aucun skill chargé. Coût total : 0,47 $.
- **Constat :** une demande qui désigne un lot (« contrôle le lot… », « montre en couleur… ») mène directement à `controler_lot`, sans `load_skill` (10 passages sur 10 à la mesure, 3 demandes sur 3 en conversation). La description des skills n'y change rien. Une demande qui évoque la charte charge les skills (6 sur 6).
- **Décision :** l'utilisateur choisit d'**accepter ce défaut comme réserve**, sans modifier la description des outils dans l'add-in.
- **Raison :** l'outil de contrôle applique lui-même les règles par calcul, et ses constats ont été rapportés sans reclassement. Le risque réel est faible tant que le modèle n'a pas à interpréter les constats au-delà de ce que dit l'outil.
- **Conséquence :** réserve à réexaminer au lot qui demandera au modèle d'interpréter ou de corriger les constats ; piste écartée pour l'instant : ajouter à la description de `controler_lot` et `creer_vue_controle` la consigne de charger `bim-commun` et le skill du type d'élément. Autres points notés : Haiku a nié deux fois disposer de `skill_trigger_eval` ; la clé Eiffage doit être saisie dans le Chatouf d'essai (magasin de clés du dossier de données) ; l'orange `a_verifier` se distingue mal du rouge `erreur` à l'écran.

## D-043 — Validation du lot 5B et clôture du lot 5, avec quatre réserves (2026-11-11)

- **Décision :** l'utilisateur valide le rapport `docs/runs/2026-11-11-lot5b-chatouf/rapport-lot5b.pdf` et le lot 5B ; **le lot 5 est clos**, avec ces réserves :
  - Réserve 1 : contrôle sans chargement des règles (D-042).
  - Réserve 2 : mesure limitée (deux passages par demande, jeux écrits par Claude, première réponse seulement, Haiku 5.5 seul ; écart NGF non expliqué).
  - Réserve 3 : le script `chatouf_essai.ps1` protège contre les erreurs de manipulation, pas contre une modification volontaire de ses dossiers ; pas de revue après la correction 3c.
  - Réserve 4 : réserves des lots 4 (D-037) et 5A (D-040) ouvertes, sauf la « conversation réelle », levée ; résultat valable pour Revit 2027 seulement (D-036).
- **Raison :** skills chargés pour créer et pour les questions de modélisation, aucun déclenchement à tort sur 36 demandes, constats rapportés sans reclassement, écriture seulement après accord ; coût de 0,47 $.
- **Conséquence :** commit et envoi sur GitHub à la demande de l'utilisateur. Le coffre (commit local `221c172`) et `sorties/` restent hors de GitHub. Suite : relecture des 19 fiches, réadaptation à Revit 2026, puis lot suivant sur autorisation.

## D-044 — Relecture des 19 fiches du coffre BIM (2026-11-11)

- **Décision :** l'utilisateur relit le document `sorties/relecture-fiches/fiches-a-relire.pdf` (19 fiches, état du coffre au commit local `221c172`, décisions D-039 intégrées) et **valide les 19 fiches sans correction**.
- **Raison :** relecture demandée par la réserve 4 du lot 5A (D-040).
- **Conséquence :** **réserve 4 du lot 5A levée.** Les fiches restent telles quelles, y compris `BIM-COM-001` au statut « à reconfirmer » (note interne en rouge, classement `a_reprendre` voulu, D-013). Le document de relecture reste hors de GitHub (`sorties/`), comme le coffre.

## D-045 — Autorisation du lot 6 (2026-11-11)

- **Décision :** l'utilisateur valide `docs/runs/2026-11-11-lot6-reference/plan.pdf` et autorise le lot 6 : RDC du bâtiment A modélisé à la main et chronométré, questions à l'architecte, fichier de départ commun avec le lot 7.
- **Raison :** référence nécessaire aux critères « temps gagné » et « exactitude » du lot 7 ; points ouverts bloquants (EF-6).
- **Conséquence :** aucun développement, aucun appel payant, aucune tâche Codex. Essai sur Revit 2027 (D-036). Fichiers de référence dans `sorties/lot6-reference`, hors Git. Prochaine étape : fiche de questions à l'architecte, par Claude.

## D-046 — Réponses aux quatre questions du RDC (2026-11-11)

- **Décision :** réponses rapportées par l'utilisateur à la fiche `docs/runs/2026-11-11-lot6-reference/questions-architecte.pdf` :
  1. Façade Est pignon, RDC coté à −0,35 : **erreur de cote**. Le RDC est à −0,95.
  2. Partie à −0,65 : **la zone entourée sur la fiche est exacte** (extrémité de l'aile, autour du logement A007).
  3. Dalle du RDC : **béton armé coulé en place, 23 cm** (type `EC_DALLE_BA_23` ; `EC_DALLE_DAP_16+5+2` écarté).
  4. Dalle à +1,75 : **20 cm confirmés**.
- **Raison :** points ouverts depuis la brique 2 (2026-11-02), bloquants pour les lots 6 et 7 (EF-6).
- **Conséquence :** le sol du RDC et les voiles intérieurs peuvent être modélisés : dessus du sol du RDC à −0,95 (48,80 NGF), 23 cm ; haut des voiles intérieurs sous la dalle à +1,75, soit 20 cm sous le niveau R+1 (51,50 NGF). La partie à −0,65 (30 cm plus haut que le RDC) forme un sol distinct, arrêté à sa limite, avec un pli de dalle posé à la main (`BIM-SOL-009`, D-011). Limite exacte de cette partie : celle de la zone entourée, à relever sur le DXF lors de la préparation ; un doute sur ce tracé reste à signaler. Le point « architecte » du cahier des charges (section 7) est levé.

## D-047 — Validation du lot 6, référence du RDC figée (2026-11-12)

- **Décision :** l'utilisateur valide `docs/runs/2026-11-11-lot6-reference/rapport-lot6.pdf` et le lot 6, avec six réserves : temps auto-déclaré (blocs de 15 min, heures d'horloge incohérentes avec les horodatages des fichiers) ; géométrie non contrôlée par Claude (fichier Revit et DXF non ouverts, relecture M4 non consignée) ; altitudes de `R+1 Archi - PH RDC` et du niveau suivant non rapportées (seul le RDC à 48,80 m est confirmé) ; portes et fenêtres présentes dans la référence, à exclure de la comparaison du lot 7 ; pli de dalle de la zone −0,65 non posé ; réserves antérieures (D-037, D-040, D-043) ouvertes, résultat valable pour Revit 2027 (D-036).
- **Raison :** la référence existe, est figée (lecture seule, SHA-256 consignés dans `sorties/lot6-reference/empreinte-reference.md`) et répond au besoin des critères « temps gagné » et « exactitude » du lot 7 ; les points ouverts auprès de l'architecte sont levés (D-046).
- **Conséquence :** **temps de référence du gros œuvre : 1 h 00** (sol du RDC, voiles intérieurs, voiles extérieurs, dalle du R+1 ; quatre séances de 15 min déclarées par l'utilisateur ; portes et fenêtres, 30 min, exclues). Référence : 95 murs (506,37 m), 4 sols `EC_DALLE_BA_23` au RDC dont 45,98 m² à +0,30, 20 sols `EC_DALLE_BA_20` au R+1 ; voiles de 18 cm = joints de dilatation. Périmètre du lot 7 : murs et sols du RDC **et dalle du R+1**, sans portes ni fenêtres ; comparaison par géométrie (type, niveaux, décalages, longueur, épaisseur, surface), pas par identifiant ; départ depuis une nouvelle copie de `DEPART_RDC.rvt` (SHA-256 `6b0117b5…126c42`), empreinte vérifiée avant l'essai. Prochaine étape : plan du lot 7, à valider avant autorisation.

## D-048 — Validation du plan du lot 7, découpé en 7A, 7B, 7C (2026-11-13)

- **Décision :** l'utilisateur valide `docs/runs/2026-11-12-lot7-essai-complet/plan.pdf` : découpage en 7A (outils restants, Codex, 0 $), 7B (fiche validée par l'utilisateur, chronométrée), 7C (essai complet avec Chatouf, appels payants) ; définition de l'exactitude (éléments de la référence retrouvés sur 119, ± 1 cm, découpage non pénalisé, `EC_` et `AI_EC_` équivalents, joints acceptés sous les deux formes) ; mesure du temps du lancement de la lecture du DXF à la maquette acceptée, 30 min au plus ; principe « la fiche validée est lue par l'add-in, jamais recopiée par le modèle » ; `ajuster_niveaux` reporté.
- **Raison :** la chaîne n'est pas prête pour un RDC complet (un élément par appel, fiche en brouillon, sols non lus, réserves dues) ; le cahier des charges laissait le calcul de l'exactitude au lot 7.
- **Conséquence :** **aucune partie n'est autorisée.** Prochaine étape : plan d'implémentation de 7A pour `/codex-workflow`, puis autorisation de 7A. 7B et 7C demanderont chacune leur autorisation, 7C avec le plafond de dépense (5 $ proposé) et l'envoi du texte de la fiche et des skills au fournisseur.

## D-049 — Trois points tranchés avant 7A (2026-11-13)

- **Décision :** réponses de l'utilisateur aux questions du plan d'implémentation de 7A :
  1. Les quinze petits sols du R+1 (environ 5,3 m², balcons probables) sont **retirés du dénominateur** de l'exactitude : 119 → **104 éléments** (95 murs, 4 sols du RDC, 5 sols du R+1). Réserve à porter au rapport du lot 7.
  2. La référence **ne contient aucune trémie** au RDC. La détection reste prévue dans la lecture du DXF, mais n'est pas un critère.
  3. Les **voiles du R+1 sont hors périmètre** : la fiche du R+1 ne sert qu'à sa dalle.
- **Raison :** la lecture du DXF ne détecte pas les balcons de façon sûre ; les laisser dans le compte plafonnerait l'exactitude à 87 %, sous le seuil.
- **Conséquence :** `comparer_reference.py` reçoit une liste d'exclusions actée (sols du R+1 de moins de 10 m²) et l'écrit dans son rapport ; les cinq grands sols du R+1 restent comptés. 7A reste à autoriser.

## D-050 — Autorisation de 7A, outils restants (2026-11-13)

- **Décision :** l'utilisateur autorise 7A selon `docs/runs/2026-11-12-lot7-essai-complet/plan-implementation-7a.md` (huit tâches), par `/codex-workflow`, une tâche à la fois.
- **Raison :** plan du lot 7 validé (D-048), trois points tranchés (D-049) ; 7A ne coûte aucun appel payant et précède toute conversation Chatouf.
- **Conséquence :** Codex écrit, Claude vérifie (tests Python, six compilations, tests console, scripts), revue Codex à la fin. Restent à autoriser séparément : l'installation de l'add-in de 7A dans Revit 2027 et l'essai par script sur la fiche réelle (tâche 8), 7B, 7C.

## D-051 — Nouvelle direction pour les sols et but générique (2026-11-13)

- **Décision :** l'utilisateur valide la direction proposée après l'échec du calcul des sols par le DXF (tâche 1 de 7A, `verdict-1.md`) : **voiles d'abord, puis sols calculés à partir des voiles posés dans Revit** (contour au nu intérieur des voiles extérieurs, trémies à partir des voiles des cages d'escalier et d'ascenseur) ; savoir métier dans les skills du coffre BIM, calcul exact dans des outils génériques ; aucune valeur propre au projet dans le code. Il rappelle le but : Chatouf doit pouvoir modéliser **n'importe quel projet**, sols compris, à l'aide des skills et des agents ; les plans du bâtiment A sont des exemples.
- **Raison :** le contour déduit du DXF dépend des traits, baies et calques d'un seul architecte, et a échoué après deux corrections ; dans Revit, les voiles sont des lignes nettes d'épaisseur connue.
- **Conséquence :** le repli « sols à la main » est abandonné. Avant de réviser le plan de 7A, l'utilisateur demande un rapport PDF sur l'objectif du projet et la façon d'y arriver, pour confirmer la direction. Rien n'est développé d'ici là.

## D-052 — Validation du point de direction (2026-11-13)

- **Décision :** l'utilisateur valide `docs/study/10-objectif-et-direction.pdf` : l'objectif (Chatouf modélise n'importe quel projet selon la charte, puis contrôle son travail), le chemin (chaîne plans → fiche → validation → création par lots → contrôle → promotion ; IA sans géométrie de sa propre initiative ; savoir réparti entre outils, skills et fiche ; agent unique, outils gardés ; tout réversible) et les quatre corrections de direction : aucune valeur propre à un projet dans le code ; lecture des plans traitée comme le verrou de la généralité, chantier après le lot 7 ; ce qui découle d'éléments posés se calcule dans Revit ; chaque nouvel élément arrive par un skill et des outils génériques.
- **Raison :** point de contrôle demandé par l'utilisateur après l'échec des sols tirés du DXF.
- **Conséquence :** révision du plan de 7A, à présenter avant tout travail de Codex. Le code de la tâche 1 sera repris selon ces règles.

## D-053 — Validation du plan révisé de 7A et trémies de cage (2026-11-13)

- **Décision :** l'utilisateur valide `docs/runs/2026-11-12-lot7-essai-complet/plan-7a-v2.pdf` et `plan-implementation-7a-v2.md` (dix tâches) et répond à la question 1 : **le trou de la dalle d'une cage d'escalier ou d'ascenseur suit le nu intérieur des voiles de la cage.**
- **Raison :** application de D-051 et D-052.
- **Conséquence :** la version 2 remplace la version 1 à partir de la tâche 1. Restent deux questions (repérage des cages, zone basse) avant de relancer Codex sur la tâche 1 reprise.

## D-054 — Repérage des cages d'escalier et d'ascenseur (2026-11-13)

- **Décision :** réponse de l'utilisateur à la question 2 du plan révisé : une cage se reconnaît par **un mélange d'indices** : anneau fermé de voiles sur le plan, représentation des escaliers, et textes.
- **Raison :** aucun indice seul n'est sûr d'un projet à l'autre.
- **Conséquence :** la tâche 1 reprise propose une cage quand un anneau fermé de voiles réunit au moins un autre indice : texte (motifs réglables par projet, par exemple « ASC », « ESC », « ESCALIER », « ASCENSEUR »), dessin d'escalier (série de traits parallèles régulièrement espacés, ou bloc dont le nom évoque un escalier ou un ascenseur, motifs réglables), ou les deux. La fiche note les indices trouvés. Un anneau sans autre indice reste proposé mais signalé « indice unique ». Toujours confirmé par l'utilisateur sur la fiche, jamais décidé seul.

## D-055 — Modélisation de la zone basse (2026-11-13)

- **Décision :** réponse de l'utilisateur à la question 3 du plan révisé : la limite de la zone à −0,65 est proposée par Chatouf près du texte de cote et confirmée sur la fiche ; le sol de la zone est un sol distinct avec un décalage de +0,30 ; les voiles situés dans la zone prennent un décalage bas de +0,30, comme dans la référence.
- **Raison :** conforme à la référence du lot 6 (un sol de 45,98 m² à +0,30, trois voiles à base +0,30).
- **Conséquence :** les trois questions du plan révisé sont tranchées. La tâche 1 reprise est lancée par `/codex-workflow`.

## D-056 — Source de la limite d'une zone décalée (2026-11-13)

- **Décision :** l'utilisateur choisit de **tracer lui-même la limite** d'une zone décalée (ici la zone à −0,65) dans le DXF de vérification sous AutoCAD, pendant la validation de la fiche, sur le calque dédié `LIMITE_NIVEAU`, avec sa cote en texte à côté. La validation de la fiche lit ce tracé.
- **Raison :** le DXF du RDC ne contient aucun texte de cote ; la zone venait des coupes et de l'architecte. Le tracé par l'utilisateur vaut pour tout projet.
- **Conséquence :** la tâche 1 garde la proposition automatique quand un texte de cote existe et crée le calque `LIMITE_NIVEAU`, vide ou avec les propositions ; la tâche 2 (`valider`) lit les polylignes de ce calque dans le DXF rendu par l'utilisateur et leur texte de cote. La lecture des coupes et façades reste le chantier d'après le lot 7.

## D-057 — Joints de dilatation sur les plans et dans la maquette (2026-11-14)

- **Décision :** réponse de l'utilisateur : **le trait du joint n'est pas dessiné** sur les plans, seul le repère `JD` l'indique. Là où il y a des murs le long du joint, l'utilisateur modélise **deux voiles, de part et d'autre du JD**. Leur hauteur est celle des voiles extérieurs (dessus de dalle à dessus de dalle).
- **Raison :** l'hypothèse de Claude du 2026-11-13 (deux voiles de 20 cm séparés de quelques centimètres) était fausse et n'avait pas été vérifiée sur le plan (`verdict-2.md`, passage 2).
- **Conséquence :** la lecture déduit le joint des voiles situés le long du repère `JD`, proposés en classe `joint`, confirmés sur la fiche ; deux repères le long des mêmes voiles forment un seul joint ; la trace locale suit l'axe de ces voiles ; les voiles qui la croisent sont coupés (EF-3). La règle de la paire séparée de 0,5 à 8 cm est retirée.

## D-058 — Voiles de joint désignés par l'utilisateur, troisième correction de la tâche 2 (2026-11-14)

- **Décision :** l'utilisateur autorise une troisième correction de la tâche 2, au-delà de la limite du workflow. Les voiles de joint sont **désignés par l'utilisateur sur la fiche** (verdict `joint` sur la ligne du voile) ; les propositions automatiques ne sont qu'une aide ; la validation calcule la trace et les coupes à partir des voiles **confirmés**.
- **Raison :** après deux corrections, la règle de proximité rattache chaque repère `JD` à une façade voisine et coupe des façades à tort (`verdict-2.md`, passage 3).
- **Conséquence :** quelques lignes de plus à remplir en 7B. Le test `test_joints_prudence` du lot 1 est adapté à la réunion des repères (D-057).

## D-059 — Quatrième correction de la tâche 2 (2026-11-14)

- **Décision :** l'utilisateur autorise une quatrième correction de la tâche 2, sur les deux constats de la revue Codex (`revue-t2.md`) : la liste de décisions est liée à l'empreinte de l'analyse dont elle vient, toute discordance est refusée ; une zone dessinée dans un bloc AutoCAD est refusée clairement.
- **Raison :** une liste remplie sur une ancienne analyse appliquerait ses verdicts à d'autres voiles sans alerte ; une zone dans un bloc serait ignorée sans refus.
- **Conséquence :** correction courte, puis revue limitée.

## D-060 — Hauteur des voiles de cage et relevé du contrôle en tâche 3 (2026-11-14)

- **Décision :** réponses de l'utilisateur avant le brief de la tâche 3 : les **voiles de cage montent jusqu'au niveau supérieur, décalage haut 0**, comme les voiles extérieurs et de joint ; le relevé `DernierControle` écrit par `controler_lot`, nécessaire à EF-11, est **avancé de la tâche 5 à la tâche 3**.
- **Raison :** choix métier de l'utilisateur pour les cages ; sans le relevé, `voiles-reste`, `joints` et `cages` resteraient refusés jusqu'à la tâche 5.
- **Conséquence :** avec la trémie au nu intérieur des voiles de cage (D-053), la dalle recouvre l'épaisseur de ces voiles : recouvrement à surveiller au calcul des sols (tâche 4) et à l'essai. La tâche 5 garde le rejeu vérifié, la face peinte et les règles BIM.

## D-061 — Contour de sol ouvert (2026-11-14)

- **Décision :** réponse de l'utilisateur avant le brief de la tâche 4 : quand le réseau des voiles extérieurs et de joint reste ouvert (extrémité libre de plus d'une épaisseur après prolongement), l'outil **crée les sols des faces fermées** et **signale la partie ouverte** (extrémités libres) dans sa réponse, dans la trace et au contrôle.
- **Raison :** choix de l'utilisateur ; aucune géométrie n'est inventée pour fermer un contour.
- **Conséquence :** la réponse et `controler_lot` portent un constat `a_verifier` par extrémité libre ; l'utilisateur corrige les voiles dans Revit puis recrée le lot de sols.

## D-062 — Sols tirés des voiles extérieurs, pas des pièces Revit (2026-11-14)

- **Décision :** l'utilisateur écarte le calcul des sols par les pièces de Revit (`NewRooms2`, contours de pièces) proposé par Claude : les sols se dessinent **à partir des voiles extérieurs** (et de joint), au nu intérieur, comme le prévoit `brief-4.md`.
- **Raison :** choix de l'utilisateur.
- **Conséquence :** `brief-4.md` reste valable sans changement ; aucune sonde sur les pièces.

## D-063 — Revue et correction de la tâche 4 par Claude, cage fermée par une façade (2026-11-14)

- **Décision :** Codex étant indisponible jusqu'à 23:53, l'utilisateur autorise **pour cette fois** Claude à faire la revue finale de la tâche 4, puis à **faire lui-même la correction** de ses constats (`revue-t4.md`). Il répond aussi que **la façade ferme une cage** : une cage de trois voiles adossée à un voile extérieur donne une trémie au nu intérieur des voiles de cage et de la façade.
- **Raison :** l'utilisateur ne veut pas attendre ; cage contre façade fréquente.
- **Conséquence :** exception à la règle « Codex exécute » (CLAUDE.md), limitée à cette correction. Pas de seconde lecture indépendante : à signaler dans le verdict. Les trémies sont repérées par le contour des cages confirmées de la fiche, dans le réseau des voiles de cage, extérieurs et de joint.

## D-064 — Tâche 5 finie et relue par Claude, revue Codex le 2026-11-18 (2026-11-15)

- **Décision :** Codex a été coupé par sa limite d'usage au milieu de la tâche 5 (disponible le 2026-11-18 à 20:15). L'utilisateur demande que « Claude finisse, relise seul et continue », avec **une revue Codex le 18**.
- **Raison :** l'utilisateur ne veut pas attendre trois jours.
- **Conséquence :** nouvelle exception à « Codex exécute », limitée à la fin de la tâche 5 (README, corrections de relecture) et à la poursuite du lot 7A. La revue indépendante de Codex sur la tâche 5 (et sur ce qui suivra d'ici là) est due le 2026-11-18 ; aucune livraison n'est déclarée sans réserve avant elle.

## D-065 — Angles ouverts refermés par prolongement mutuel (2026-11-16)

- **Décision :** sur la fiche de travail du RDC, le calcul des sols ne donnait aucun sol (47 extrémités libres). L'utilisateur choisit de **corriger les angles** : deux voiles qui s'arrêtent avant leur coin sont prolongés jusqu'au point de rencontre de leurs axes, si ce point est au-delà de chaque extrémité libre et à moins de l'épaisseur de chaque voile. Fait par Claude (D-064), revue Codex le 2026-11-18.
- **Raison :** aux coins du DXF, les deux voiles s'arrêtent souvent à 0,1-0,25 m de l'angle ; le prolongement existant n'allait que jusqu'au segment de l'autre voile.
- **Conséquence :** 47 → 25 extrémités libres sur la fiche de travail, toujours aucun sol : le reste (baies de façade, façades classées intérieures) se tranche en 7B. Au-delà de l'épaisseur, rien n'est inventé.

## D-066 — Correction des sept constats de la revue des tâches 5 à 9 (2026-11-18)

- **Décision :** la revue Codex de `b1fc6a0^..0f6a35b` est `needs-attention` (`revue-t5-9.md`, sept constats confirmés par Claude). L'utilisateur autorise leur correction par Codex en une passe (« fait la correction »), effort `high`, avec un test par contre-exemple, puis vérification par Claude et revue limitée.
- **Choix de correction retenus par Claude :** un élément retouché avant la promotion n'est pas promu mais signalé, et son relevé d'origine est conservé ; `creer_lot` est refusé si des éléments d'une trace archivée existent encore dans le document ; les types sont supprimés par identifiant, jamais par nom ; les références illisibles restent dans le dénominateur ; les copies superposées sont signalées comme doublons ; la réponse de rejeu est gérée par S3 ; les parents de la cible ne doivent être ni des liens ni des jonctions.
- **Conséquence :** les tâches 5, 6, 7 et 9 restent non livrées jusqu'à la revue limitée de la correction. La tâche 10 attend.

- **Application par Codex (2026-11-18) :** correction limitée aux sept constats, avec décisions de promotion et de recréation testables dans Core. Les identifiants de types à nettoyer sont collectés juste avant `ChangeTypeId`, uniquement sur les éléments promus, puis dédoublonnés ; aucun type n'est recherché par nom pour sa suppression. Les doublons restent inventés même si la fiche contient leur géométrie ; les références illisibles restent comptées comme non retrouvées. Tests de régression ajoutés, dont rejeu S3 et jonctions parentes vérifiés avant/après en PowerShell. Python, tests C# et compilations laissés à Claude conformément au brief ; validation et revue limitée encore attendues.

## D-067 — Correction 3 de la mesure d'exactitude : murs qui débordent (2026-11-19)

- **Décision :** après deux corrections (D-066), la revue limitée relève encore un cas : un mur posé dans le même alignement qui déborde de la référence est classé doublon à la place du mur exact, et il empêche de retrouver la référence (ce second défaut existait déjà avant les corrections). L'utilisateur autorise une correction 3 ciblée par Codex, au-delà des deux corrections du workflow, puis une revue limitée.
- **Règle retenue :** une référence se retrouve avec les murs contenus dans son étendue (à la tolérance près). Un mur qui déborde n'empêche pas la correspondance et n'est jamais un doublon de cette référence. Un mur long seul ne retrouve toujours pas deux références (comportement inchangé, hors du périmètre).
- **Conséquence :** si la revue est `approve`, livraison des tâches 5, 6, 7 et 9 sur demande de l'utilisateur.

## D-068 — Lecteur DXF : remplacement d'un voile déjà présent sur l'axe d'un retour accepté comme limite connue (2026-11-20)

- **Décision :** la revue limitée des corrections 3 et 4 du lecteur (`revue-t10.md`, journal `codex-revue-t10f.log`) relève un seul défaut, reproduit par Claude. Un voile déjà présent sur l'axe d'un retour, qui ne dépasse les façades que d'une demi-épaisseur au plus, est remplacé par le retour au lieu d'être conservé. L'utilisateur choisit de l'**accepter comme limite connue**, sans correction 5.
- **Raison :** l'écart est de 10 cm dans l'épaisseur des façades et donne un raccord d'axe à axe, la convention que Revit applique de toute façon. Le cas est absent des DXF réels. Le lecteur a déjà eu quatre corrections.
- **Conséquence :** limite notée dans `src/lecture_plan/README.md`. Corrections 3 et 4 du lecteur acceptées. Restent à traiter : le constat 2 de `revue-t10.md` (comparateur) et les 3 redents silencieux dans la fiche.

## D-069 — Sols : voiles mixtes et facteur de prolongement (2026-11-21)

- **Décision :** consigne explicite de l'utilisateur pour la tâche 10 du lot 7A : inclure les voiles `interieur` dans le réseau des sols, fusionner les faces bornées séparées exclusivement par ces voiles, puis appliquer le nu intérieur de chaque bord, les seuils, les zones et les trémies. Les voiles extérieurs et de joint conservent leur rôle de séparation ; le réseau des cages reste inchangé. Les extrémités libres sont recherchées dans le graphe complet, mais seuls les voiles extérieurs, de joint et de cage sont signalés.
- **Raison :** un même voile peut porter un retour de façade et une cloison ; exclure les intérieurs laisse l'enveloppe ouverte. Les retraits observés de 0,30 à 0,32 m dépassent aussi l'ancienne limite d'une épaisseur.
- **Conséquence :** `ReglagesContoursSols.FacteurProlongement` vaut 1,75 par défaut ; il doit être fini et au moins égal à 1. Il multiplie l'épaisseur de chaque voile prolongé, y compris pour les angles mutuels de D-065. Chaque contour de sol et de trémie est nettoyé une seule fois, avant la découpe par les zones : sommets à moins de 5 mm fusionnés, sommets alignés à moins de 1 mm retirés. Sur la fiche `RDC-travail-2`, hors Revit : 2 sols (48,08 et 1 125,67 m²), aucune extrémité libre ; les 31 sommets du grand sol coïncident avec le sol dessiné par l'utilisateur. Seule l'encoche de 18,54 m² diffère : l'utilisateur la désigne comme trémie ou cage, elle doit être déclarée dans une nouvelle fiche. Verdict : `verdict-sols-t10.md`. Revue finale Codex à faire (limite d'utilisation atteinte jusqu'au 2026-11-25). Rien d'installé ni de commité.

## D-070 — Cage déclarée à la main, voile en partie cage (2026-11-21)

- **Décision :** l'encoche du RDC est une cage fermée par la façade. Elle ne peut pas être déclarée par la fiche seule : la validation ne confirme que les cages proposées par le lecteur, qui n'en a proposé aucune, et deux de ses voiles ne sont cage que sur une partie de leur longueur. L'utilisateur choisit de **corriger le code**. Une ligne du CSV de décisions pourra déclarer une cage : un point intérieur et ses voiles de bord. Un voile listé comme bord garde sa classe et entre dans le réseau des cages. L'utilisateur **garde D-063** : la trémie est au nu intérieur des voiles de cage, et non au nu côté logements comme dans son dessin (écart de 2,78 m²).
- **Raison :** la cage contient deux petits voiles et s'appuie sur des cloisons continues : c'est un cas courant que la détection automatique peut manquer.
- **Conséquence :** brief `docs/runs/2026-11-12-lot7-essai-complet/cage-manuelle-t10.md`. Codex est bloqué par sa limite d'utilisation jusqu'au 2026-11-25 à 20:37. L'utilisateur choisit (réponse « 2 ») que **Claude fasse lui-même la correction**, par exception à « Codex exécute » comme pour D-063 et D-064. La revue indépendante de Codex est due après le 2026-11-25. Format retenu : `cage;CMnnnn;x1;y1;x2;…;oui`, avec un point dans la cage en `x1`/`y1` et les voiles de bord en `x2` ; anneau des axes prolongés jusqu'à 1,75 fois l'épaisseur. Vérifié (`verdict-cage-manuelle-t10.md`) : 199 Python, 299/299 C#. Sur un essai `RDC-travail-3`, non publié : 1 109,91 m², 0 extrémité libre. La fiche reste à publier avec l'accord de l'utilisateur.

## D-071 — Fable remplace Codex jusqu'au 2026-11-25 à 20:37 (2026-11-21)

- **Décision :** consigne de l'utilisateur : « continue sans codex jusqu'à ce qu'il soit opérationnel le 25 novembre à 20h37. Il fera la relecture de l'avancement jusque là. Pour l'instant codex pourra être remplacé par fable. » Jusqu'à cette date, l'exécution des tâches de développement est confiée à un sous-agent Claude sur le modèle Fable (rôle de Codex dans `/codex-workflow` : brief, exécution, vérification par Claude, verdict). La revue Codex en lecture seule de tout ce qui aura été fait depuis `e7dda9b` (D-069, D-070 et les travaux faits avec Fable) est due après le 2026-11-25 à 20:37.
- **Raison :** Codex est bloqué par sa limite d'utilisation ; l'utilisateur veut avancer sans attendre.
- **Conséquence :** les traces gardent le même format dans `docs/runs/` ; chaque verdict précise « exécutant : Fable ». Claude vérifie toujours lui-même (tests, scripts) et ne considère jamais un résultat comme correct sans le contrôler. Rien n'est livré comme revu tant que Codex n'a pas relu.

## D-072 — Joints de dilatation : la ligne du joint coupe le sol (2026-11-21)

- **Constat :** S5 avec `RDC-travail-3` donne 25/104 (`essai-t10.md`). La référence coupe le grand sol du RDC en trois (163,46 + 451,18 + 474,09 m²) ; l'utilisateur confirme que les coupures sont **aux joints JD**. Les repères J0001 et J0002 sont les deux bouts d'un même joint (le long de V0011), J0003 est le second (V0042 puis V0046). Les voiles proposés par le lecteur (V0009, V0030, V0041) sont des façades. Essai hors Revit : V0011 en `joint` donne un sol de 166,33 m² ; V0042 et V0046, alignés à 0,19 m près mais séparés par une ouverture d'environ 1,4 m (V0038, V0047), ne coupent rien. La validation ne les réunit pas (`voisins_joint` exige un recouvrement) et le tracé de V0042 seul n'est pas borné.
- **Décision de l'utilisateur :** « Ligne de joint » : le sol est coupé le long de la ligne du joint, d'une façade à l'autre, ouvertures comprises, sur une bande de l'épaisseur des voiles de joint. La ligne est déduite des voiles déclarés `joint` et bornée par les voiles qu'elle rencontre.
- **Conséquence :** tâche exécutée par Fable (D-071), brief `docs/runs/2026-11-12-lot7-essai-complet/joint-ligne-t10.md`. Revue Codex après le 2026-11-25 20:37 Essai dans Revit le 2026-11-22 avec `RDC-travail-4` (V0011, V0042, V0046 en `joint`) : S3 réussi, 4 sols par niveau (48,08 / 166,33 / 451,91 / 486,15 m²), 0 extrémité libre ; S5 26/104. **Maquette acceptée par l'utilisateur le 2026-11-22**, commit sur sa demande.

## D-073 — Mesure d'exactitude : un voile continu retrouve les murs découpés de la référence (2026-11-22)

- **Constat :** S5 avec `RDC-travail-4` : 26/104. Sur 69 murs manquants, 42 ont un de nos voiles sur le même axe (moins de 1 cm), de même épaisseur et mêmes niveaux, mais la référence découpe ce tracé en plusieurs murs bout à bout (par exemple 4 murs pour V0004). Le comparateur écarte un mur qui déborde de la référence (D-067) : un voile continu ne retrouve aucun des morceaux.
- **Décision de l'utilisateur :** « Voile continu accepté ». Le découpage des murs de la référence ne compte pas ; seule la géométrie compte. La maquette ne change pas, seule la mesure change.
- **Règle retenue :** un mur de la référence est retrouvé (forme `voile_continu`) quand des voiles de l'essai colinéaires, de même épaisseur et de mêmes niveaux le couvrent, même s'ils débordent de son étendue ; un même voile peut retrouver plusieurs murs. Pour ne pas masquer un voile posé à travers une baie, le rapport donne pour chaque voile ainsi utilisé la longueur qu'aucun mur de la référence ne couvre (`excedents`). Les formes `meme_forme` et `deux_murs` restent prioritaires et inchangées.
- **Conséquence :** tâche exécutée par Fable (D-071), brief `docs/runs/2026-11-12-lot7-essai-complet/voile-continu-t10.md`. Revue Codex après le 2026-11-25 20:37, avec D-069, D-070 et D-072.

## D-074 — Voiles de cage à la hauteur du niveau, coupés au bord de la cage (2026-11-22)

- **Constat :** S5 avec `RDC-travail-4` : dans la référence, les voiles de la cage montent jusqu'au niveau haut sans décalage (0), alors que nos voiles intérieurs s'arrêtent sous la dalle (−0,20). La cage de la référence est fermée par V0041, V0048, V0050 et **V0054** ; V0051, V0052 et V0053 y sont des cloisons. V0048 et V0050 n'y bordent la cage que sur une partie : la référence les coupe, partie cage à 0, reste à −0,20.
- **Décisions de l'utilisateur :** « oui les cages doivent être à la hauteur niveau » ; bord de la cage = V0054 (et non V0053) ; « Couper comme la référence ».
- **Règle retenue :** après confirmation des cages (proposées ou déclarées à la main), un voile `interieur` dont l'axe est dans la cage ou sur son bord devient `cage` (lot `cages`, décalage haut 0). Un voile `interieur` qui ne borde ou ne traverse la cage que sur une partie est coupé au bord de la cage : partie cage en `cage`, reste en `interieur`. Les voiles `exterieur` et `joint` ne changent pas. Fiche suivante : `RDC-travail-5`, ligne `cage;CM0001;…;V0041 V0048 V0050 V0054;…;oui`.
- **Conséquence :** tâche exécutée par Fable (D-071), brief `docs/runs/2026-11-12-lot7-essai-complet/hauteur-cage-t10.md`. Revue Codex après le 2026-11-25 20:37.

## D-075 — Lecteur DXF : un voile qui rencontre un autre voile va jusqu'à son axe (2026-11-23)

- **Constat :** S5 avec `RDC-travail-5` : environ 16 murs ont le même axe et les mêmes niveaux que la référence, mais il leur manque 0,10 m (une demi-épaisseur) à un bout. Sur la fiche, hors Revit, 64 extrémités de voiles s'arrêtent au nu d'un voile non parallèle, 56 vont déjà jusqu'à son axe. Revit en raccorde une partie de lui-même (correction 5), pas toutes.
- **Décision de l'utilisateur :** « Prolonger à l'axe » (plutôt que tolérer l'écart dans la mesure).
- **Règle retenue :** dans le lecteur, une extrémité de voile située au nu d'un voile non parallèle, dans l'étendue de ce voile, est prolongée sur son propre axe jusqu'à l'axe de ce voile. Dans un angle où les deux voiles s'arrêtent chacun au nu de l'autre, les deux vont au croisement de leurs axes. Les extrémités libres et celles déjà à l'axe ne bougent pas. C'est la convention d'axe à axe déjà admise par D-068.
- **Conséquence :** tâche exécutée par Fable (D-071), brief `docs/runs/2026-11-12-lot7-essai-complet/raccord-axe-t10.md`. Les sols ne doivent pas changer (contour au nu intérieur). Fiche `RDC-travail-6` publiée le 2026-11-24. Essai dans Revit le 2026-11-24 : S3 réussi, sols inchangés (48,08 / 166,33 / 451,91 / 478,79 m²), S5 64/104 et 2 inventés (au lieu de 60/104 et 19). **Maquette acceptée par l'utilisateur le 2026-11-24**, commit sur sa demande. Revue Codex après le 2026-11-25 20:37.

## D-076 — Portes dans les voiles réunis : murs pleins pour l'instant (2026-11-24)

- **Constat :** S5 avec `RDC-travail-6` : V0011 et V0055 ont chacun environ 1,5 m de mur qu'aucun mur de la référence ne couvre. Le lecteur a réuni des voiles alignés à travers un vide (baie supposée) : 1,5 m sur V0011, 1,7 m sur V0055. Dans le DXF, ces vides sont des portes (battants et gonds sur le calque `03 - reste` : locaux EDF et EAU pour V0011, porte double près du local fibre pour V0055). La référence n'y met aucun mur. D'autres vides réunis de même ordre existent : V0048 (1,7 m), V0050 (1,9 et 2,6 m), V0028 et V0069 (0,9 m) ; les 17 autres font 0,4 m ou moins.
- **Décision de l'utilisateur :** « Laisser les murs pleins ». Les voiles restent continus à travers les portes ; les portes seront percées plus tard, dans un lot d'ouvertures.
- **Conséquence :** aucun changement de code ni de fiche. Le comparateur continue de compter ces longueurs dans `excedents` (D-073) ; elles sont connues et ne sont pas des défauts du lecteur. À reprendre quand un lot d'ouvertures sera ouvert.

## D-077 — Ordre des travaux après les voiles et les sols (2026-11-24)

- **Décision de l'utilisateur :** « il faudrait après les sols et voiles faire le travail pour les portes, fenêtres, poteaux, poutres, par ordre. Puis les plans en PDF. »
- **Ordre retenu :** après le lot 7 (voiles et sols), les éléments arrivent dans cet ordre : 1. portes ; 2. fenêtres ; 3. poteaux ; 4. poutres. La lecture des plans en PDF vient ensuite.
- **Conséquence :** il s'agit d'un ordre de travail, pas d'une autorisation. Chaque étape demandera son propre cadrage et sa propre autorisation (D-019), avec un skill et des outils génériques par élément (D-052). Les portes reprennent les vides laissés en murs pleins (D-076 : V0011, V0055, V0048, V0050, V0028, V0069). La place de la lecture générale des plans DXF (D-052) dans cet ordre reste à fixer.

## D-078 — Finir le lot 7 avant les portes (2026-11-25)

- **Constat :** D-077 place les portes « après le lot 7 ». Or le lot 7 n'est pas clos : 7A est encore à la tâche 10, 7B (fiche validée par l'utilisateur, chronométrée) et 7C (essai complet avec Chatouf, payant) n'ont pas commencé (D-048).
- **Décision de l'utilisateur :** « A » : terminer d'abord le lot 7 (clore 7A, puis 7B, puis 7C, chacun sur autorisation), les portes ensuite.
- **Raison :** les portes se posent dans les voiles ; elles doivent partir d'une base de voiles stable et mesurée.
- **Conséquence :** cadrage des portes reporté après la clôture du lot 7. Prochaine étape : clôture de 7A (repasse des scénarios S1, S2, S4, S6, joués pour la dernière fois le 2026-11-20, avant les changements C# de D-069 à D-074 ; rapport de clôture en PDF à valider).

## D-079 — Clôture de 7A avec sept réserves (2026-11-25)

- **Décision :** l'utilisateur valide `docs/runs/2026-11-12-lot7-essai-complet/rapport-7a.pdf` et la clôture de 7A, avec sept réserves à porter au rapport du lot 7 : 1. mesure indicative sur une fiche de travail (64/104, 61,5 %, sous le seuil de 90 %) ; 2. portes laissées en murs pleins (D-076) ; 3. raccords en angle à 0,08 m non repris, voile au nu extérieur jamais raccourci ; 4. champ `structurel` différent de la référence sur 32 murs (signalé) ; 5. types `AI_` conservés après promotion (composant de légende dépendant) ; 6. coffre BIM en retard sur D-069 à D-075 ; 7. limites connues (lecteur propre au format par sa configuration, voiles du R+1 hors périmètre, Revit 2026 reporté, 15 petits sols du R+1 exclus).
- **Raison :** outils écrits, testés (226 Python, 312/312 C#), revus par Codex ; six scénarios réussis dans Revit 2027 avec le code actuel.
- **Conséquence :** 7A est clos. Recommandation du rapport : lancer 7B comme vraie mesure, avec arrêt prévu sous 90 % avant tout appel payant. 7B demande son propre cadrage et son autorisation. Mise à jour du coffre BIM (réserve 6) à faire par Claude avant 7C.
