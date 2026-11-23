# Voiles de cage à la hauteur du niveau, coupés au bord de la cage (lot 7A, tâche 10, D-074)

Tu es l'exécutant (à la place de Codex, D-071). Ne fais pas de revue toi-même. **Ne modifie ni `STATUS.md` ni `docs/decisions.md`** : Claude les tient à jour. Aucun commit, aucune installation, n'ouvre pas Revit, ne touche pas à `%LOCALAPPDATA%\ChatoufRevit`, à `%APPDATA%\Autodesk` ni à `sorties/`. Lis `CLAUDE.md` et les décisions D-063, D-069, D-070, D-072 et D-074 de `docs/decisions.md` avant de commencer.

## Constat

Une cage (ascenseur, escalier) n'a pas de dalle : ses voiles montent jusqu'au niveau haut sans décalage. Aujourd'hui, `src/lecture_plan/validation.py` garde la classe des voiles de bord d'une cage (D-070 : « la classe des voiles ne change pas »). Un voile `interieur` qui borde la cage reçoit donc le décalage haut −`dalle_superieure_m` (`FicheValidee.Lot`), comme une cloison sous dalle. Les cloisons à l'intérieur de la cage aussi. Cas réel : une cage fermée par une façade et trois voiles intérieurs, dont deux continuent au-delà de la cage le long des logements, avec deux cloisons à l'intérieur de la cage.

## À faire

**A. Validation (`validation.py`)**
- Après la confirmation des cages (proposées confirmées et déclarées à la main, `cage_manuelle`) et avant l'affectation des lots, traiter chaque voile `interieur` par rapport au **contour de chaque cage confirmée** :
  - partie de l'axe à l'intérieur du contour ou sur son bord (à une demi-épaisseur près du bord, plus une tolérance nommée et documentée) → classe `cage` ;
  - partie hors de la cage → reste `interieur` ;
  - un voile entièrement dans la cage ou sur son bord devient `cage` sans coupe.
- La coupe réutilise le mécanisme de `couper_voile` (suffixes `a`, `b`… comme pour les joints) et se combine avec les coupes de joint. Un morceau de moins de 0,30 m produit par la coupe de cage, au bout d'un voile (prolongement au-delà du bord de la cage), est **rattaché au morceau voisin** au lieu de provoquer un refus. Les autres refus de longueur restent.
- Les voiles `exterieur` et `joint` ne changent jamais de classe et ne sont pas coupés par une cage.
- `cages_finales` doit lister les morceaux enfants corrects dans `voiles` et `portions_bord` ; les voiles de cage vont dans le lot `cages`. Un voile d'essai (`essai`) ne peut pas être un voile de cage (refus actuel gardé).
- `verifier-fiche` (`verifier_fiche` et contrôles associés) accepte la fiche produite et refuse un voile `cage` hors de toute cage ou un voile `interieur` dans une cage.
- Documente la règle dans `src/lecture_plan/README.md` (deux ou trois phrases), en remplaçant la mention « la classe des voiles ne change pas » de D-070.

**B. Add-in (`Chatouf.Revit.Core`, `TraiteurLot7.cs` si nécessaire)**
- `FicheValidee.Lot("cages")` donne déjà un décalage haut 0 aux voiles `cage` et `ControleLot` attend 0 (`BIM-VOI-006`) : vérifier par un test, ne rien changer si c'est déjà le cas.
- **Calcul des sols (`ContoursSols.cs`)** : avec des voiles `cage` coupés, le résultat doit rester celui d'aujourd'hui quand le contour de la cage est le même. Les sols sont bordés au nu des voiles autour de la cage, et la cage reste une trémie (ou une découpe du contour quand elle touche la façade). Aucune extrémité libre ne doit apparaître au point de coupe entre un morceau `cage` et un morceau `interieur`. Corrige si nécessaire, sans toucher au comportement sans cage.

## Contraintes

- Aucune valeur propre au projet dans le code ni dans les tests (pas d'identifiants ni de coordonnées de la fiche réelle).
- Commentaires et messages en français, avec les accents. Style du code existant.
- Lance toi-même les tests : `python -m pytest tests -q` (ou le sous-ensemble pertinent) puis `powershell.exe -NoProfile -ExecutionPolicy Bypass -File tests/revit_addin/verifier_lot7.ps1 -SortieTests <dossier temporaire hors dépôt>` depuis Bash (code 0 attendu ; les lignes « ÉCHEC » du journal sont des cas négatifs attendus). SDK .NET dans `%LOCALAPPDATA%\Microsoft\dotnet`.

## Tests attendus

Python (`tests/test_validation.py`, sur le modèle des tests de cage manuelle D-070) :
1. Cage rectangulaire fermée par une façade et trois voiles intérieurs, dont deux continuent au-delà de la cage, et une cloison intérieure dans la cage : les voiles qui continuent sont coupés en un morceau `cage` et un morceau `interieur` ; le voile de bord entier et la cloison deviennent `cage` ; la façade reste `exterieur` ; lots corrects ; `verifier-fiche` accepte.
2. Voile intérieur dont le bout dépasse le bord de la cage de moins de 0,30 m (prolongement) : pas de refus, pas de morceau `interieur` minuscule.
3. Voile intérieur coupé à la fois par un joint et par une cage : suffixes cohérents, aucun morceau sous 0,30 m.
4. Fiche sans cage : identique à aujourd'hui.
5. `verifier-fiche` refuse une fiche modifiée à la main avec un voile `cage` hors de toute cage.

C# (`tests/revit_addin/Chatouf.Revit.Tests/Lot7Sols.cs` et tests de fiche existants) :
6. Rectangle de façades avec une cage contre la façade, bordée par des voiles coupés (`cage` + `interieur`) : même sol qu'avec les voiles entiers `interieur` listés comme bords (D-070), aucune extrémité libre, aucun signalement.
7. Les voiles du lot `cages` ont un décalage haut 0 ; les `interieur` −dalle.
8. Tous les tests existants passent.

Ne lis pas et n'affiche pas `.env`. Termine par un résumé, les modifications, les résultats de tests et les problèmes rencontrés.
