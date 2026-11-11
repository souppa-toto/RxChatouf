# Correction 1 — Lot 5A : quatre constats de la revue

La revue finale du lot 5A (`revue.md`, 2026-11-11) rend `needs-attention` avec quatre constats, tous jugés exacts par Claude. Corrige ces quatre points et eux seuls. Cadre : `docs/runs/2026-11-10-lot5-controles/plan-implementation.md` (contraintes globales inchangées) et `brief-2.md`. Démarche : test d'abord, constat de l'échec, puis code. Ne commite rien, n'installe rien, ne lance pas Revit.

## 1. `BIM-VOI-003` ignore les décalages (`Chatouf.Revit.Core/ControleLot.cs`)

La règle « niveau par niveau » ne regarde que les altitudes des niveaux de contrainte. Un voile de 48,8 à 51,5 m avec un décalage haut de +3 m monte à 54,5 m et traverse deux niveaux sans être signalé.

- Calcule les altitudes **effectives** : bas = `niveau_bas_altitude_m` + `decalage_bas_m`, haut = `niveau_haut_altitude_m` + `decalage_haut_m`. Une mesure absente ou non finie est une `erreur`.
- La règle est en `erreur` si une altitude de `AltitudesNiveauxM` est strictement entre le bas et le haut effectifs (marge 0,001 m), ou si le haut effectif n'est pas supérieur au bas effectif.
- `Releve` du constat : les deux altitudes effectives.
- Tests : décalage haut +3 m entre 48,8 et 51,5 => `erreur` ; décalage haut −0,20 m (voile intérieur) => `conforme` ; décalage bas −3 m (descend sous 46,1) => `erreur` ; `decalage_bas_m` absent => `erreur`.

## 2. `DEM-CONTOUR` compare des ensembles de sommets (`ControleLot.cs`)

Deux contours ayant les mêmes sommets dans un ordre différent passent pour identiques : (0,0)-(6,0)-(6,4)-(0,4)-(2,2)-(0,0) et (0,0)-(2,2)-(6,0)-(6,4)-(0,4)-(0,0).

- Compare les **segments**. Une boucle demandée de n points fermée (premier point répété à la fin) donne n−1 segments. Une boucle relevée est une suite de paires : `RelevesLot4.Lire` y range les deux extrémités de chaque courbe, soit 2 points par segment ; un nombre impair de points relevés est une `erreur`.
- Conforme si, pour chaque boucle, le nombre de segments est le même et si chaque segment demandé a un segment relevé distinct dont les deux extrémités sont à `ToleranceM` près, dans un sens ou dans l'autre. Le point de départ et le sens de parcours de la boucle n'ont pas d'importance.
- Tests : le contre-exemple ci-dessus => `erreur` ; même contour parcouru en sens inverse => `conforme` ; même contour commencé à un autre sommet => `conforme` ; un sommet déplacé de 5 cm => `erreur` ; de 5 mm => `conforme` ; nombre impair de points relevés => `erreur`. Les tests existants du sol restent verts : adapte leurs relevés au format par paires s'ils ne l'utilisaient pas.

## 3. Hors lot : une trace périmée masque un élément (`Chatouf.Revit.Addin/TraiteurLot5.cs`)

Les éléments connus sont comparés par identifiant numérique seul. Si Revit réutilise un identifiant (document rouvert sans enregistrement), un élément dessiné à la main est caché par une ancienne trace.

- Un élément n'est exclu des hors lot que si son identifiant **et** son `UniqueId` correspondent à un élément d'une trace `cree` du document.
- Mets la décision dans le cœur pour la tester sans Revit : `public static bool ControleLot.EstConnu(long id, string uniqueId, IEnumerable<ReleveElement> elementsDesTraces)`. Tests : même identifiant et même `UniqueId` => vrai ; même identifiant, autre `UniqueId` => faux ; identifiant inconnu => faux.

## 4. Une trace malformée bloque les autres lots (`Chatouf.Revit.Core/DepotLots.cs`)

`Lister()` accepte une trace dont `elements` contient `null` ; `TraiteurLot5.Controler` plante ensuite pour tous les lots du document.

- `DepotLots.Verifier` refuse une trace dont un élément est nul, ou dont `UniqueId`, `Categorie`, `Type`, `Valeurs`, `Mesures`, `Boucles` ou `Avertissements` est nul. `Lire` continue de lever sur une telle trace ; `Lister` l'ignore.
- Test : dossier contenant une trace valide et une trace `{"id_lot":"x","etat":"cree","chemin_document":"C:\\ESSAI_LOT5.rvt","elements":[null]}` => `Lister()` renvoie une seule trace, `Lire("x")` lève.

## Fichiers

Modifier : `ControleLot.cs`, `DepotLots.cs`, `TraiteurLot5.cs`, `tests/revit_addin/Chatouf.Revit.Tests/Lot5.cs`. `poste_lot5.ps1` et `test_poste_lot5.ps1` seulement si un attendu change. Rien d'autre.

## Vérification

`tests/revit_addin/verifier_lot5.ps1 -SortieTests <dossier temporaire hors dépôt>` et `tests/revit_addin/verifier_coffre.ps1 -Coffre "C:\Users\sabin\Desktop\Toufik AI\Projet VSCODE\00 - WIP\Coffre BIM"` doivent réussir. SDK : `%LOCALAPPDATA%\Microsoft\dotnet\dotnet.exe`. Si tu ne peux pas les lancer, dis-le clairement.

Pas de sous-agent. Ne modifie ni `STATUS.md`, ni `docs/`, ni le coffre. Ne lis pas et n'affiche pas `.env`. Termine par un résumé, les modifications, les résultats de tests et les problèmes rencontrés.
