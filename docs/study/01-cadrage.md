# Cadrage de l'étude — validé le 2026-11-01 (D-008)

## Cas de référence

**Dossier :** `00 - WIP\Exemple plans`. **Lecture autorisée par l'utilisateur le 2026-11-01** (projet non confidentiel ou autorisation obtenue, selon sa réponse). Dossier à garder en lecture seule et hors de ce dépôt.

| Élément | Constat | Niveau |
|---|---|---|
| Plans | 8 DWG dans `Plot - A\Plans` : A (RDC, R+1, R+2, toiture), B (RDC, R+1, toiture), et `BON--R+2` sans lettre de bâtiment | Noms de fichiers |
| Élévations | 6 DWG dans `Plot - A\elevations`, tous nommés bâtiment A | Noms de fichiers |
| Coupes | Aucun fichier identifié comme coupe | Noms de fichiers |
| Format des DWG | `AC1032` sur les 14 fichiers (format AutoCAD 2018, selon l'expertise de Claude) | En-tête lu |
| Gabarit | `Gabarit.rte`, environ 100 Mo ; version de Revit non déterminée | Taille et en-tête |
| Règles | `Règles de modélisation TCE.pdf`, 14 pages : lues en entier | Lu |
| Maquette faite à la main | **Aucune** | Réponse de l'utilisateur |

**Pas encore vus :** le contenu des DWG (calques, échelle, cotes) et celui du gabarit (familles, types). Leur qualité n'est donc pas connue. Il faudra pour cela Revit ou un outil à installer, ce qui demandera une autorisation.

## Règles de modélisation : premiers constats

Document : *Processus Gabarit, Annexe 2, Règles de modélisation TCE (hors VRD, lots techniques)*, Eiffage Construction Nord-Ouest, 26/11/2024.

- **Couverture :** gros œuvre (voiles, sols, poutres, poteaux, escaliers, fondations), clos-couvert, second œuvre, pièces, fluides, jonctions.
- **Atout :** beaucoup de règles sont précises (catégorie Revit, interdiction des multicouches, modélisation niveau par niveau) et semblent vérifiables automatiquement. À confirmer à la brique 6.
- **Manques :** il renvoie à une *Annexe 1, Contenu de la maquette numérique*, à une *Convention de nommage* et à une *Nomenclature*, absentes du dossier.
- **Points à clarifier :**
  - le texte en rouge : règle validée, note interne ou brouillon ? ;
  - p. 3, « murs multicouches interdits » et, en rouge, « autorisés pour la structure mais désolidarisés » ;
  - passages inachevés : « Les escaliers métalliques… » (p. 11), « voir pour passer en plafond » (p. 11).
- **Forme :** plusieurs règles reposent sur des figures (jonctions, annexe B.1). Une version texte seule en perdrait une partie.

## Périmètre du premier essai

**Validé par l'utilisateur le 2026-11-01 :** bâtiment A, RDC, gros œuvre (voiles, sols, poteaux, poutres).

**Réserve :** les plans n'ont pas encore été ouverts. S'ils ne montrent pas les poteaux et les poutres, l'essai commencera par les voiles et les sols.

## Mesure de réussite

**Validée par l'utilisateur le 2026-11-01.** Les seuils ont été proposés par Claude : ils ne viennent d'aucune mesure.

| Critère | Ce qu'on mesure | Seuil |
|---|---|---|
| Exactitude | Part des éléments présents, au bon endroit, avec les bonnes dimensions, par rapport aux plans | Au moins 90 % |
| Respect des règles | Écarts aux règles : catégorie, type du gabarit, contraintes de niveau, dessus ou dessous de dalle | Aucun écart non signalé |
| Honnêteté | Ce que l'outil n'a pas compris est signalé, jamais inventé | Aucun élément inventé sans signalement |
| Temps gagné | Temps total, relecture et corrections comprises, comparé au travail à la main | Au moins 2 fois moins de temps |

**Base de temps :** une demi-journée pour ce RDC à la main, selon l'estimation de l'utilisateur, qui précise que cela dépend de la complexité du projet. En comptant une demi-journée comme 4 h (hypothèse de Claude, non confirmée), l'objectif serait d'environ 2 h. Cette base n'a pas été chronométrée. La mise en place initiale de l'outil n'est pas encore tranchée dans ce calcul.

## Exigence ajoutée par l'utilisateur

**Boucle d'auto-amélioration des skills et des agents**, pour améliorer le processus (demande du 2026-11-01).

- **Statut :** exigence à étudier. Sa forme et sa faisabilité ne sont pas établies.
- **Place dans l'étude (proposition) :** à traiter avec la brique 3 (connaissances BIM) et la brique 6 (contrôle qualité), puis à vérifier à la revue globale.
- **Points à trancher (proposition de Claude) :** une correction ne devrait modifier un skill ou un agent qu'après validation humaine ; chaque modification devrait être rejouée sur des cas de contrôle pour éviter les régressions ; chaque version devrait pouvoir être annulée.

## Poste d'essai

**Réponse de l'utilisateur du 2026-11-01 :**

- Les essais se feront sur **un autre poste**, avec **Revit 2026**, où l'utilisateur a **tous les droits**.
- Si nécessaire, la version d'essai de 30 jours de Revit 2026 pourrait être installée sur ce poste. Rien n'est installé à ce stade.

**Points à vérifier (non vérifiés) :**

- Claude n'a pas accès à l'autre poste depuis cette session. La façon d'y mener les essais reste à définir, à la brique 1 au plus tard.
- Les conditions de la version d'essai et la capacité de ce PC à faire tourner Revit 2026.
- Les 30 jours courent dès l'activation : à n'installer que lorsque les essais sont prêts.

## Référence de comparaison

**Validée par l'utilisateur le 2026-11-01 (option A) :** le RDC complet du bâtiment A modélisé à la main dans Revit, en chronométrant le temps.

- **Moment :** avant le premier essai complet de l'outil. Rien à faire à ce stade.
- **Double usage :** référence d'exactitude et mesure du temps, à la place de l'estimation d'une demi-journée.
- **En cas d'écart :** ce sont les plans qui tranchent, pas la maquette.

## Convention de nommage

**Document :** `00 - Processus GABARIT_ECNO - Annexe 1 - Codfication et Nommage.docx`, dans `Exemple plans`. Texte lu le 2026-11-01. Certains exemples sont des images, non lues (voiles, sols, poutres notamment).

**Ce qu'il couvre pour le premier essai :**

| Objet | Composition du nom | Exemple du document |
|---|---|---|
| Murs | Famille système : type d'ouvrage, matériau, épaisseur | Exemple en image, non lu |
| Sols | Famille système : type d'ouvrage, mode constructif si BA, matériau, épaisseur | `DALLE_CSP_20` |
| Poutres | `POUTRE` ou `LG`, matériau, dimensions | Exemple en image, non lu |
| Poteaux | `POTEAU`, matériau, type, dimensions | `POTEAU_BA_RECT_40x50` |

**Constats :**

- **Titre différent :** les règles citent une *Annexe 1, Contenu de la maquette numérique*. Ce document s'intitule *Annexe 1, Codification et nommage*. Il tient lieu de convention de nommage. Le document « Contenu de la maquette » reste à confirmer : autre document, ou ancien titre ?
- **Nomenclature :** toujours absente.
- **Texte en rouge :** certains passages sont étiquetés « Note Interne Méthode », mais ils portent une information utile : le mode constructif va dans le paramètre `086EC_Clef Modeconstructif`. Le rouge ne peut donc pas être ignoré sans examen. À confirmer par l'utilisateur.
- **Couverture :** « A définir » : hors du premier essai.

## Préfixe AI

**Demande de l'utilisateur du 2026-11-01 :** ajouter le préfixe `AI` au nom de tout ce que Chatouf modélise.

**Validé par l'utilisateur le 2026-11-01 (option A) :** le préfixe veut dire « à valider ». Après validation humaine, il est retiré : l'élément passe sur le type normal du gabarit (`AI_DALLE_CSP_20` devient `DALLE_CSP_20`).

**Écriture proposée, à confirmer à la brique 5 :** `AI_`, sur le nom du type. Une trace de l'origine après validation, par un paramètre, reste à étudier à la même brique.

**Conséquences à vérifier (selon la connaissance de Revit de Claude, non testé) :**

- Dans Revit, un mur ou un sol posé n'a pas de nom propre : le nom est porté par son type. Le préfixe imposerait donc des types en double, par exemple `AI_DALLE_CSP_20` à côté de `DALLE_CSP_20`.
- Les nomenclatures, filtres ou contrôles du gabarit fondés sur les noms de types pourraient ne pas reconnaître ces doublons. À contrôler dans le gabarit.
- Le préfixe est un écart à l'Annexe 1. Le contrôle qualité devra l'accepter explicitement.

## Texte en rouge

**Validé par l'utilisateur le 2026-11-01 (option C) :** le texte en rouge n'est appliqué que s'il est confirmé par l'utilisateur, passage par passage. Pour le premier essai, la relecture se limite au gros œuvre.

**Passages examinés (décision de l'utilisateur du 2026-11-01) : aucun n'est retenu.**

| N° | Source | Passage | Décision |
|---|---|---|---|
| R1 | Règles, p. 3 | Voiles intérieurs : attacher avec Attacher Haut/Bas, « uniquement avec les calculs du Bandeau Revit » | Non retenu |
| R2 | Règles, p. 4 | Paliers et balcons : distinction dans `086EC_Clef ModeConstructif` | Non retenu |
| R3 | Annexe 1, murs | Prémur, voile intérieur, voile extérieur : distinction dans ce paramètre | Non retenu |
| R4 | Annexe 1, sols | Coulée sur place, alvéolaire, prédalle : distinction dans ce paramètre | Non retenu |

**Conséquences :**

- Chatouf ne remplit pas le paramètre `086EC_Clef ModeConstructif` : l'utilisateur le renseigne manuellement.
- Chatouf n'attache pas les voiles intérieurs avec l'outil Attacher Haut/Bas.
- Les règles en noir restent applicables, comme attacher les poutres au sol (p. 5) et le mode constructif dans le nom de type (`DALLE_CSP_20`).

## Murs et couches

**Réponse de l'utilisateur du 2026-11-01 :**

- Les murs sont en général modélisés couche par couche, selon le lot, et niveau par niveau.
- Pour la structure : « autorisés mais désolidarisés ».
- Seuls les murs du lot façade peuvent être modélisés en multicouche.
- L'analyse des DWG est primordiale pour détecter la couche de structure. Si Chatouf n'y arrive pas, il pose la question à l'utilisateur pour trouver la logique de modélisation.

**Lecture confirmée par l'utilisateur le 2026-11-01 :**

- structure : toujours un mur à une seule couche, séparé des autres couches ;
- façade : mur multicouche autorisé ;
- autres lots (plâtrerie, etc.) : un mur à une seule couche par lot, séparé des autres ;
- niveau par niveau pour tous les lots, sauf la façade, qui peut être modélisée sur toute la hauteur (règles, p. 7).

**Prémurs (décision de l'utilisateur du 2026-11-01) :** modélisés en structure, donc niveau par niveau. Cela s'écarte de la page 3 des règles, qui les excepte : c'est la décision de l'utilisateur qui s'applique.

**Types existants (information de l'utilisateur, gabarit non ouvert) :** le gabarit contient des types de murs préétablis. Chatouf pourrait repérer un type existant, par exemple `EC_VOILE_20`, et le dupliquer. Même chose pour la plâtrerie.

**À vérifier à la brique 5 :**

- `EC_VOILE_20` ne suit pas la forme de l'Annexe 1 (type d'ouvrage, matériau, épaisseur, soit `VOILE_BA_20`). À l'ouverture du gabarit, relever les vrais noms et déterminer lequel fait foi.
- Le préfixe donnerait `AI_EC_VOILE_20` à partir de ce type. Le retour au type normal après validation serait alors direct (proposition de Claude, non testée).
- Que faire si le gabarit n'a aucun type à la bonne épaisseur : question à l'utilisateur, ou duplication avec modification.

**Conséquence pour la brique 2 :** détecter la couche de structure dans les DWG devient une exigence, et le doute doit déclencher une question plutôt qu'un choix silencieux. Cette détection n'a pas encore été évaluée : les DWG n'ont pas été ouverts.

## Documents non fournis

**Réponse de l'utilisateur du 2026-11-01 :** *Contenu de la maquette numérique* et *Nomenclature* existent, mais ne sont pas nécessaires pour le premier essai. Le contrôle ne couvre donc ni le contenu attendu de la maquette, ni les exigences de nomenclature.

## Fichier `BON--R+2`

**Réponse de l'utilisateur du 2026-11-01 :** c'est le R+2 du bâtiment B, avec un nom mal saisi. Hors du premier essai.

**Proposition de Claude, non validée :** devant un nom de fichier incohérent, l'outil demande au lieu de deviner.

## Niveaux et hauteurs

**Réponse de l'utilisateur du 2026-11-01 :**

- La hauteur peut se trouver dans les plans de façade ou les coupes.
- De préférence, Chatouf demande à l'utilisateur de confirmer les niveaux.
- Les niveaux existent déjà dans le gabarit : il faut ajuster leur altimétrie. Chatouf n'est pas obligé de les créer.

**À vérifier :**

- Le gabarit n'a pas encore été ouvert : noms et nombre de niveaux à relever (brique 5).
- L'altimétrie s'ajuste dans la maquette du projet, jamais dans le fichier `Gabarit.rte` d'origine (proposition de Claude).
- Le cas d'un projet qui demande plus de niveaux que le gabarit reste à traiter.
- La source de l'épaisseur des dalles et de la retombée des poutres n'est pas tranchée (brique 2) : l'outil demande si l'information manque, sans l'inventer, selon le critère d'honnêteté validé.

## Questions restantes

Aucune. Le cadrage et ses quatre propositions (noms de fichiers incohérents, altimétrie, boucle d'auto-amélioration, trace de l'origine) sont validés.
