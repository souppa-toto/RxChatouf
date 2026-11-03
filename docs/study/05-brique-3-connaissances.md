# Brique 3 — Connaissances BIM (notes de travail, non validées)

Date : 2026-11-02. Étapes 1 à 5 de la méthode. **Rien n'a été créé ni testé : ni coffre, ni skill, ni essai dans Chatouf.** Synthèse : `05-brique-3-synthese.pdf`.

Niveaux de preuve : `LU` (document ou code lu directement), `SOURCE` (référence externe, lue à travers un outil de synthèse), `EXPERTISE` (connaissance de Claude, non sourcée), `UTILISATEUR` (décision de l'utilisateur), `DÉDUCTION`, `PROPOSITION`.

## 1. Besoin

Donner à Chatouf, au bon moment, les règles utiles à une tâche de modélisation, sans les charger toutes, sans contradiction, en sachant d'où vient chaque règle, et améliorer ces règles dans le temps sous contrôle humain (exigence du cadrage, D-008). `Revit_Etude_Besoin.md`, section 3, demande d'évaluer un coffre Markdown sans le tenir pour acquis. `LU`

## 2. Connaissances déjà identifiées

| Source | Contenu | Particularité |
|---|---|---|
| `Règles de modélisation TCE.pdf` | Règles par lot, 14 pages | Plusieurs règles reposent sur des figures ; texte en rouge non retenu sans confirmation (cadrage). `LU` |
| Annexe 1, Codification et nommage (`.docx`) | Forme des noms | Certains exemples sont des images. `LU` |
| `Gabarit.rte` | Types, niveaux, paramètres | Fait foi pour les noms (D-011). Extraction par script, à confirmer dans Revit. |
| Décisions de l'utilisateur (cadrage, D-010, D-011) | Exceptions et arbitrages | Peuvent s'écarter du document : les prémurs, par exemple, contredisent la p. 3. `UTILISATEUR` |
| Fiche validée d'un projet (D-010) | Données propres à un projet | Change à chaque projet, ne relève pas des règles générales. `DÉDUCTION` |

## 3. Ce que Chatouf offre déjà

Code de `00 - WIP\clone\forge`, en lecture seule. `LU`

| Mécanisme | Constat | Référence |
|---|---|---|
| Skills | Dossier avec `SKILL.md` ; seuls le nom et la description vont au modèle, qui charge le reste par `load_skill`, y compris d'autres fichiers du dossier | `src/engine/skills.ts:1-3`, `:187-197` |
| Emplacements | Projet (`.agents/skills`), utilisateur, dossiers supplémentaires, skills livrés ; un même nom masque les suivants | `src/engine/skills.ts:44-60` |
| Limites | 64 Ko lus par fichier ; 8 000 caractères pour la liste des skills | `src/engine/skills.ts:15-17` |
| Instructions permanentes | `AGENTS.md` personnel puis du projet, relu à chaque tour, taille plafonnée | `src/engine/runner.ts:94`, `:1122` |
| Enregistrement d'un skill | `save_skill` contrôle le contenu avant de demander à l'utilisateur ; un remplacement efface l'ancienne version | `src/engine/skills.ts:136-140`, `:174-175` |
| Tests de skills | `run_skill_tests` compare avec et sans le skill, ou avec son ancienne version ; **sans commande, ni réseau, ni MCP** | `src/engine/skillTests.ts:1-6` |

**Conséquences (`DÉDUCTION`) :**

- Le chargement à la demande existe déjà : le besoin de l'utilisateur ne demande pas forcément de construire un moteur de recherche.
- Rien ne conserve les versions d'un skill : la boucle d'auto-amélioration exige un historique, par exemple Git.
- Les tests de skills n'atteignent pas Revit : ils peuvent éprouver un raisonnement, pas une modélisation.

## 4. Hypothèse de travail (`PROPOSITION`, à éprouver)

Toutes les règles n'ont pas à vivre au même endroit. D-011 inscrit déjà des règles dans les outils (refus d'un type introuvable). Trois places possibles :

1. **Dans les outils :** règles vérifiables, que l'IA ne doit pas pouvoir contourner.
2. **Dans des fichiers chargés à la demande :** règles d'interprétation et de méthode.
3. **Dans la fiche du projet :** données et décisions propres au projet.

## 5. Questions à discuter, une à la fois

1. Qui fera évoluer les règles et qui utilisera Chatouf ? **Réponse de l'utilisateur (2026-11-02) : lui seul, pour l'instant.** Conséquence (`DÉDUCTION`) : ni circuit de relecture à plusieurs ni distribution d'une version validée à ce stade. Des fichiers Markdown suivis avec Git suffiraient probablement ; à confirmer par la suite de l'étude.
2. Les documents d'Eiffage (`Règles de modélisation TCE`, Annexe 1) changent-ils souvent ? **Réponse de l'utilisateur (2026-11-02) : souvent au début, rarement avec le temps (estimation).** Conséquence (`PROPOSITION`) : chaque règle porte sa source et la version du document, et une comparaison simple du texte de deux versions signale les passages modifiés, sans outil lourd. Cette comparaison ne voit pas les changements dans les figures.
3. Une nouvelle version d'un document contredit une décision de l'utilisateur : que fait Chatouf ? **Réponse de l'utilisateur (2026-11-02) : la décision reste appliquée et est signalée, à reconfirmer.** Rien ne change sans son accord.
4. D'où viennent les améliorations de la boucle d'auto-amélioration ? **Réponse de l'utilisateur (2026-11-02) : d'abord ses corrections explicites ; la comparaison de la maquette avant et après ses reprises s'ajoutera seulement si la brique 6 et les essais la montrent fiable.**
5. Chatouf doit-il s'appuyer sur le coffre-fort ? Idée ajoutée par l'utilisateur le 2026-11-02, sans certitude sur sa faisabilité. **Réponse de l'utilisateur (2026-11-02) : un coffre BIM dédié, dans un autre dossier que `Feriak Cerveau`.** `Feriak Cerveau` n'est pas connecté à Chatouf ; ce qui y est utile est recopié avec sa source. Emplacement exact à préciser.

## 6. Faisabilité d'un accès au coffre

`LU`, non testé.

- Les outils de fichiers de Chatouf refusent tout chemin hors du dossier de travail, y compris par un lien (`src/engine/tools/workspace.ts:7-22`) : un coffre extérieur n'est pas lisible tel quel.
- Voies possibles (`DÉDUCTION`) : placer le coffre dans le dossier de travail, le déclarer en dossier de skills supplémentaire (`src/engine/skills.ts:44-60`, un `SKILL.md` par dossier), ou y accéder par un serveur MCP en lecture seule.
- `Feriak Cerveau` mêle le Revit à des sujets sans rapport (bijouterie, immobilier, e-commerce, prompts vidéo), et l'étude y a constaté l'absence de charte, de gabarit et de règles de modélisation (`00-diagnostic-initial.md`). Chatouf doit aller sur le poste Eiffage (D-009) : y connecter ce coffre y exposerait ces sujets personnels, et le modèle pourrait en transmettre des extraits à son fournisseur.
- Son contenu comporte aussi des articles du web et des prompts, à traiter comme de simples données : une consigne cachée pourrait être suivie (risque 8 du diagnostic).

## 7. Recherche

**Sources utilisées :** code de Chatouf, règles p. 3-5, spécification Agent Skills, recherche web de Claude Code. **Non utilisés :** Perplexity (payant, à lancer par l'utilisateur, D-006) et Claude sur Chrome : le choix recommandé ne dépend pas d'un fait qu'ils établiraient mieux.

| Constat | Niveau |
|---|---|
| Agent Skills : `SKILL.md` de moins de 500 lignes, fichiers de référence chargés au besoin, un seul niveau de renvoi, `metadata` libre | `SOURCE`, [spécification](https://agentskills.io/specification) |
| Alnuzha et Bloch : add-in Revit, graphe de règles et LLM ; règles paramétriques 100 %, règles spatiales 20 à 60 %, génération de règles 70 % sur 20 essais. Deux expériences seulement | `SOURCE`, résumé, [ITcon 2026](https://itcon.org/paper/2026/38) |
| Wan et al. : les chaînes d'agents MCP dépassent le raisonnement RAG en rigueur et fiabilité, sur un code de l'énergie américain. Autre domaine que le nôtre | `SOURCE`, résumé, [arXiv 2510.02634](https://arxiv.org/abs/2510.02634v1) |
| Recherche par mots-clés ou vectorielle : **aucune étude directe trouvée sur une petite base documentaire relue.** Des témoignages portent sur le code | Recherche web, sources secondaires |
| `AGENTS.md` : 32 Ko au plus par défaut, ajouté au prompt | `LU`, `src/engine/settings.ts:53` |
| `load_skill` refuse un fichier hors du dossier du skill | `LU`, `src/engine/skills.ts:190-193` |
| `save_skill` n'écrit que dans le dossier projet ou utilisateur, pas dans un dossier supplémentaire | `LU`, `src/engine/skills.ts:142-147` |
| `run_skill_tests` : chemins dans le dossier de travail ; coût estimé affiché avant les essais | `LU`, `src/engine/skillTests.ts:78-79`, `src/engine/runner.ts:751` |
| `skill_trigger_eval` : vérifie si la description d'un skill le déclenche | `LU`, `src/engine/runner.ts:653` |

## 8. Essai à la main : où irait chaque règle

Répartition par Claude de 15 règles en noir : voiles et sols (p. 3-4), pli de dalle compris (p. 5). Exercice sur papier, `PROPOSITION`.

| Règle | Place principale |
|---|---|
| Voiles et sols multicouches interdits (2) | Outil : contrôle des couches, refus |
| Niveau par niveau | Outil |
| Haut des voiles extérieurs et intérieurs (2) | Outil pour le calcul ; classement extérieur ou intérieur dans la fiche validée |
| Dalles au nu intérieur | Outil ou calcul à partir de la fiche |
| Trémies dans l'esquisse | Outil |
| Sols disjoints séparés | Outil : un contour extérieur par sol |
| Joint de dilatation : 2 objets | Fichier et fiche (tracé confirmé) |
| Découpage aux seuls décalages de niveau | Fichier et fiche |
| Réservations hors esquisse | Fichier (distinguer trémie et réservation) |
| Modifier le profil, sous condition | Fichier, a priori sans objet pour l'essai |
| Paliers et balcons | Fichier, a priori sans objet pour l'essai |
| Jonctions entre modes différents | Humain (D-011), rappel au rapport de lot |
| Pli de dalle | Humain (D-011), signalé |

Soit 8 règles portées par les outils, 5 par les fichiers, 2 par l'humain. Limite : la plupart des règles d'outil dépendent d'un classement fait avant, dans la fiche. Plusieurs règles s'appuient sur une figure, et Chatouf n'envoie pas d'image au modèle (diagnostic) : il faudra les décrire en texte.

## 9. Comparaison

| Critère | A. `AGENTS.md` unique | B. Skills sur un coffre Markdown | C. Recherche vectorielle | D. Graphe de connaissances | E. Serveur MCP de règles |
|---|---|---|---|---|---|
| Existe dans Chatouf | Oui | Oui (à tester sur un dossier extérieur) | Non | Non | Client oui, serveur non |
| Chargement selon la tâche | Non, tout à chaque tour | Oui | Oui | Oui | Oui |
| Trace jusqu'à la source | Manuelle | Dans le fichier, suivi par Git | Extraits découpés | Dans le graphe | Dépend du serveur |
| Modifiable dans Obsidian | Oui | Oui | Après réindexation | Non | Selon le stockage |
| Complexité | Très faible | Faible | Moyenne | Élevée | Moyenne |

## 10. Recommandation (`PROPOSITION`)

Option B, avec les règles vérifiables dans les outils (D-011).

**Organisation :** un dépôt Git `Coffre BIM`, hors de `Feriak Cerveau`, emplacement à confirmer.

```text
Coffre BIM/
  skills/            déclaré en dossier de skills supplémentaire
    bim-commun/      SKILL.md, priorités, nommage, niveaux
    bim-voiles/      SKILL.md, règles, exemples
    bim-sols/        SKILL.md, règles, exemples
  sources/           versions des documents d'Eiffage, figures
  decisions/         décisions de l'utilisateur
  controles/         cas de contrôle de la boucle
```

**Fiche d'une règle :** identifiant stable, texte, statut (`en vigueur`, `à reconfirmer`), source avec document, version et page, décision liée, portée, place (outil, fichier, humain), exceptions, dépendances.

**Priorités en cas de conflit :** décision de l'utilisateur, puis gabarit pour les noms, puis documents d'Eiffage, puis expertise. Le texte en rouge n'entre que confirmé (D-008). Une nouvelle version contraire laisse la décision en vigueur, mais la marque à reconfirmer (question 3). Ces priorités regroupent des décisions existantes, et l'ordre complet reste à valider.

**Traçabilité :** chaque lot de modélisation note la version Git du coffre et les identifiants des règles appliquées, dans `rapport_lot`. Ajout à D-011, à valider.

**Boucle d'auto-amélioration, phase A :**

1. L'utilisateur signale une erreur.
2. Dans une session dont le dossier de travail est le coffre, Chatouf propose une modification de règle et un cas de contrôle.
3. `run_skill_tests` rejoue les cas de contrôle, à coût annoncé, sur un raisonnement seulement (fiche en entrée, appels attendus en sortie). Revit n'est pas atteint.
4. L'utilisateur relit le diff et valide, puis commit. Annulation par Git.

La session de modélisation a son propre dossier de travail : les outils de fichiers ne peuvent donc pas écrire dans le coffre (`DÉDUCTION`, l'effet des commandes shell reste à vérifier). La boucle ne modifie jamais le code des outils. La phase B (comparaison de la maquette) attend la brique 6.

**Périmètre initial :** voiles et sols seulement. Le reste des 14 pages attend les essais.

**Risques :** skill non déclenché, à mesurer par `skill_trigger_eval` ; figures mal décrites ; description du coffre à jour mais outil non aligné (lien à contrôler par identifiant) ; règles d'Eiffage envoyées au fournisseur d'IA à chaque chargement, à couvrir par l'accord avec la DSI ; dépôt distant non autorisé sans accord d'Eiffage ; présence de Git sur le poste Eiffage non vérifiée.
