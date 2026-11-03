# Brique 5 — Moteur de modélisation Revit (notes de travail, non validées)

Date : 2026-11-02. Étapes 1 à 4 de la méthode. **Rien n'a été testé dans Revit. Le gabarit n'a pas été ouvert dans Revit.** Synthèse : `04-brique-5-synthese.pdf`.

Niveaux de preuve : `LU` (document lu directement), `MESURÉ` (extrait de `Gabarit.rte` par script, `04-brique-5-scripts/`), `SOURCE` (référence Autodesk ou code du dépôt, lus à travers un outil de synthèse), `EXPERTISE` (connaissance de Claude, non sourcée), `DÉDUCTION`, `PROPOSITION`.

## 1. Besoin

Créer dans Revit, à partir de la fiche validée (D-010), les voiles et les sols du RDC du bâtiment A, avec les types du gabarit, sur les bons niveaux, selon les règles, de façon annulable et contrôlable.

## 2. Gabarit : ce que l'extraction montre

Méthode : lecture du fichier composé, décompression des blocs gzip, filtrage de 77 745 chaînes. 4 669 blocs lus, 1 317 en échec. **Une chaîne présente ne prouve pas qu'un élément existe encore** : à confirmer dans Revit. `MESURÉ`

| Constat | Détail |
|---|---|
| Format | Revit **2025**, build 20250515_1515, alors que l'essai vise Revit 2026 |
| Nom interne | `Gabarit_2026_teste MDK.rte` : le mot « teste » pose la question de la bonne version |
| Voiles | `EC_VOILE_BA_16`, `_18`, `_20` |
| Sols | `EC_DALLE_BA_20`, `EC_DALLE_BA_25`, `EC_DALLE_DAP_16+5+2`. Aucun `EC_DALLE_BA_23` ni `EC_DALLE_CSP_20` |
| Niveaux | `SS4 Archi - Fondations`, `SS1 Archi - PH SS2`, `RDC Archi - PH SS1`, `R+1 Archi - PH RDC`, jusqu'à `R+10 Archi - PH R+9` |
| Préfixe `AI` | `AI RDC`, `AI / RDC`, `AI_NIV_NGF`, `AI_NIV_REF`. `ai:Arase inf` suggère « arase inférieure » (`DÉDUCTION`). Pas de collision directe avec `AI_EC_...`, mais un même sigle pour deux sens |
| Paramètres | `086EC_Clef ModeConstructif`, avec les valeurs `VOILE EXT`, `VOILE INT`, `VOILE JD`, `PREMUR`, `PLANCHER CSP`, etc. |
| Pli de dalle | `PLI DE DALLE` présent |

**Noms : trois sources divergent.** Annexe 1 : `VOILE_BA_18`, `DALLE_BA_16+5+2` (images lues). Règles p. 4 : `DALLE_CSP_20`. Gabarit : `EC_VOILE_BA_20`, `EC_DALLE_BA_20`. L'information de l'utilisateur (`EC_VOILE_20`) ne figure pas dans le gabarit sous cette forme. `LU` + `MESURÉ`

## 3. Règles applicables aux voiles et aux sols

Règles p. 3-5, `LU`. Texte en rouge non retenu (cadrage).

| Règle | Conséquence pour le moteur | Réalisation |
|---|---|---|
| Multicouches interdits | Type à une couche | Contrôle du type : `EXPERTISE` |
| Niveau par niveau | Un mur par niveau | `Wall.Create` : `SOURCE` |
| Voiles ext., cages, prémurs, JD : dessus dalle à dessus dalle | Haut sur le niveau supérieur | Contrainte supérieure par paramètre : `EXPERTISE` |
| Voiles int. : dessus dalle à dessous dalle | Haut sur le niveau supérieur, moins l'épaisseur de dalle | Décalage supérieur : `EXPERTISE`. Pas d'attache (R1 non retenu) |
| De part et d'autre d'un JD : 2 objets | Détecter les JD | **Détection non étudiée à la brique 2.** Textes `JD` vus sur le plan |
| Interdire la jonction entre types ou modes constructifs différents | Fins de murs à traiter | `WallUtils.DisallowWallJoinAtEnd` : `SOURCE`. Effet sur la géométrie : à tester |
| Sols multicouches proscrits | Type à une couche | Contrôle du type : `EXPERTISE` |
| Découpage seulement aux décalages de niveau, via objet « Pli de dalle » (famille poutres) | Touche la partie à −0,65 | Hors du périmètre voiles et sols : à arbitrer |
| Dalles au nu intérieur des voiles périphériques | Contour = face intérieure du voile | Calcul depuis la fiche : `DÉDUCTION` |
| Trémies dans l'esquisse, réservations hors esquisse | Boucles intérieures | `Floor.Create` accepte plusieurs boucles (`SOURCE`), mais la page ne dit pas comment les ouvertures sont interprétées : à tester |
| Sols disjoints : séparés | Un sol par contour | `DÉDUCTION` |

Capture p. 3 : mur en « Nu fini Extérieur », contrainte inférieure `SS1 Archi`. Simple exemple, pas une règle écrite. `LU`

## 4. API Revit 2026

| Élément | Constat | Niveau |
|---|---|---|
| `Wall.Create(doc, curve, wallTypeId, levelId, height, offset, flip, structural)` | Mur à profil rectangulaire ; `flip` inverse intérieur et extérieur ; hauteur > 0 ; unités en pieds d'après les exceptions ; transaction obligatoire | `SOURCE` |
| `Floor.Create(doc, IList<CurveLoop>, floorTypeId, levelId)` | Boucles planes, horizontales, fermées, sans intersection ; aucun drapeau structurel ; décalage par `FLOOR_HEIGHTABOVELEVEL_PARAM` ; `BoundaryValidation` pour valider | `SOURCE` |
| `WallUtils.DisallowWallJoinAtEnd(wall, end)` | Empêche ou rompt la jonction à une extrémité | `SOURCE` |
| `IFailuresPreprocessor` | Traite les avertissements d'une transaction donnée | `SOURCE` |
| Revit 2026 | `ElementId(int)` et `IntegerValue` retirés ; méthodes d'attache de mur ajoutées | `SOURCE` |
| `ElementType.Duplicate`, `Element.ChangeTypeId`, `Level.Elevation`, `TransactionGroup`, paramètres de contrainte et de justification | Non relus | `EXPERTISE` |

## 5. Code de `mcp-servers-for-revit` (branche `main`, lu à travers un outil de synthèse)

**Ce n'est pas la relecture complète exigée par D-009.** `SOURCE`

| Constat | Conflit |
|---|---|
| Type absent ou introuvable : premier type de la catégorie, avec avertissement | Critère d'honnêteté ; mauvais type possible |
| `structural = false` en dur pour les murs | Choix non réglable |
| Murs : hauteur libre, aucune contrainte supérieure | Règles des hauts de voile |
| Aucune ligne de justification | Position incertaine |
| `FindNearestLevel` : niveau le plus proche | Niveau voisin pris sans signal |
| Sols : `OuterLoop` seul, contours quelconques, pas d'ouverture | Règle des trémies |
| Une transaction par élément, pas de groupe ; les éléments validés restent après une erreur | Essai à moitié créé, annulation difficile |
| Pas de préprocesseur d'échecs ; `TaskDialog` en cas d'erreur | Blocage possible d'une série |
| Aucun accès aux paramètres, aucun changement de type, aucune duplication | Préfixe `AI_`, promotion |
| `delete_element`, `send_code_to_revit` présents | À retirer ou borner |

Réutilisable a priori : `server/`, `plugin/`, le passage par `ExternalEvent`, la structure de `commandset/`. `DÉDUCTION`

## 6. Comparaison

| Critère | A. Outils du dépôt tels quels | B. Outils métier bornés dans l'add-in | C. Code C# généré par l'IA |
|---|---|---|---|
| Respect des règles | Non | Par construction | Variable |
| Fiabilité | Repli silencieux | Refus si doute | Non reproductible |
| Annulation | Partielle | Lot entier | Variable |
| Coût | Faible | Développement C# | Faible puis élevé |
| Sécurité | À durcir | Élevée | Écartée par D-009 |

## 7. Recommandation (`PROPOSITION`)

Option B : garder la chaîne du dépôt, remplacer les outils de création.

| Outil | Rôle | Autorisation |
|---|---|---|
| `lire_contexte` | Niveaux, types, paramètres, couches | Lecture libre |
| `ajuster_niveaux` | Altimétrie confirmée | Validation |
| `preparer_types_ai` | `EC_VOILE_BA_20` → `AI_EC_VOILE_BA_20` | Validation |
| `creer_voiles` | Lot depuis la fiche, refus si type ou niveau introuvable | Validation |
| `creer_sols` | Contours et trémies | Validation |
| `annuler_lot` | Annule un lot | Validation |
| `rapport_lot` | Résultat et avertissements | Lecture libre |
| `promouvoir_types` | `AI_` → type normal, après revue humaine | Validation |

Classement, après les arbitrages de la section 8 : **natif** (familles système, types, niveaux, paramètres, transactions) ; **automatisable** (création, hauts de voile, marquage structurel, contrôle de couches) ; **à développer** (outils ci-dessus, passage de la fiche aux appels, détection des joints, trace) ; **humain** (`086EC_Clef ModeConstructif` et jonctions, pli de dalle, confirmation des joints, points ouverts, promotion).

Essais dans l'ordre (non réalisés) : lecture du gabarit sur une copie ; 1 voile extérieur ; 1 voile intérieur ; 1 sol avec trémie ; duplication et promotion ; annulation d'un lot ; lot complet.

## 8. Questions à discuter, une à la fois

1. `Gabarit.rte` (nom interne « teste », format 2025) est-il le bon gabarit ? **Réponse de l'utilisateur (2026-11-02) : oui, c'est le gabarit de référence.** Conversion par Revit 2026 à l'ouverture, sur une copie (`EXPERTISE`, non testé).
2. Quelle(s) dalle(s) dans l'essai du RDC : −0,95, +1,75 ou les deux ? **Réponse de l'utilisateur (2026-11-02) : le sol du RDC seulement (−0,95).** Écart avec la recommandation de Claude (les deux). Conséquence (`DÉDUCTION`) : le haut des voiles intérieurs dépend toujours de l'épaisseur de la dalle à +1,75, non modélisée (20 cm lus sur une seule coupe, soit +1,55).
3. Quel nom fait foi : gabarit (`EC_VOILE_BA_20`), Annexe 1 (`VOILE_BA_20`) ? **Réponse de l'utilisateur (2026-11-02) : le gabarit.** Chatouf part des types `EC_...` existants ; doublon `AI_EC_VOILE_BA_20`, retour sur `EC_VOILE_BA_20` après validation humaine.
4. Dalle de 23 cm au RDC sans type dans le gabarit : que faire ? **Réponse de l'utilisateur (2026-11-02) : ne sait pas. Point ouvert, à vérifier auprès de l'architecte.** Chatouf ne pose pas le sol du RDC sans confirmation de l'épaisseur.
5. Altimétrie des niveaux : relative (−0,95) ou NGF (48,80) ? **Réponse de l'utilisateur (2026-11-02) : la cote NGF.** RDC 48,80, R+1 51,50, R+2 54,20. Réglage du point de référence du projet dans le gabarit non vérifié.
6. Voiles et dalles marqués « structurels » ? **Réponse de l'utilisateur (2026-11-02) : oui, les deux.** Murs : argument `structural` de `Wall.Create` (`SOURCE`). Sols : `Floor.Create` n'a pas ce drapeau (`SOURCE`), réglage par paramètre après création (`EXPERTISE`, à tester).
7. Jonction voile extérieur et intérieur, de même type mais de modes différents : à interdire par Chatouf ? **Réponse de l'utilisateur (2026-11-02) : non. Chatouf laisse Revit joindre les murs ; l'utilisateur reprend les jonctions à la main en renseignant le mode constructif.** Écart avec la recommandation de Claude. Conséquence (`PROPOSITION`) : le rapport de lot signale ces jonctions comme restant à reprendre, pour respecter le critère « aucun écart non signalé ».
8. Joints de dilatation : à traiter dans le premier essai ? **Réponse de l'utilisateur (2026-11-02) : oui. Chatouf propose le tracé à partir des textes `JD` et de la géométrie, l'utilisateur confirme sur la fiche avant création.** Détection à étudier : 3 textes `JD` sur le plan du RDC, géométrie non vérifiée.
9. Pli de dalle lié à la partie à −0,65 : dans le périmètre ? **Réponse de l'utilisateur (2026-11-02) : hors essai. Chatouf modélise les deux sols arrêtés à leur limite et signale le pli, posé à la main.** La largeur du pli est demandée sur la fiche, jamais inventée.

## 9. Sources

- [Wall.Create, 2026](https://help.autodesk.com/cloudhelp/2026/ENU/Revit-API-MainReference/files/html/0ce4c555-4cee-f5fd-2e84-43cacf34ac5c.htm) · [Floor.Create, 2026](https://help.autodesk.com/cloudhelp/2026/ENU/Revit-API-MainReference/files/html/a9c74a9f-46eb-a1b7-608e-2039f06be579.htm) · [DisallowWallJoinAtEnd, 2026](https://help.autodesk.com/cloudhelp/2026/ENU/Revit-API-MainReference/files/html/e8669ee5-322c-de8e-8f53-a7884cb3bb39.htm) · [IFailuresPreprocessor, 2026](https://help.autodesk.com/cloudhelp/2026/ENU/Revit-API-MainReference/files/html/053c6262-d958-b1b6-44b7-35d0d83b5a43.htm) · [Nouveautés API 2026](https://rvtdocs.com/2026/whats-new/)
- [mcp-servers-for-revit](https://github.com/mcp-servers-for-revit/mcp-servers-for-revit) : `commandset/Services/CreateLineElementEventHandler.cs`, `CreateSurfaceElementEventHandler.cs`, `OperateElementEventHandler.cs`
- `Règles de modélisation TCE.pdf` p. 3-5 ; `Annexe 1 - Codification et Nommage.docx` ; `Gabarit.rte`
