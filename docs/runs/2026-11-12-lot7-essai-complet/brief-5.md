# Brief Codex — Lot 7A, tâche 5 : réserves dues avant le lot 7 (C#)

Tu es Codex, exécuté dans le cadre du workflow : Claude a écrit ce brief et vérifiera. Aucun skill à charger. **Ne lance pas Python.** Claude exécutera les six compilations, les tests console et les tests Python.

## Objectif

Exécuter la **tâche 5** de `plan-implementation-7a-v2.md` (« Tâches 5 à 7 : inchangées »), c'est-à-dire la **tâche 4 de `plan-implementation-7a.md`** (« Réserves dues avant le lot 7 »), avec les précisions ci-dessous, qui priment. Tu pars des tâches 3 et 4, commitées (`creer_lot` pour les voiles et les sols, `ContoursSols`, `ControleLot.Manquants`, `Signalements`, `EcartsGeometrie`). Décisions : D-034, D-037, D-040, D-042, D-060 à D-063 dans `docs/decisions.md`. Aucune valeur du bâtiment A dans le code, les défauts, les tests ou le README.

## Fichiers

Modifier : `TraiteurLot4.cs`, `TraiteurLot5.cs`, `TraiteurLot7.cs`, `CatalogueLot4.cs`, `CatalogueLot5.cs`, `CatalogueLot7.cs` (Addin) ; `ControleLot.cs`, `DepotLots.cs` (Core) ; tests `Lot5.cs`, `Lot7.cs`, `Lot7Sols.cs`, `Program.cs` si besoin ; `src/revit_addin/README.md`. Rien d'autre. Ne rien commiter.

## Précisions (priment sur le plan)

1. **`DernierControle` est déjà fait** (tâche 3, D-060) : ne pas le refaire.
2. **Rejeu vérifié** (`creer_voiles`, `creer_sols`, `creer_lot`). Quand la trace existe déjà, vérifier chaque élément par `UniqueId` avant de répondre :
   - tous présents : réponse `rejeu: true`, aucune création (comme aujourd'hui pour le lot 4 ; `creer_lot` ne répond plus « Trace déjà présente ») ;
   - un ou plusieurs absents : réponse `etat: "elements_absents"` avec la liste, aucune création, trace passée à `elements_absents`.
   Écrire la décision comme fonction pure du Core (présents / absents → réponse), testée sans Revit.
3. **`annuler_lot` pour les lots de plusieurs éléments.** Aujourd'hui il exige un seul élément (`TraiteurLot4.cs`, `trace.Elements.Length != 1`). Il doit accepter les traces de `creer_lot` (états `cree`, `cree_partiel`, `elements_absents`) : refus si un élément présent est modifié (comparaison **complète** `Ecarts`, EF-14 : on ne supprime jamais un travail retouché) ou porte une face peinte ; sinon suppression des éléments présents dans une seule transaction et trace archivée (renommée, pas effacée), ce qui autorise une nouvelle création du même lot. Une trace `cree_partiel` à 0 élément s'archive sans transaction.
4. **Face peinte** (D-034) : pour chaque élément, `Document.IsPainted(id, face)` sur les faces de son solide. Dans `annuler_lot` : écart `peinture`, refus. Dans `controler_lot` : constat `DEM-PEINTURE` à `a_verifier`. Le parcours des faces est côté Revit ; la décision (liste d'écarts → refus) est testable dans le Core.
5. **Règles BIM** (D-040, réserve 3), seulement pour une trace issue d'une fiche (`Fiche` présent), absentes sinon :
   - `BIM-VOI-006` : voile `exterieur`, `joint` ou `cage` (D-060) : haut au niveau supérieur, décalage haut 0 à ± 0,01 m ;
   - `BIM-VOI-007` : voile `interieur` : décalage haut = −`dalle_superieure_m` à ± 0,01 m ;
   - `BIM-SOL-005` (nu intérieur des voiles périphériques) : contour relevé égal au contour **demandé dans la trace** (calculé par la tâche 4, pas dans la fiche) à ± 0,01 m par sommet, sans sommet en plus ni en moins ;
   - `BIM-SOL-007` (sols disjoints modélisés séparément) : aucun sol du lot ne recouvre un autre sol du lot (intérieurs disjoints).
   **Identifiants : ceux du coffre BIM** (dossier `Coffre BIM/regles/`), qui font foi ; le plan v1 numérotait autrement (`BIM-SOL-004` y désignait le nu intérieur) : ne pas le suivre sur ce point. `BIM-SOL-004` du coffre (découpage aux seuls décalages de niveau) n'est pas contrôlé ici.
   Pour connaître la classe d'un voile, `creer_lot` ajoute `classement` à chaque voile de `Demande` ; une trace sans ce champ ne reçoit pas les règles 006/007. Identifiants ajoutés dans `ControleLot.Regles` avec leur libellé.
6. **D-042** : la description MCP de `controler_lot`, de `creer_vue_controle` et de `creer_lot` commence par « Charger d'abord le skill bim-voiles ou bim-sols du coffre BIM si ce n'est pas fait. ». Les descriptions qui nomment encore `ESSAI_LOT4` ou `ESSAI_LOT5` parlent maintenant des documents autorisés par `documents_ecriture`.

## Tests (d'abord, sans Revit, valeurs synthétiques)

Rejeu : tous présents, un absent, tous absents. Annulation : décision sur une trace de trois éléments (intact, modifié, peint, absent), trace `cree_partiel` vide archivée, nouvelle création permise après archivage (dépôt temporaire). Peinture : constat `DEM-PEINTURE` à vérifier. Règles 006 et 007 (conforme, décalage faux, niveau faux, trace sans `classement`), `BIM-SOL-005` (sommet déplacé de 2 cm, sommet en plus), `BIM-SOL-007` (deux sols qui se recouvrent, deux sols qui se touchent seulement), règles absentes pour une trace du lot 4. Descriptions MCP : préfixe D-042 présent.

## Critères d'acceptation

1. Les 158 contrôles console existants et les nouveaux passent ; tests Python réussis.
2. Six compilations sans avertissement.
3. Aucune suppression d'un élément modifié ou peint ; aucune création au rejeu.

Ne lis pas et n'affiche pas `.env`. Termine par un résumé, les modifications, les résultats de tests et les problèmes rencontrés.
