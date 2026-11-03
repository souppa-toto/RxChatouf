# Brique 4 — Orchestration des tâches (notes de travail, non validées)

Date : 2026-11-02. Étapes 1 à 5 de la méthode. **Rien n'a été testé.** Synthèse : `07-brique-4-synthese.pdf`.

Niveaux de preuve : `LU` (code lu directement), `SOURCE` (référence externe, lue à travers un outil de synthèse), `RECOUPÉ` (information vue dans des extraits de recherche), `UTILISATEUR`, `DÉDUCTION`, `PROPOSITION`.

## 1. Besoin (`PROPOSITION`)

Enchaîner, de la demande au rapport, les décisions déjà validées : lecture des plans (D-010), règles (D-012), modélisation (D-011) et contrôle (D-013), avec des arrêts humains aux bons endroits et une trace complète.

Chaîne de départ :

1. Demande de l'utilisateur.
2. Lecture du DXF et préparation de la fiche, avec les règles du coffre.
3. **Arrêt :** validation de la fiche.
4. **Arrêt :** niveaux et types `AI_`.
5. **Arrêt :** création d'un lot.
6. Contrôle du lot.
7. **Arrêt :** corrections proposées, puis nouveau contrôle.
8. **Arrêt :** retrait de `AI_`, après relecture.

## 2. Ce que Chatouf offre déjà

Code de `00 - WIP\clone\forge`, en lecture seule. `LU`

| Mécanisme | Constat | Référence |
|---|---|---|
| Sous-agents | 1 à 3 tâches ; fichiers seulement : **ni commande, ni Internet, ni MCP, ni délégation** ; ils ne parlent pas à l'utilisateur | `src/engine/subagents.ts:1-3`, `:13`, `:17` |
| Approbation MCP | Par serveur et par outil : `auto`, `writes`, `prompt`, `approve` ; l'absence d'annotation compte comme « peut modifier » | `src/engine/mcp/config.ts:11-17`, `:258-264` |
| Détail d'une demande | Outil et arguments, coupés à 4 000 caractères | `src/engine/runner.ts:568-570` |
| « Toujours autoriser » | Enregistre une règle `allow`, qui passe avant le mode de l'outil, même `prompt` | `src/engine/runner.ts:565-572` |
| Budgets | Plafonds par jour, par mois et par fil, arrêt au plafond | `src/engine/runner.ts:343-348` |
| Interruption | Au redémarrage, tours et fils marqués interrompus, approbations en attente expirées : rien ne reprend seul | `src/engine/runner.ts:1901-1908` |

**Conséquences (`DÉDUCTION`) :**

- Le point laissé ouvert au diagnostic est tranché : les sous-agents actuels ne peuvent pas agir dans Revit. Seul l'agent principal le peut, sauf modification de Chatouf.
- Les arrêts existent déjà pour les outils MCP. Les outils d'écriture doivent toutefois être réglés sur `prompt`, et « Toujours autoriser » ne doit pas contourner une validation.
- Une fiche complète peut dépasser les 4 000 caractères affichés : l'utilisateur ne verrait qu'une partie de ce qu'il valide si le lot passe en arguments. Un outil devrait recevoir la référence d'une fiche validée et son empreinte (`PROPOSITION`).

## 3. Questions à discuter, une à la fois

1. Quelle taille de lot pour la création ? **Réponse de l'utilisateur (2026-11-02) : d'abord un petit essai de quelques voiles, puis le reste par catégorie si le résultat est bon.** Le lot par catégorie pourra devenir la règle si les essais sont fiables (`PROPOSITION`).
2. Comment Chatouf présente-t-il ses doutes pendant la préparation de la fiche ? **Réponse de l'utilisateur (2026-11-02) : selon la gravité : arrêt immédiat si le doute bloque la suite, les autres regroupés sur la fiche.**

## 4. Recherche

**Non utilisés :** Perplexity (payant, à lancer par l'utilisateur, D-006) et Claude sur Chrome.

| Constat | Niveau |
|---|---|
| Chercher la solution la plus simple et n'ajouter de la complexité que si nécessaire ; workflows pour les tâches bien définies, orchestrateur quand on ne peut pas prévoir les sous-tâches | `SOURCE`, [Anthropic](https://www.anthropic.com/engineering/building-effective-agents) |
| Text2BIM : 4 agents, Vectorworks et non Revit ; taux de respect des règles moyens de 99,4 % et 99,2 % selon le modèle ; difficultés sur les plans complexes. Génère un bâtiment depuis un texte, sans reproduire un plan existant | `RECOUPÉ`, [arXiv 2408.08054](https://arxiv.org/html/2408.08054) |
| Architecture MCP pour le BIM : variante à agent unique pour une étude de faisabilité, qui ne vise pas la comparaison de performances | `RECOUPÉ`, [arXiv 2601.00809](https://arxiv.org/pdf/2601.00809) |
| **Aucune comparaison trouvée** entre agent unique et plusieurs agents sur Revit | Recherche web |
| Ordre et permissions placés dans le code plutôt que dans le prompt, avec arrêts humains : pattern recommandé par plusieurs éditeurs ; aucune mesure indépendante | `RECOUPÉ`, [Statewright](https://dev.to/andrew-ooo/statewright-review-state-machine-guardrails-for-ai-agents-32g), [MetaCTO](https://www.metacto.com/blogs/ai-agent-state-machine-design) |

## 5. Comparaison

| Critère | A. Agent unique, ordre dans un skill | B. Agent unique, ordre gardé par les outils | C. Plusieurs agents | D. Parcours figé dans le code de Chatouf |
|---|---|---|---|---|
| Faisable avec Chatouf actuel | Oui | Oui, avec une petite adaptation | Non : sous-agents sans MCP | Non : moteur à modifier |
| Respect de l'ordre | Dépend du modèle | Refus par calcul | Dépend de chaque agent et du partage du contexte | Par construction |
| Doutes et échanges en cours | Oui | Oui | Sous-agents sans utilisateur | À concevoir |
| Traces | Fil unique | Fil unique et journal du lot | Dispersées | Fil et journal |
| Préservation de Chatouf | Totale | Forte | Faible | Faible |
| Complexité | Faible | Faible à moyenne | Élevée | Élevée |

## 6. Recommandation (`PROPOSITION`)

**Option B.** Un seul agent, celui du fil de Chatouf, avec un skill de procédure dans le coffre pour le déroulé. L'ordre et les refus sont gardés par les outils, pas par le prompt. Les sous-agents restent inutilisés. Plusieurs agents ne seront réétudiés que si un essai montre un besoin mesuré.

**Outils : complément à D-010, D-011 et D-013, soit 13 au total.**

| Outil | Rôle | Autorisation |
|---|---|---|
| `analyser_plan` | Lit le DXF par calcul et produit un brouillon de fiche avec ses doutes | Lecture libre |
| `valider_fiche` | Fige la fiche relue et enregistre son empreinte | Validation |

**Gardes par calcul :**

| Outil | Refuse si |
|---|---|
| `creer_voiles`, `creer_sols` | Fiche non validée ou modifiée depuis ; un doute bloquant reste ouvert |
| `creer_voiles` (reste des voiles), `creer_sols` | Le lot d'essai n'a pas été contrôlé et accepté par l'utilisateur |
| `appliquer_correction` | Correction absente du dernier contrôle |
| `promouvoir_types` | Règles de D-013 |

**Réglages :** outils de lecture sans demande, outils d'écriture en `prompt`. **Petite adaptation de Chatouf :** ne pas proposer « Toujours autoriser » sur un outil en `prompt`, à vérifier dans l'interface, qui n'a pas été lue sur ce point. Toute adaptation est faite sur une copie.

**Doutes :** bloquants (plan illisible, niveau introuvable, échelle incohérente) : arrêt immédiat ; autres : regroupés sur la fiche.

**Traçabilité :** le fil de Chatouf garde demandes, appels et approbations. `rapport_lot` ajoute l'empreinte de la fiche, la version Git du coffre, les règles appliquées, les éléments créés ou modifiés, les contrôles et les erreurs.

**Interruption :** rien ne reprend seul. Chatouf commence par `rapport_lot`, puis l'utilisateur choisit de poursuivre ou d'annuler le lot. Le comportement réel de l'add-in en cas de coupure est à tester.

**Risques :** une dizaine d'arrêts au moins, qui pourrait pousser à valider sans lire et réduire le gain de temps ; modèle qui contourne le skill sans pouvoir contourner les gardes, d'où des refus répétés et un coût ; journal et gardes à développer ; empreinte valable pour un fichier, pas pour la qualité de la relecture.
