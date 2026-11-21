# Correction 1 des sols (tâche 10) : côtés minuscules dans le contour

Tu es l'exécutant. Ne lance pas `/codex-workflow`, ne fais pas de revue toi-même. **Ne modifie ni `STATUS.md` ni `docs/decisions.md`** : Claude les tient à jour.

## Constat de Claude (vérifié sur la fiche réelle, hors Revit, avec la DLL Core compilée)

Ta correction ferme le réseau : 0 extrémité libre et 2 sols. Le grand sol (1 125,67 m²) reprend le contour dessiné par l'utilisateur, sommet par sommet, à l'encoche près (point de fiche, hors code). Mais ce contour a **53 sommets, dont 20 alignés**, et **2 côtés de moins de 1 mm** (le plus court mesure 0,039 mm). Exemple, sur une façade droite :

```
(23,5578 ; 42,5896) (23,5578 ; 42,5897) (24,1670 ; 41,7591) (24,1671 ; 41,7592) (24,6306 ; 41,1274)
```

Cause probable : les cloisons intérieures coupent maintenant les bords de façade aux jonctions en T. Le décalage au nu intérieur de morceaux alignés, d'épaisseurs très proches (0,200389 et 0,2 m) ou égales, produit des sommets doublés ou alignés. Le petit sol (48,08 m²) a aussi gagné 3 sommets alignés (8 points au lieu de 5). L'adaptateur refuse tout segment plus court que `ShortCurveTolerance` (`TraiteurLot4.cs` ligne 164, environ 0,8 mm) : **en l'état, la création du sol échouerait dans Revit.**

## À faire

Dans `ContoursSols.cs`, nettoie chaque contour de sol et de trémie avant de le renvoyer, sans changer sa forme au-delà d'une tolérance fixe et documentée :
1. Fusionne les sommets consécutifs distants de moins de **5 mm** (garde un seul point).
2. Retire les sommets alignés : écart du sommet à la droite de ses deux voisins inférieur à **1 mm**.
3. Garde la fermeture explicite, l'orientation et une aire recalculée après nettoyage (`Surface` cohérente avec le contour renvoyé). `VoilesBord` est inchangé.
4. Les deux tolérances sont des constantes nommées, commentées, sans valeur propre au projet.

Ne touche pas à la logique de fusion ni au prolongement de la passe précédente, sauf si la cause est ailleurs. Dans ce cas, explique-la.

## Tests à ajouter dans `Lot7Sols.cs`

- Une façade droite coupée par deux cloisons `interieur` en T, faite de deux voiles alignés d'épaisseurs 0,2004 et 0,2000 m. Attendu : aucun côté de moins de 5 mm, aucun sommet aligné, rectangle à 4 sommets (5 points avec la fermeture), aire exacte à 1e-3 près.
- Un rectangle simple garde exactement ses 4 sommets (non-régression).
- Tous les tests existants passent.

Aucun commit, aucune installation, n'ouvre pas Revit. Ne lis pas et n'affiche pas `.env`. Termine par un résumé, les modifications, les résultats de tests et les problèmes rencontrés.
