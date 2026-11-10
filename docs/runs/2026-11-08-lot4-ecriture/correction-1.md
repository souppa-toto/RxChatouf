# Correction 1 — Lot 4

Quatre corrections limitées, toutes destinées à éviter un aller-retour inutile sur le poste. Ne change rien d'autre. Ne commite rien.

## 1. Boucles du sol (`TraiteurLot4.PreparerSol`)

- **Ne dispose plus les `Line` ajoutées à une `CurveLoop`.** La référence de `CurveLoop.Append` ne dit pas que la courbe est copiée. Retire le `using` de la ligne ; garde le `Dispose` des boucles après `Floor.Create`.
- **Normalise le sens :** contour en sens antihoraire, chaque trémie en sens horaire, vu depuis Z positif. Utilise `CurveLoop.IsCounterclockwise(XYZ.BasisZ)` et `CurveLoop.Flip()`, après construction de chaque boucle et avant `BoundaryValidation`. La référence du paquet confirme ces deux membres.

## 2. Annulation refusée pour élément dépendant (`TraiteurLot4.Annuler`)

Si `doc.Delete` remonte un identifiant non autorisé, le message d'erreur doit lister, pour chaque identifiant hors lot (20 au plus), son identifiant, sa classe (`GetType().Name`) et sa catégorie. Le comportement reste un refus avec retour en arrière. Sans cela, un refus sur le poste ne dirait pas quoi autoriser. Lis la classe et la catégorie avant le retour en arrière.

## 3. Reprise d'un essai (`poste_lot4.ps1`)

Une trace existante fait répondre `rejeu` : après une correction ou une fermeture sans enregistrement, relancer les scénarios échouerait. Ajoute l'action `Reinitialiser` :

- refuse si un processus Revit est ouvert ;
- renomme `%LOCALAPPDATA%\ChatoufRevit\lots` en `lots-ancien-<horodatage>`, sans rien supprimer ; si le dossier n'existe pas, le dit et s'arrête sans erreur ;
- utilise `Verifier-Cible` pour rester dans `$DossierLocal`.

Ajoute le contrôle correspondant dans `test_poste_lot4.ps1`.

## 4. Vérification

Lance les compilations et les tests si ton environnement le permet, sinon dis-le clairement. Claude les relancera.

Ne lis pas et n'affiche pas `.env`. Termine par un résumé, les modifications, les résultats de tests et les problèmes rencontrés.
