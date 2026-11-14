# Brief Codex — Lot 7A, tâche 1 : lecture du DXF étendue (Python)

## Objectif

Exécuter la **tâche 1** du plan `docs/runs/2026-11-12-lot7-essai-complet/plan-implementation-7a.md`, et elle seule. Lis d'abord ce plan en entier : sections « Contraintes globales », « Points de revue » (cas 5), « Structure des fichiers », « Tâche 1 », « Questions tranchées » et « Relecture ». Puis lis `src/lecture_plan/README.md`, `src/lecture_plan/outil.py` et `tests/test_lecture_plan.py` : tu étends un outil existant du lot 1, tu ne le réécris pas.

Résultat attendu : `python -m lecture_plan analyser <dxf> --sortie <dossier> --etage RDC|R+1` produit une fiche brouillon `version_fiche: 2` qui, en plus des voiles, joints et doutes actuels, contient `etage`, `niveaux`, `sols` (contours au nu intérieur), des joints enrichis (`trace`, `voiles_coupes`) et `groupes_doutes`.

Ne fais **pas** les tâches 2 à 8 : pas de sous-commande `valider`, pas de C#, pas de script PowerShell, pas de `comparer_reference.py`.

## Fichiers

- Modifier : `src/lecture_plan/outil.py`, `src/lecture_plan/README.md`, `tests/test_lecture_plan.py`.
- Créer : `src/lecture_plan/sols.py`, `tests/test_sols.py`.
- Aucun autre fichier. Ne rien commiter.

## Ce que la fiche v2 contient (format exact)

- `version_fiche: 2`, `etage: "RDC"` ou `"R+1"`.
- `niveaux` : objet `{"bas": {"nom": ..., "ngf_m": ...}, "haut": {"nom": ..., "ngf_m": ...}}`. RDC : bas `RDC Archi - PH SS1` 48.80, haut `R+1 Archi - PH RDC` 51.50. R+1 : bas `R+1 Archi - PH RDC` 51.50, haut `R+2` 54.20. Ces valeurs sont des constantes du code (EF-8), jamais lues dans le DXF. Elles remplacent l'ancienne liste vide `niveaux: []`.
- `sols` : liste de `{"id": "S0001", "classement": "principal" | "zone_basse" | "a_confirmer", "contour": [[x, y], ...], "tremies": [[[x, y], ...], ...], "surface_m2": nombre, "motif": texte, "handles_sources": [...], "voiles_bord": ["V0001", ...]}`. Contour fermé implicitement (dernier point ≠ premier), sommets arrondis comme le reste de la fiche, sens trigonométrique. Aucune épaisseur, aucun type, aucun niveau dans un sol.
- `joints` : chaque joint existant gagne `"trace": [[x1, y1], [x2, y2]]` (droite du joint, prolongée d'un bord à l'autre de l'enveloppe) et `"voiles_coupes": ["V00xx", ...]` (voiles retenus dont l'axe traverse la droite à plus de 0,30 m de chaque extrémité). Si la droite ne peut pas être déduite (un seul texte `JD` sans voile parallèle voisin), `trace` est `null` et le doute existant le dit.
- `groupes_doutes` : liste de `{"motif": texte, "nombre": n, "ids": [...], "decision_possible": "ignorer" | "confirmer_voile" | "a_trancher_un_par_un"}`, triée par `nombre` décroissant puis par motif. Un groupe par motif distinct ; les motifs sont déjà des chaînes fixes dans le code, ne les reformule pas. `decision_possible` : `confirmer_voile` pour les motifs qui portent sur un voile possible (face libre, portion sans vis-à-vis, voile court, écart entre segments), `ignorer` pour les motifs d'entité écartée ou de projection, `a_trancher_un_par_un` pour les joints et les nouveaux doutes de sols. Sur la vraie fiche du RDC (177 doutes, 9 motifs), il y a donc 9 groupes, plus ceux des sols.
- La `remarque` finale ne dit plus que les sols ne sont pas traités ; elle dit que rien n'a été vérifié par un humain et que les sols `a_confirmer` ne sont pas utilisables tels quels.
- `liste_verification.csv` : une ligne par sol (`type` = `sol`, `id`, `classement`, `motif`, x1 y1 = premier sommet, `longueur` = périmètre, épaisseur vide) et une ligne par groupe (`type` = `groupe`, `id` = `G0001`…, `motif`, `confiance` = `decision_possible`). `bilan` doit continuer à fonctionner et ignorer ces lignes sans erreur.
- `verification.dxf` : ajoute un calque `SOL` avec le contour de chaque sol en polyligne fermée, et un calque `JOINT_TRACE` avec les droites des joints.

## Calcul des sols (`sols.py`)

Fonction pure `calculer_sols(voiles, joints, textes, structure, config, etage)` qui renvoie `(sols, doutes_supplementaires)`. Démarche :

1. Prendre les voiles `classement == "extérieur"`. Pour chacun, la face intérieure est l'axe décalé d'une demi-épaisseur vers l'intérieur du bâtiment. Le côté intérieur se détermine par le centre de gravité de l'ensemble des axes extérieurs, puis se vérifie localement : le côté où il y a d'autres voiles retenus (toutes classes) dans un rayon de 3 m.
2. Chaîner les faces en polygone : deux extrémités de faces se rejoignent si leur intersection prolongée est à moins de 5 cm d'un bout de chaque face (coins), ou si elles sont colinéaires à moins de 5 cm (alignement). Un trou de plus de 5 cm est une ouverture.
3. Si le chaînage par les voiles extérieurs seuls ne ferme pas, tenter de fermer par des voiles `à confirmer` qui touchent les extrémités ouvertes (à 5 cm près) et qui prolongent l'enveloppe. Tout sol fermé de cette façon est `a_confirmer`, avec dans `motif` la liste des voiles à confirmer utilisés. Un sol qui reste ouvert est `a_confirmer` avec le polygone partiel (contour non fermé, tel quel) et le motif « Enveloppe non fermée entre … et … ».
4. Découper l'enveloppe fermée en sols disjoints le long de chaque joint dont `trace` n'est pas `null`. Les morceaux sont `principal`.
5. Étage RDC seulement : chercher les textes de cote `-0.65` ou `-0,65` (MTEXT ou TEXT, n'importe quel calque) ; s'il y en a, la zone basse est la partie de l'enveloppe délimitée par les traits du calque structure qui séparent la zone contenant ces textes du reste, en suivant la même logique de chaînage à 5 cm. Si la coupure traverse l'enveloppe d'un bord à l'autre : le morceau qui contient les textes est `zone_basse`, l'autre reste `principal`. Sinon : pas de découpe, un doute « Limite de la zone à −0,65 non trouvée d'un bord à l'autre », et un sol `a_confirmer` dont le contour est le polygone partiel de la coupure. Sans aucun texte `-0.65` : rien, pas de doute.
6. Trémies : boucles fermées du calque structure (polylignes fermées, ou chaînes de lignes fermées à 5 mm) entièrement à l'intérieur d'un sol, de surface d'au moins 0,5 m², qui ne sont pas des faces de voiles retenus. Attachées au sol qui les contient. S'il n'y en a aucune, un seul doute « Aucune trémie détectée : à confirmer sur la fiche » par étage.
7. Surface par la formule du lacet, valeur absolue. Sommets consécutifs confondus (moins de 1 mm) fusionnés.

Tout est en bibliothèque standard, déterministe, sans arrondi intermédiaire autre que ceux déjà pratiqués dans `arrondir`.

## Tests (d'abord, puis le code)

Dans `tests/test_sols.py`, avec les aides `dxf`, `line`, `entity` déjà présentes dans `tests/test_lecture_plan.py` (importe-les ou déplace-les dans un module d'aide partagé sous `tests/`, sans changer leur comportement). Construis des murs 20 + 3 + 11 comme dans `test_mur_20_3_11` pour obtenir des voiles `extérieur`.

1. Rectangle de 10 × 6 m de voiles extérieurs de 0,20 m : un sol `principal`, contour intérieur 9,6 × 5,6 m, chaque sommet à ± 1 mm, `surface_m2` = 53,76 à ± 0,01, `voiles_bord` = les quatre voiles.
2. Même rectangle avec un texte `JD` au milieu et un voile `à confirmer` vertical de 0,18 m à x = 5 traversant tout : deux sols `principal` de surface égale à ± 0,01 ; le joint a une `trace` verticale et `voiles_coupes` contient les deux voiles horizontaux traversés ; le voile vertical n'y est pas.
3. Rectangle ouvert d'un côté (trois voiles extérieurs) : un sol `a_confirmer`, contour de 4 sommets non fermé, doute « Enveloppe non fermée », aucun sol `principal`.
4. Rectangle fermé par un voile `à confirmer` sur le quatrième côté : un sol `a_confirmer` fermé, `motif` nomme ce voile.
5. Boucle intérieure de 1 × 1 m sur le calque structure : une trémie sur le sol ; boucle de 0,3 × 0,3 m : aucune trémie et le doute « Aucune trémie détectée ».
6. Étage RDC, texte `-0.65` dans un coin séparé par un trait de structure d'un bord à l'autre : un sol `zone_basse` contenant le texte et un sol `principal`. Même cas avec un trait qui s'arrête à mi-chemin : un sol `principal` entier, un sol `a_confirmer` partiel et le doute de limite. Étage R+1 avec le même texte : aucune découpe, aucun doute.
7. `analyser` sans `--etage` : code de retour 2 et message clair ; `--etage RDC` : `niveaux` aux valeurs ci-dessus ; `--etage R+1` : les siennes.
8. Non-régression (dans `test_lecture_plan.py`) : tous les tests existants passent ; `fiche["voiles"]` et `fiche["joints"]` (hors les deux nouveaux champs de joint) sont inchangés en nombre et en contenu sur les DXF synthétiques existants.
9. Déterminisme : deux analyses du même DXF donnent les quatre fichiers identiques octet pour octet.
10. `groupes_doutes` : construit à partir d'une liste de doutes synthétiques de 3 motifs, nombre et ordre vérifiés.

Démarche attendue : écris les tests, lance `python -m unittest discover -s tests -v` (depuis la racine, `PYTHONPATH=src`), constate l'échec, puis implémente.

## Critères d'acceptation

1. Les 64 tests existants passent, plus les nouveaux.
2. Sur le vrai DXF du RDC (`..\Exemple plans\DXF\2026.10.30_BON-A-RDC.dxf`, lecture seule, sortie dans `sorties\lot7-fiches\rdc`) : toujours 96 voiles et 3 joints ; `groupes_doutes` a 9 groupes de doutes du lot 1 ; rapporte le nombre de sols par classement et leurs surfaces. Attendu de l'ordre de trois sols principaux (environ 163, 451 et 474 m²) et une zone basse d'environ 46 m² ; si tu n'y arrives pas, dis exactement ce que tu obtiens, ne force rien.
3. Sur le vrai DXF du R+1 (`2026.10.30_BON-A-R+1.dxf`, sortie dans `sorties\lot7-fiches\r1`) : rapporte voiles, joints, sols par classement et surfaces. Attendu de l'ordre de cinq grands sols ; les quinze petits sols (balcons) ne sont pas attendus.
4. Aucune coordonnée réelle, aucun nom de projet dans le code, les tests ou le README.
5. Bibliothèque standard seulement, aucun réseau, aucun sous-processus. `sols.py` n'importe que la bibliothèque standard et, au besoin, des fonctions géométriques de `outil.py` (sans import circulaire : `outil.py` importe `sols`, pas l'inverse, ou déplace les fonctions géométriques communes dans `sols.py`).
6. README mis à jour : nouvelle option, nouveaux champs, calques ajoutés au DXF de vérification, limites du calcul des sols.

## Environnement

Python : `python` dans le PATH (3.14). Lance Python avec `-I` quand tu exécutes sur les vrais DXF. Les dossiers `..\Exemple plans` et `sorties\lot6-reference` sont en lecture seule : n'y écris jamais. Ne lance ni Revit ni Chatouf, n'installe rien, ne commite rien, ne modifie ni `STATUS.md`, ni `docs/`, ni `src/revit_addin/`, ni `tests/revit_addin/`, ni rien hors du dépôt. Pas de sous-agent : tout doit être écrit avant ta fin de tâche.

Ne lis pas et n'affiche pas `.env`. Termine par un résumé, les modifications, les résultats de tests et les problèmes rencontrés.
