# Lecteur DXF : un voile qui rencontre un autre voile va jusqu'à son axe (lot 7A, tâche 10, D-075)

Tu es l'exécutant (à la place de Codex, D-071). Ne fais pas de revue toi-même. **Ne modifie ni `STATUS.md` ni `docs/decisions.md`** : Claude les tient à jour. Aucun commit, aucune installation, n'ouvre pas Revit, ne touche pas à `%LOCALAPPDATA%\ChatoufRevit`, à `%APPDATA%\Autodesk` ni à `sorties/`. Lis `CLAUDE.md` et les décisions D-065, D-068, D-069, D-070, D-072, D-074 et D-075 de `docs/decisions.md` avant de commencer.

## Constat

Le lecteur (`src/lecture_plan/outil.py`, fonction `geometrie`) construit l'axe d'un voile entre ses deux faces dessinées. Quand le voile rencontre un voile non parallèle (raccord en T ou en angle), ses faces s'arrêtent au nu de l'autre voile : l'axe s'arrête donc à une demi-épaisseur de l'axe rencontré. La maquette de référence, comme Revit, raccorde les voiles **d'axe à axe**. Sur une fiche réelle, 64 extrémités sont au nu d'un voile non parallèle et 56 sont déjà à son axe (retours de décrochement, D-068). Revit ne prolonge de lui-même qu'une partie des 64.

## À faire

**A. Lecteur (`outil.py`)**
- Ajouter une passe finale, une fois tous les voiles construits (fusions, fragments, retours de décrochement compris) et avant le classement, les cages, les doutes et les sorties. Pour chaque extrémité de voile, chercher un voile **non parallèle** (même tolérance d'angle que le reste du lecteur) qui remplit toutes ces conditions :
  - l'extrémité est à une demi-épaisseur de l'axe de ce voile (à `tolerance_superposition` près) ;
  - la projection de l'extrémité tombe dans l'étendue de ce voile, élargie de la demi-épaisseur du voile prolongé ;
  - le prolongement, mesuré le long de l'axe du voile prolongé, ne dépasse pas la demi-épaisseur de l'autre voile divisée par le sinus de l'angle, plus la tolérance (cas oblique) ;
  - le segment ajouté ne traverse l'axe d'aucun autre voile.
- Prolonger alors cette extrémité sur son propre axe jusqu'au croisement avec l'axe de l'autre voile, et mettre à jour `longueur`.
- **Angle mutuel** : si deux voiles s'arrêtent chacun au nu de l'autre, les deux vont au croisement de leurs axes. Le résultat ne doit pas dépendre de l'ordre de traitement.
- Si une même extrémité a plusieurs candidats (deux voiles possibles), ne rien prolonger et ajouter un doute « à vérifier » qui nomme les voiles en cause.
- Les extrémités libres, ou déjà sur l'axe d'un autre voile, restent inchangées. Un voile n'est jamais raccourci.
- Le motif du voile prolongé mentionne le raccord (une phrase courte, en français).
- Vérifie que `verification_dxf`, `liste_csv` et le brouillon de fiche reprennent les axes prolongés. Les contrôles qui comparent les axes aux faces dessinées doivent accepter un axe qui entre dans l'épaisseur d'un voile rencontré.

**B. Validation (`validation.py`)**
- Coupe aux joints (D-072) et coupe aux cages (D-074) : avec des axes prolongés d'une demi-épaisseur, les coupes et les rattachements de morceaux de moins de 0,30 m doivent donner les mêmes classes, sans nouveau refus. Corrige si nécessaire. `verifier-fiche` doit accepter une fiche produite avec la nouvelle règle.

**C. Add-in (`Chatouf.Revit.Core`)**
- `ContoursSols` : les sols calculés avec des voiles raccordés d'axe à axe doivent être les mêmes qu'avec des voiles qui s'arrêtent au nu (contour au nu intérieur, aucune extrémité libre, aucun signalement). Vérifie par des tests. Corrige seulement si nécessaire, sans changer le comportement des autres cas.
- `ControleLot` (garde EF-11, `RaccordVoile`) : un voile créé d'emblée d'axe à axe ne doit produire aucune erreur de position. Vérifie par un test.

**D. Documentation** : dans `src/lecture_plan/README.md`, deux ou trois phrases sur la règle. Mets à jour la limite connue de D-068 si elle n'a plus lieu d'être.

## Contraintes

- Aucune valeur propre au projet dans le code ni dans les tests (pas d'identifiants ni de coordonnées de la fiche réelle). Tolérances nommées et documentées ; réutiliser les réglages existants.
- Commentaires et messages en français, avec les accents. Style du code existant.
- Lance toi-même les tests : `python -m pytest tests -q`, puis `powershell.exe -NoProfile -ExecutionPolicy Bypass -File tests/revit_addin/verifier_lot7.ps1 -SortieTests <dossier temporaire hors dépôt>` depuis Bash. Code 0 attendu ; les lignes « ÉCHEC » du journal sont des cas négatifs attendus. SDK .NET dans `%LOCALAPPDATA%\Microsoft\dotnet`.

## Tests attendus

Python (`tests/`, sur le modèle des tests existants du lecteur) :
1. Raccord en T : un voile dessiné qui s'arrête au nu d'un voile perpendiculaire est prolongé jusqu'à son axe ; l'autre voile ne bouge pas.
2. Angle mutuel : deux voiles qui s'arrêtent chacun au nu de l'autre vont au même point, le croisement de leurs axes, quel que soit l'ordre des entités du DXF.
3. Raccord oblique (par exemple 60°) : prolongement jusqu'au croisement des axes.
4. Extrémité libre (aucun voile à une demi-épaisseur) et extrémité déjà à l'axe : inchangées.
5. Extrémité en face d'une ouverture du voile rencontré (projection hors de son étendue) : inchangée.
6. Deux candidats pour une même extrémité : pas de prolongement, un doute.
7. Coupe de joint et coupe de cage sur des voiles prolongés : mêmes classes, aucun morceau sous 0,30 m, `verifier-fiche` accepte.
8. Tous les tests existants passent. N'adapte que les attentes de coordonnées que la règle change, et dis lesquelles.

C# (`tests/revit_addin/Chatouf.Revit.Tests/`) :
9. Rectangle de façades raccordées d'axe à axe, avec un voile intérieur en T : même sol qu'avec des voiles au nu, aucune extrémité libre, aucun signalement.
10. Garde EF-11 : voile créé d'axe à axe et relu identique, aucune erreur de position.
11. Tous les tests existants passent.

Ne lis pas et n'affiche pas `.env`. Termine par un résumé, les modifications, les résultats des tests, les attentes de tests modifiées et les problèmes rencontrés.
