# Revue globale de cohérence (notes de travail, non validées)

Date : 2026-11-02. Synthèse : `08-revue-globale-synthese.pdf`. **Revue sur papier, à partir de D-007 à D-016 et du code de Chatouf lu sans exécution. Rien n'a été testé.**

## 1. Chaîne retenue

Chatouf, agent unique et skills du coffre BIM → client MCP stdio → serveur local → add-in C# écrit par nos soins → `ExternalEvent` → Revit. `analyser_plan` et `valider_fiche` côté serveur ; les 11 autres outils côté add-in.

13 outils : `analyser_plan`, `valider_fiche`, `lire_contexte`, `ajuster_niveaux`, `preparer_types_ai`, `creer_voiles`, `creer_sols`, `controler_lot`, `creer_vue_controle`, `appliquer_correction`, `annuler_lot`, `rapport_lot`, `promouvoir_types`.

## 2. Les dix contrôles demandés

| Contrôle | Résultat |
|---|---|
| Compatibilité des solutions | Compatibles sur le papier. Client MCP et skills lus dans le code ; add-in inexistant |
| Échanges entre composants | Formats à définir : fiche, lot, résultat de contrôle, identifiants de règles |
| Couverture des besoins | Partielle, voulue : voir section 4 |
| Contradictions | D-009 et D-011 remplacées en partie par D-016. Aucune autre contradiction trouvée. Cinq manques : section 3 |
| Redondances | Aucune parmi les 13 outils. `rapport_lot` et `controler_lot` ont des rôles distincts |
| Dépendances | `analyser_plan` exige un langage : les scripts de la brique 2 sont en Python, présence non vérifiée sur le poste. Serveur, Git et Revit 2026 à confirmer sur le poste |
| Risques d'intégration | Contournement des gardes, section 3 ; lecture DXF ; coût du développement |
| Conséquences sur Chatouf | Une petite adaptation (D-014), un réglage MCP, un dossier de skills. Sur une copie, avec autorisation distincte |
| Faisabilité globale | **Plausible pour voiles et sols, non démontrée** : aucun essai de bout en bout |
| À expérimenter | Section 5 |

## 3. Manques et ajustements proposés (`PROPOSITION`)

| N° | Manque | Ajustement proposé |
|---|---|---|
| A1 | Les gardes peuvent être contournées : l'agent peut écrire des fichiers dans son dossier de travail, et une commande shell pourrait lire le jeton dans `%APPDATA%`. Sur le PC, chaque commande demande l'accord (`src/engine/runner.ts:599-602`, `LU`) | Fiche validée, empreinte et journal hors du dossier de travail. Gardes dans l'add-in, pas seulement dans le serveur. Refuser toute commande shell qui toucherait à ces fichiers |
| A2 | Revit ne donne pas simplement la date de dernière modification d'un élément (`EXPERTISE`, à vérifier) : la règle « contrôle antérieur à la dernière modification » (D-013) est fragile, surtout après vos reprises à la main | `promouvoir_types` relance lui-même le contrôle et ne se fonde que sur ce résultat. Même effet, sans date |
| A3 | Une transaction validée ne s'annule probablement plus par l'API : `annuler_lot` (D-011) n'a pas de mécanisme, et il pourrait effacer vos reprises | Supprimer les éléments notés au lot, après comparaison au relevé de création ; refuser et demander si des éléments ont changé. Niveaux et types traités à part |
| A4 | Aucun outil ne compare au RDC fait à la main (D-013) : deux maquettes ouvertes ne sont pas prévues | Relevé des deux maquettes dans un fichier, comparé hors Revit, avec la tolérance de ± 1 cm. Outil de mesure de l'essai, hors des 13 |
| A5 | Haut des voiles intérieurs : dépend de la dalle à +1,75, non modélisée et lue à 20 cm sur une seule coupe (D-010, D-011) | Doute bloquant sur la fiche : pas de voile intérieur sans épaisseur confirmée, comme pour le sol du RDC |

## 4. Couverture du besoin initial

| Demandé | État |
|---|---|
| Lecture DWG | Par export DXF manuel, pour l'essai |
| PDF, images, éléments liés dans Revit | Non traités : écartés pour l'essai, à étudier ensuite |
| Élévations et coupes, contradictions entre documents | Partiel : cas du bâtiment A relevés à la main (D-010), détection automatique non conçue |
| Voiles et sols | Direction d'étude complète |
| Poteaux, poutres, autres lots | Reportés : absents des plans disponibles ou hors essai |
| Gabarit, nommage, règles | Direction d'étude ; gabarit jamais ouvert dans Revit |
| Agents, skills, connaissances | Direction d'étude |
| Contrôle, signalement, validation | Direction d'étude |
| Traçabilité | Conçue : fil de Chatouf et `rapport_lot` |
| Boucle d'auto-amélioration | Phase A conçue, phase B conditionnée aux essais |
| Revit 2026 et versions ultérieures | Revit 2026 visé ; 2027 à essayer |

## 5. Ordre des essais proposé

Du moins cher au plus cher, chaque étape pouvant arrêter le projet :

1. **Lecture seule du DXF :** prototype de `analyser_plan` sur le RDC, comparé à la main, sans Revit ni IA. C'est le risque principal : l'étude de 2025 relève un F1 de 84,9 % sur les murs, sur d'autres données.
2. **Gabarit ouvert dans Revit 2026, sur une copie :** types, niveaux, préfixe `AI_`, point de référence.
3. **Connexion minimale :** lecture seule depuis Chatouf, avec jeton et écoute locale.
4. **Un voile, un sol avec trémie :** contraintes, boucles internes, jonctions, annulation.
5. **Vous modélisez et chronométrez le RDC à la main.**
6. **Petit essai, puis RDC complet :** mesure des quatre critères.

## 6. Corrections à reporter au rapport final

Text2BIM ; Solibri et fédération de modèles Revit ; mécanisme de `annuler_lot` ; risque sur le seuil de 90 %, dont la mesure reste à définir : éléments présents, au bon endroit, à ± 1 cm.
