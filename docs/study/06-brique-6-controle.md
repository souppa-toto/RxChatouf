# Brique 6 — Vérification et contrôle qualité (notes de travail, non validées)

Date : 2026-11-02. Étapes 1 à 5 de la méthode, en cours. **Rien n'a été testé : ni dans Revit, ni dans Solibri, ni sur un export IFC.**

Niveaux de preuve : `LU`, `SOURCE` (référence externe, lue à travers un outil de synthèse), `RECOUPÉ` (page d'origine inaccessible, information vue dans des extraits de recherche), `EXPERTISE` (connaissance de Claude, non sourcée), `UTILISATEUR`, `DÉDUCTION`, `PROPOSITION`.

## 1. Besoin (`PROPOSITION`)

Vérifier ce que Revit contient réellement après la création, signaler chaque écart, laisser l'utilisateur décider avant le retrait du préfixe `AI_`, et mesurer les quatre critères du cadrage (exactitude, respect des règles, honnêteté, temps gagné).

Trois moments de contrôle :

1. Avant la création : refus d'un type ou d'un niveau introuvable (D-011).
2. Après la création : relecture de la maquette, comparée à la fiche, aux règles et aux plans.
3. Avant le retrait de `AI_` : relecture humaine du rapport (`promouvoir_types`).

Limites à traiter :

- Une fiche fausse passe un contrôle fondé sur la fiche : il faut aussi une comparaison directe avec les plans. Pour le premier essai, le RDC modélisé à la main peut servir de référence.
- Écarts voulus, à classer « à reprendre » et non en erreur : préfixe `AI_`, `086EC_Clef ModeConstructif` vide, jonctions, pli de dalle.
- Non couverts au premier essai : *Contenu de la maquette numérique* et *Nomenclature*.

## 2. Questions à discuter, une à la fois

1. Comment une maquette est-elle contrôlée aujourd'hui ? **Réponse de l'utilisateur (2026-11-02) : avec un logiciel dédié, Solibri.**
2. Avec quelles règles ? **Réponse de l'utilisateur (2026-11-02) : les règles standard de Solibri, sans adaptation à la charte.** Conséquence (`DÉDUCTION`) : aucun contrôle existant ne couvre aujourd'hui la charte de façon formelle.
3. Solibri est-il utilisable sur le poste d'essai ? **Réponse de l'utilisateur (2026-11-02) : non, il est sur un autre poste ; il faudrait y transférer l'export IFC.** Conséquence (`DÉDUCTION`) : Chatouf ne peut pas piloter Solibri dans le premier essai.
4. Comment relire les anomalies ? **Réponse de l'utilisateur (2026-11-02) : une liste dans Chatouf (élément, règle, écart) et une vue dédiée dans Revit où les éléments à vérifier ressortent en couleur.** Écartés pour l'instant : rapport à part, liste reliée à Revit par un clic.
5. Que fait Chatouf quand il détecte une anomalie ? **Réponse de l'utilisateur (2026-11-02) : il propose une correction précise et ne l'applique qu'après son accord.**
6. À partir de quel écart un élément est-il mal placé par rapport au plan ? **Réponse de l'utilisateur (2026-11-02) : ± 1 cm pour commencer.** Valeur sans mesure à l'appui, à ajuster après le passage du RDC fait à la main dans le contrôle.

## 3. Recherche

**Sources utilisées :** recherche web de Claude Code, documentation Autodesk, notes de version Solibri. **Non utilisés :** Perplexity (payant, à lancer par l'utilisateur, D-006), Claude sur Chrome.

| Constat | Niveau |
|---|---|
| `View.SetElementOverrides(elementId, overrideGraphicSettings)` : surcharge graphique d'un élément dans une vue ; refusée si le type de vue ne l'admet pas | `SOURCE`, [Autodesk 2026](https://help.autodesk.com/cloudhelp/2026/ENU/Revit-API-MainReference/files/html/a6f1ced3-1f1c-dd42-c0ca-f15f301d1cad.htm) |
| `Document.GetWarnings` : même liste que le dialogue *Revoir les avertissements* ; `FailureMessage.GetFailingElements` donne les éléments en cause | `SOURCE`, [GetWarnings](https://help.autodesk.com/cloudhelp/2026/ENU/Revit-API-MainReference/files/html/4774613d-600a-e1b5-b5aa-f1ee3b14394c.htm), [GetFailingElements](https://help.autodesk.com/cloudhelp/2026/ENU/Revit-API-MainReference/files/html/d4cb3371-7f54-d414-9e68-63c58a2da83f.htm) |
| Model Checker d'Autodesk : jeux de contrôles personnalisables par un configurateur ; **son API n'est plus prise en charge à partir de la version livrée pour Revit 2026** | `RECOUPÉ` : [page Autodesk](https://interoperability.autodesk.com/modelchecker.php) en 403, [forum Autodesk](https://forums.autodesk.com/t5/revit-api-forum/model-checker-api-in-revit-2026-no-longer-supported/m-p/13812836) |
| Solibri Autorun : contrôles et export BCF définis dans un fichier XML, lancés en ligne de commande ou par tâche planifiée ; ouvert à tous les utilisateurs de Solibri Office | `SOURCE`, [notes 9.10.8](https://www.solibri.com/articles/solibri-9-10-8-release-notes) |
| Solibri : création de jeux de règles personnalisés | `RECOUPÉ`, descriptif de formation, pas de documentation officielle lue |
| Solibri contrôle un export IFC, pas Revit directement | `EXPERTISE` |
| `ifctester` : contrôle un IFC selon un fichier IDS, rapports console, web, JSON ou BCF | `RECOUPÉ`, copies du README d'IfcOpenShell |
| Madireddy et al. : LLM générant des scripts Python exécutés dans Revit, contrôle semi-automatique, 2 cas. Résumé sans chiffres | `SOURCE`, résumé, [arXiv 2506.20551](https://arxiv.org/abs/2506.20551) |
| **Aucune étude trouvée** mesurant les fausses alarmes ou les erreurs manquées d'un contrôle de maquette produite par une IA | Recherche web |
| Lecture des couches, contraintes, paramètres et de la ligne de localisation par l'API | `EXPERTISE`, non relu pour cette brique |

## 4. Ce que couvre chaque contrôle (`PROPOSITION`)

| Demandé (`Revit_Etude_Besoin.md`) | Contrôle pour voiles et sols | Comment |
|---|---|---|
| Instructions BIM | Une couche ; niveau par niveau ; haut des voiles ext. et int. ; dalle au nu intérieur ; trémies dans l'esquisse ; sols disjoints séparés | Calcul sur Revit, identifiant de règle du coffre |
| Familles et types | Catégorie, type `AI_EC_...` attendu, doublon conforme au type d'origine | Calcul sur Revit |
| Position | Ligne de localisation et contour comparés à la fiche | Calcul, selon la tolérance |
| Dimensions et contraintes | Épaisseur, niveaux, décalages, hauteur | Calcul |
| Paramètres | Marquage structurel ; `086EC_Clef ModeConstructif` vide attendu, classé « à reprendre » | Calcul |
| Cohérence | Avertissements Revit du lot ; doublons ; **élément présent et absent de la fiche (inventé) ; élément de la fiche absent (manquant)** | Calcul |
| Divergences avec les sources | Maquette comparée au DXF ; au premier essai, comparée au RDC fait à la main | Calcul, puis jugement humain |
| Conflits et géométrie générale | Règles standard de Solibri, sur export IFC, sur l'autre poste | Étape manuelle facultative |

**Classement d'un résultat :** `erreur`, `à vérifier`, `à reprendre` (écart voulu : jonctions, pli, mode constructif), `conforme`.

**Limites :** la ligne de localisation ne montre pas l'effet des jonctions sur la géométrie (`EXPERTISE`). La comparaison au DXF réutilise la même source que la fiche : elle attrape une erreur de transcription, pas une erreur du plan. Une erreur partagée par la lecture et le contrôle reste invisible.

## 5. Comparaison

| Critère | A. Contrôles métier dans l'add-in | B. Model Checker | C. Solibri, règles propres | D. IFC + IDS (`ifctester`) | E. Scripts générés par l'IA |
|---|---|---|---|---|---|
| Compare à la fiche et au plan | Oui | Non prévu d'après ce qui a été lu | À construire | Non pour la géométrie | Variable |
| Accès aux contraintes Revit | Direct | Direct | Selon l'export IFC | Selon l'export IFC | Direct |
| Pilotable par Chatouf sur le poste d'essai | Oui | Non : API retirée en 2026 | Non : autre poste | Oui, après installation | Oui |
| Reproductible | Oui | Oui | Oui | Oui | Non |
| Sécurité | Lecture seule | Lecture seule | Hors chaîne | Hors chaîne | Écartée par D-009 |
| Coût | Développement C# | Faible, à confirmer | Licence existante, règles à écrire | Faible, plus une chaîne d'export | Faible puis élevé |

## 6. Recommandation (`PROPOSITION`)

**Option A**, avec Solibri et ses règles standard comme étape manuelle complémentaire. L'IA présente et explique les résultats, mais ne décide pas de leur conformité.

**Modifications à D-011, à valider : 3 outils de plus (11 au total).**

| Outil | Rôle | Autorisation |
|---|---|---|
| `controler_lot` | Relit Revit, compare à la fiche, aux règles et au plan, classe les résultats | Lecture libre |
| `creer_vue_controle` | Crée une vue dédiée au lot, avec les éléments en couleur | Validation : modifie le document |
| `appliquer_correction` | Applique une correction acceptée, avec les mêmes refus qu'à la création | Validation |

**Règles proposées :**

- `promouvoir_types` refuse si une `erreur` reste ouverte, ou si le contrôle est antérieur à la dernière modification du lot. L'utilisateur peut accepter un écart, avec un motif noté.
- Après chaque correction, le contrôle est relancé.
- Couleurs : rouge `erreur`, orange `à vérifier`, bleu `à reprendre`. La couleur ne s'applique qu'à la vue de contrôle, pas aux éléments eux-mêmes (`DÉDUCTION`).

**Contrôler le contrôle :** sur une copie, introduire volontairement des erreurs (mauvais type, voile décalé, voile manquant, voile inventé, mauvais niveau) et compter celles qui passent. Passer aussi le RDC fait à la main dans le contrôle pour mesurer les fausses alarmes. Non réalisé.

**Boucle d'auto-amélioration, phase B (D-012) :** la même lecture, faite avant et après les reprises de l'utilisateur, donnerait un relevé de ses corrections. Au premier essai, on se limite à conserver les relevés. Aucune règle n'en découle tant que les essais n'ont pas montré que l'on sépare les vraies corrections des effets automatiques de Revit.

**Risques :** fausses alarmes qui lassent le relecteur ; erreurs communes à la lecture et au contrôle ; tolérance mal réglée ; vue de contrôle laissée dans la maquette ; temps de relecture qui réduit le gain mesuré ; différences de modélisation entre maquette manuelle et maquette de Chatouf.
