# Mesure d'exactitude : un voile continu retrouve les murs découpés de la référence (lot 7A, tâche 10, D-073)

Tu es l'exécutant (à la place de Codex, D-071). Ne fais pas de revue toi-même. **Ne modifie ni `STATUS.md` ni `docs/decisions.md`** : Claude les tient à jour. Aucun commit, aucune installation, n'ouvre pas Revit, ne touche pas à `%LOCALAPPDATA%\ChatoufRevit`, à `%APPDATA%\Autodesk` ni à `sorties/`. Lis `CLAUDE.md` et les décisions D-066, D-067 et D-073 de `docs/decisions.md` avant de commencer.

## Constat (mesure réelle S5, hors dépôt)

`tests/comparer_reference.py` compare une maquette d'essai à une maquette de référence. Dans `chercher_mur`, un mur de l'essai qui déborde de l'étendue du mur de référence (extrémité au-delà de la tolérance) est écarté des deux formes (`meme_forme`, `deux_murs`), règle de D-067. Conséquence : là où la référence découpe un tracé en plusieurs murs bout à bout, notre voile continu, de même axe, même épaisseur et mêmes niveaux, ne retrouve **aucun** des morceaux. 42 des 69 murs manquants sont dans ce cas.

## À faire

1. Dans `chercher_mur`, après les deux formes existantes (inchangées et prioritaires), ajouter une troisième forme **`voile_continu`** : la référence est retrouvée quand les murs de l'essai **colinéaires** (mêmes niveaux et décalages, `memes_niveaux`, même épaisseur à la tolérance près, extrémités à moins de `TOLERANCE_M` de l'axe de la référence, parallèles), **débordants compris**, couvrent l'axe de la référence selon `couvre` (couverture ≥ `COUVERTURE_MIN`, bouts à la tolérance près). Les identifiants retenus sont ceux de `sans_superpositions` sur ces murs.
2. Un même mur de l'essai peut retrouver plusieurs références par cette forme (pas de consommation exclusive). Il n'est ni inventé ni doublon.
3. Les doublons : un mur colinéaire redondant (entièrement couvert par les autres) reste un doublon, comme aujourd'hui.
4. **Excédents** : ajouter au rapport une liste `excedents`, une entrée par mur de l'essai utilisé au moins une fois en forme `voile_continu` : identifiant, longueur du mur, longueur qu'**aucun** mur de la référence colinéaire (même règle de colinéarité, toutes références comptées, illisibles exclues) ne couvre, arrondie au mm. Ne lister que les excédents supérieurs à `TOLERANCE_M`. Cette liste n'entre pas dans le taux ; elle signale un voile posé à travers une baie de la référence.
5. Mettre à jour la docstring du module, le texte d'aide si besoin et la section du comparateur dans `src/revit_addin/README.md` (deux ou trois phrases). `poste_lot7.ps1` n'a pas à changer sauf s'il lit les formes.

## Contraintes

- Aucune valeur propre au projet dans le code ni dans les tests.
- Commentaires et messages en français, avec les accents. Style du code existant.
- Ne pas changer `TOLERANCE_M`, `COUVERTURE_MIN`, le calage, ni les sols.
- Lance toi-même les tests : `python -m pytest tests/test_comparer_reference.py -q` puis `powershell.exe -NoProfile -ExecutionPolicy Bypass -File tests/revit_addin/verifier_lot7.ps1 -SortieTests <dossier temporaire hors dépôt>` depuis Bash (code 0 attendu ; les lignes « ÉCHEC » du journal sont des cas négatifs attendus). SDK .NET dans `%LOCALAPPDATA%\Microsoft\dotnet`.

## Tests attendus (`tests/test_comparer_reference.py`)

1. Une référence de trois murs bout à bout (3 × 4 m, même axe) et un voile d'essai de 12 m : 3/3 retrouvés en `voile_continu`, aucun inventé, aucun doublon, `excedents` vide.
2. Même référence avec un trou de 1,5 m entre deux murs (baie), voile d'essai de 13,5 m continu : 3/3 retrouvés, `excedents` contient le voile avec 1,5 m.
3. Voile d'essai décalé de 2 cm en travers, ou d'épaisseur différente, ou de décalage haut différent : rien retrouvé (refus gardés).
4. Voile qui couvre seulement 90 % d'une référence : non retrouvé.
5. Les cas existants `meme_forme` et `deux_murs` gardent leur forme (priorité) ; tous les tests existants passent, y compris `test_deux_murs_ignore_le_mur_debordant` et ceux de D-067 (adapter un test seulement si la règle D-073 change explicitement son résultat, et le dire).

Ne lis pas et n'affiche pas `.env`. Termine par un résumé, les modifications, les résultats de tests et les problèmes rencontrés.
