# Brief — Lot 7A, tâche 6 : types `AI_` et `promouvoir_types` (C#)

Exécution par Claude (D-064, Codex indisponible jusqu'au 2026-11-18) ; ce brief sert de référence à la revue Codex. Source : tâche 5 de `plan-implementation-7a.md` (numérotée 6 dans le plan v2). Décisions : D-013, D-017 (A2), D-048, EF-7, EF-14, EF-15.

## Objectif

1. **Création dans un type de travail.** `creer_lot` crée chaque élément dans le type `AI_<type de la fiche>`. Si ce type n'existe pas, il est dupliqué du type de la fiche (`ElementType.Duplicate`) dans une transaction du groupe du lot, avant les éléments ; refus si le type de la fiche manque (EF-7). Un type `AI_` déjà présent doit être de même nature et de même épaisseur de structure que le type source, sinon refus. Le préfixe s'ajoute au nom de la fiche, quel qu'il soit (pas d'hypothèse `EC_`, Chatouf générique). Un type de fiche commençant déjà par `AI_` est refusé. La trace note `types_ai`.
2. **Équivalence au contrôle.** `DEM-TYPE` juge conforme `X` et `AI_X` pour une demande `X` (D-048).
3. **`promouvoir_types {fiche, empreinte, motif_ecarts_acceptes?}`** (écriture, destructif) : traces de la fiche (même nom, même empreinte, même document), toutes `cree` ou `cree_partiel`, sinon refus. Relance `controler_lot` sur chaque lot et écrit son `DernierControle` (D-017 A2). Refus s'il reste une `erreur` sans motif (motif de 1 à 500 caractères, sans caractère de contrôle). Sinon, une transaction : chaque élément présent au type `AI_X` passe au type `X` ; un élément déjà en `X` est compté ; un élément d'un autre type est signalé et laissé tel quel (EF-14). Les types `AI_` de la trace sans plus aucune occurrence sont supprimés. Après validation : relevés des éléments promus repris dans la trace (sinon le changement de type bloquerait les sols et l'annulation), `promotion {date, motif, signales}` écrit dans chaque trace (EF-15).

## Fichiers

Core : `TypesAi.cs` (créé : nom, équivalence, classement, décision, trace promue), `DepotLots.cs` (`TypesAi`, `Promotion` dans `TraceLot`), `ControleLot.cs` (équivalence), `Outils.cs` (aiguillage). Addin : `TraiteurLot7.cs`, `CatalogueLot7.cs`. Tests : `Lot7.cs`. README.

## Tests (Core, sans Revit)

Nom `AI_` (refus de `AI_X` et du vide) ; équivalence et classement (`AI_X`, `X`, `AI_AI_X`, autre) ; décision (erreur sans motif : refus ; avec motif : acceptée et motif conservé ; sans erreur : acceptée ; motif vide ou trop long) ; `ControleLot` juge conforme `AI_EC_VOILE_BA_20` demandé en `EC_VOILE_BA_20`, et en erreur un autre type ; trace promue (relevés remplacés par `UniqueId`, `IdFiche` conservé, autres inchangés, promotion écrite) ; sérialisation d'une trace avec `types_ai` et `promotion`, relecture d'une ancienne trace ; aiguillage de `promouvoir_types`.

## Critères d'acceptation

Six compilations sans avertissement ; contrôles console existants et nouveaux réussis ; tests Python réussis ; `verifier_coffre.ps1` sans écart. Aucun type supprimé s'il a encore une occurrence ; aucun élément au type inattendu modifié.
