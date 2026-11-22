# Joints de dilatation : la ligne du joint coupe le sol (lot 7A, tâche 10, D-072)

Tu es l'exécutant (à la place de Codex, D-071). Ne fais pas de revue toi-même. **Ne modifie ni `STATUS.md` ni `docs/decisions.md`** : Claude les tient à jour. Aucun commit, aucune installation, n'ouvre pas Revit, ne touche pas à `%LOCALAPPDATA%\ChatoufRevit` ni à `%APPDATA%\Autodesk`. Lis `CLAUDE.md` et la décision D-072 de `docs/decisions.md` avant de commencer.

## Constat (fiche réelle, hors Revit)

Un joint de dilatation coupe le bâtiment d'une façade à l'autre. Le plan le dessine par des voiles alignés, déclarés `joint` dans le CSV de décisions, **qui peuvent être interrompus par une ouverture**. Cas réel : deux voiles de joint alignés à 0,19 m près en travers, séparés de 1,5 m dans l'axe (une ouverture que traverse un voile intérieur perpendiculaire). Aujourd'hui :

1. `src/lecture_plan/validation.py`, `joints_confirmes` : `voisins_joint` ne réunit que des voiles parallèles **qui se recouvrent** (paires côte à côte). Deux voiles alignés bout à bout forment deux joints séparés.
2. `tracer_joint` (`src/lecture_plan/sols.py`) : le tracé suit l'axe médian du groupe. Quand les voiles du groupe sont décalés en travers, le bout du tracé peut passer juste à côté de l'about du voile de façade qui le termine (un coin de redent) : le tracé n'est pas borné et la validation refuse (« Tracé du joint non borné à 30 m »). Un tracé qui coupe un voile tout près de son bout donne aussi un refus (« voile de moins de 0,30 m après coupe »).
3. `src/revit_addin/Chatouf.Revit.Core/ContoursSols.cs` : seuls les voiles séparent les sols. Une ouverture sur la ligne du joint laisse le sol d'un seul tenant, et le bout de voile de joint dans l'ouverture sort en extrémité libre.

## À faire

**A. Validation (`validation.py`, `sols.py` si nécessaire)**
- Réunir dans un même joint les voiles `joint` **alignés** : parallèles à 2° près (`paralleles_joint`), écart en travers au plus égal à la plus grande épaisseur des deux, et écart dans l'axe borné par un seuil nommé (proposition : 3,0 m), documenté. Le regroupement côte à côte actuel reste valable.
- Le tracé du joint est borné à chaque bout par le premier voile non parallèle rencontré. Un bout qui passe à moins d'une demi-épaisseur de ce voile (prolongement de son axe au-delà de son about, coin de redent) est **raccordé** : le voile borne le tracé sans être coupé. Garde le refus quand rien ne borne le tracé.
- Les voiles traversés à l'intérieur du tracé restent coupés (`voiles_coupes`). Un voile seulement touché au bout du tracé ne l'est pas. Le refus des morceaux de moins de 0,30 m reste, mais il ne doit pas viser un voile terminal raccordé.
- `verifier_joints` et `verifier-fiche` acceptent la fiche produite. Si tu ajoutes un champ au joint (par exemple les voiles terminaux), mets à jour le contrôle et `FicheValidee.cs`.

**B. Calcul des sols (`ContoursSols.cs`, `FicheValidee.cs`, appel dans `TraiteurLot7.cs`)**
- Nouveau paramètre facultatif de `Calculer` : les joints de la fiche (identifiant, tracé, épaisseur = la plus grande épaisseur des voiles du joint). `FicheValidee` expose une méthode qui les lit (sur le modèle de `CagesPourSol`), et `TraiteurLot7` la passe au calcul.
- La ligne du joint sépare les sols comme un voile de joint de cette épaisseur, **sur toute la longueur du tracé**, ouvertures comprises : bord au nu de chaque côté de la bande, jamais fusionnée (D-069 ne fusionne qu'à travers les voiles `interieur`). Les parties déjà couvertes par des voiles de joint ne doivent pas créer de doublon ni de face parasite (une face plus étroite que 0,50 m est déjà écartée sans signal).
- Le bout d'un voile de joint qui aboutit dans l'ouverture n'est plus une extrémité libre, puisque la ligne du joint le prolonge.
- Sans joints passés au calcul : comportement inchangé (tous les tests existants passent).
- Le lot `joints` de l'add-in ne crée que les voiles ; la ligne du joint ne crée aucun élément Revit.

## Contraintes

- Aucune valeur propre au projet dans le code ni dans les tests : pas d'identifiants ni de coordonnées de la fiche réelle.
- Commentaires et messages en français, avec les accents. Style du code existant.
- Mets à jour `src/lecture_plan/README.md` (joints confirmés) et `src/revit_addin/README.md` (sols), en deux ou trois phrases chacun.
- Lance toi-même les tests : `powershell.exe -NoProfile -ExecutionPolicy Bypass -File tests/revit_addin/verifier_lot7.ps1 -SortieTests <dossier temporaire hors dépôt>` depuis Bash (code 0 attendu ; les lignes « ECHEC » du journal sont des cas négatifs attendus). SDK .NET dans `%LOCALAPPDATA%\Microsoft\dotnet`.

## Tests attendus

Python (`tests/test_validation.py`, sur le modèle des tests de joints existants) :
1. Deux voiles `joint` alignés, décalés en travers de moins d'une épaisseur, séparés de 1,5 m dans l'axe par une ouverture qu'un voile intérieur perpendiculaire traverse : un seul joint, tracé d'une façade à l'autre, voile intérieur coupé une fois, fiche acceptée par `verifier-fiche`.
2. Bout du tracé à moins d'une demi-épaisseur de l'about d'une façade (coin de redent) : raccordé, la façade n'est pas coupée.
3. Refus gardés : tracé non borné ; deux voiles alignés séparés de plus que le seuil donnent deux joints distincts.

C# (`tests/revit_addin/Chatouf.Revit.Tests/Lot7Sols.cs`) :
4. Rectangle fermé par des façades, coupé par une ligne de joint faite de deux voiles `joint` séparés par une ouverture : **deux sols**, aires exactes (bande de l'épaisseur du joint retirée), aucune extrémité libre, aucun signalement.
5. Le même cas sans joints passés au calcul : un seul sol (comportement actuel).
6. Une ligne de joint qui suit exactement un voile de joint sur toute sa longueur : même résultat qu'avant (pas de doublon).
7. Tous les tests existants passent.

Ne lis pas et n'affiche pas `.env`. Termine par un résumé, les modifications, les résultats de tests et les problèmes rencontrés.
