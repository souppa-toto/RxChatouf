# Correction 3 — Lot 4 (D-035)

Exception à la limite de deux corrections, autorisée par l'utilisateur. Objet unique : faire aboutir `annuler_lot` sur un sol. Ne change rien d'autre, en particulier pas la création, le relevé, ni la réserve sur la peinture (D-034). Ne commite rien.

## Constat sur le poste (`essai-poste.md`, scénario 11)

`annuler_lot` sur `lot4-sol` a répondu : « Revit supprimerait aussi des éléments dépendants hors du lot. 4102168 : classe Element, catégorie sans catégorie. » C'est le seul élément hors liste. Les deux voiles ont été annulés normalement. La garde a joué, rien n'a été supprimé.

## 1. Règle pure dans le cœur (`Chatouf.Revit.Core/ValidationLot.cs`)

Ajoute :

```csharp
public static bool DependantInterneSol(bool lotEstSol, string classeExacte, bool aCategorie, bool estType)
```

Vrai seulement si `lotEstSol`, `classeExacte == "Element"` (comparaison exacte, ordinale), `!aCategorie` et `!estType`.

## 2. `TraiteurLot4.Annuler` (`Chatouf.Revit.Addin/TraiteurLot4.cs`)

- Avant `doc.Delete`, détermine `lotEstSol` (`doc.GetElement(id) is Floor`, l'élément du lot étant unique).
- Garde, pour chaque élément collecté avant la suppression, sa description actuelle **et** sa classe exacte (`GetType().Name`), la présence d'une catégorie (`Category is not null`) et le fait d'être un `ElementType`. La description reste au format actuel.
- Après `doc.Delete`, un identifiant supprimé est admis s'il figure dans `autorises` (liste actuelle, inchangée) **ou** si ses métadonnées existent et que `ValidationLot.DependantInterneSol` est vrai. Un identifiant sans métadonnées reste refusé.
- Le comportement de refus reste identique pour tout le reste : message, liste limitée à 20, retour en arrière. Un voile n'admet aucun dépendant supplémentaire.
- Ajoute à la réponse de succès un champ `dependants_internes` : tableau des descriptions des éléments admis par la nouvelle règle, vide si aucun. Il sert à documenter ce qu'est cet élément.
- Mets à jour le commentaire qui décrit la garde.

## 3. Script de poste (`tests/revit_addin/poste/poste_lot4.ps1`)

- Scénario 11 : après un `annuler_lot` réussi, si `dependants_internes` n'est pas vide, `Noter` son contenu.
- Scénario 9, texte seul : le message avant l'appel doit dire clairement d'ouvrir la boîte **d'abord** (ou d'entrer dans le contour), de vérifier qu'elle est visible dans Revit, et d'appuyer sur Entrée dans la console **seulement ensuite**. Le message après l'appel doit dire de fermer la boîte ou de quitter le mode édition **avant** d'appuyer sur Entrée. Ne change pas la logique du scénario.

Mets à jour `test_poste_lot4.ps1` si ses contrôles portent sur ces textes, et le README seulement s'il décrit cette garde.

## 4. Tests (`tests/revit_addin/Chatouf.Revit.Tests/Lot4.cs`)

`ValidationLot.DependantInterneSol` :

| lotEstSol | classe | catégorie | type | attendu |
|---|---|---|---|---|
| true | `Element` | non | non | vrai |
| false | `Element` | non | non | faux |
| true | `Element` | oui | non | faux |
| true | `Element` | non | oui | faux |
| true | `FamilyInstance` | non | non | faux |
| true | `element` | non | non | faux |

## 5. Vérification

Lance `tests/revit_addin/verifier_lot4.ps1` si ton environnement le permet, sinon dis-le clairement. Claude le relancera. N'ajoute aucun dossier temporaire sous `tests/revit_addin/`.

Ne lis pas et n'affiche pas `.env`. Termine par un résumé, les modifications, les résultats de tests et les problèmes rencontrés.
