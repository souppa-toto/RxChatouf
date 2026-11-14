# Lecture du plan — lots 1 et 7A (tâche 1)

Outil Python 3.10+, bibliothèque standard uniquement, sans réseau, sous-processus,
installation ni IA à l'exécution. Il produit un brouillon à contrôler manuellement.
Aucun type final ni niveau n'est déduit. Le calcul des sols est retiré du lecteur DXF.

Depuis la racine, avec `PYTHONPATH=src` :

```text
python -m lecture_plan analyser <fichier.dxf> --sortie <dossier> --config <projet.json> [--etage <etiquette>]
python -m lecture_plan bilan <liste_verification.csv>
python -m unittest discover -s tests -v
```

PowerShell : définir d'abord `$env:PYTHONPATH='src'`. Le dossier de sortie doit
être extérieur au dossier source et à ses sous-dossiers. Les quatre fichiers
existants de sortie sont remplacés par génération ; les liens sont refusés. Conserver la liste
remplie ailleurs avant de relancer une analyse.

Ne pas lancer deux analyses simultanées vers le même dossier de sortie : aucun verrou ne les protège.

Configuration JSON obligatoire : renseigner les deux clés de calques, sans défaut.
Les noms ci-dessous sont fictifs ; les autres réglages sont facultatifs :

```json
{
  "calque_structure": "DEMO_STRUCTURE",
  "calques_complementaires": ["DEMO_ISOLANT", "DEMO_CLOISONS"],
  "epaisseurs": [0.16, 0.18, 0.20],
  "tolerance_epaisseur": 0.008,
  "tolerance_parallelisme_deg": 0.2,
  "tolerance_superposition": 0.012,
  "tolerance_fusion": 0.005,
  "recouvrement_minimal": 0.30,
  "longueur_minimale_segment": 0.30,
  "longueur_max_baie": 3.50,
  "aire_min_cage": 2,
  "aire_max_cage": 30,
  "ouverture_max_cage": 1.30,
  "motifs_texte_cage": ["ASC", "ESC", "ESCALIER", "ASCENSEUR"],
  "motifs_bloc_cage": ["ASC", "ESC", "ESCALIER", "ASCENSEUR"]
}
```

La clé facultative `zone_utile` donne `[xmin, xmax, ymin, ymax]` en mètres ;
par défaut, la plage technique couvre ± un milliard de mètres sur chaque axe.
Le projet peut fournir une fenêtre plus restreinte. Aucune conversion d'unité
n'est effectuée. Une unité explicite différente du mètre bloque et ne produit
aucun voile. En l'absence d'unité, au moins un appariement admissible est requis.
Avec la tolérance par défaut de 8 mm, les écarts de 15 et 17 cm sont refusés
et créent un doute. Aucune épaisseur ne fait l'objet d'une exception codée en dur :
modifier la liste ou la tolérance peut donc rendre ces écarts admissibles.
La tolérance angulaire est exprimée en degrés, strictement entre 0 et 90.
Les tolérances de superposition (12 mm) et de fusion (5 mm) sont exprimées
en mètres et doivent être strictement positives.

Le lecteur traite les lignes, les portions droites des polylignes légères,
les textes et les insertions imbriquées (base, échelles, rotation et héritage du
calque 0). Courbes et types inconnus sont comptés. Renflements, insertions
cycliques/manquantes, réseaux INSERT et orientations d'extrusion non planes
sont écartés et comptés, avec un doute pour la structure dans la zone utile.
Les normales à moins de 0,001 de +Z sont ramenées à +Z. Celles proches de −Z
appliquent la transformation OCS (X inversé) aux polylignes, courbes, textes et
insertions ; les LINE restent en WCS. Les autres normales sont écartées et
comptées. Les textes JD sont néanmoins extraits avant cette exclusion.
Les valeurs des codes 1 et 3 de TEXT et MTEXT conservent leurs espaces,
notamment lors de la concaténation des fragments d'un MTEXT.
Les écarts Z inférieurs à 1 mm sont comptés sans doute ; au-delà, les entités
de structure dans la zone utile sont regroupées dans un doute par valeur Z,
avec leur nombre. Aucune coordonnée XY n'est modifiée pour corriger Z.
Les anomalies des autres calques et des géométries hors zone alimentent des
compteurs ; les doutes individuels concernent la structure dans la zone utile
et les repères JD, en plus des blocages globaux.

Les poignées DXF restent dans `handles_sources` ; `sources` précise aussi
l'indice du segment et la chaîne des insertions, notamment pour les polylignes.

L'appariement retient les faces voisines les plus proches, avec un écart angulaire
maximal de 0,2° par défaut. L'écart entre faces est mesuré dans le repère du
segment le plus long aux deux extrémités du recouvrement : les deux mesures
doivent être admises. L'épaisseur est leur moyenne ; l'axe relie les milieux
entre faces à ces extrémités. Une face déjà utilisée reste disponible sur ses
portions libres d'au moins `recouvrement_minimal`. Une face intermédiaire ne
rejette que la portion traversée, avec un doute localisé. Le doute « plusieurs
vis-à-vis » concerne une concurrence sur la même portion à des épaisseurs
admises différentes, pas une portion déjà attribuée à la même épaisseur.

Deux sources presque parallèles à moins de `tolerance_superposition` aux deux
extrémités du recouvrement désignent la même face physique sur cette portion.
Leurs occupations sont partagées ; leurs handles et leurs sources sont conservés.
Les candidats d'une même paire physique sont consolidés avant d'appliquer
`recouvrement_minimal`, sans combler les ouvertures. À qualité égale, la source
couvrant la plus longue portion est prioritaire. Un découpage dû aux copies ne
réapplique pas le seuil à chaque fragment et ne dégrade pas sa confiance.
Un contact de bout ou un recouvrement de moins de 1 cm ne crée ni candidat,
ni lien de consolidation, ni doute de reliquat. Les voiles déjà retenus qui se
touchent peuvent néanmoins fusionner. Après fusion, chaque voile publié mesure
au moins `recouvrement_minimal`. Un fragment restant sous ce seuil conserve sa
provenance sur le voile compatible qu'il recouvre ou prolonge à 1 cm près ; il
ne produit aucun voile autonome et sa portion écartée n'est pas comptée couverte.
Une copie ne peut former un voile avec son original ni constituer une face
intermédiaire de sa paire. Sur une paire physique dupliquée, les sources dont
les mesures aux extrémités sont les plus proches de l'épaisseur admise sont
prioritaires. Les relations de superposition sont directes : elles ne rapprochent
pas par transitivité des faces distantes de plus de la tolérance. Les extrémités
de copies distantes de moins de cette tolérance sont considérées comme communes
pour éviter des prolongements dus seulement à la projection oblique.

Après sélection, une face libre dont le seul vis-à-vis admis est déjà occupé
produit le doute « Face libre dont le vis-à-vis est déjà utilisé : mur double ou
mur plus épais possible, à confirmer. ». Le voile concerné passe en confiance
faible ; aucun second voile n'est créé sur la face occupée. Sur cette portion,
ce doute remplace « sans vis-à-vis » et « écart non admis ».

Un reliquat réellement libre mais inférieur à `recouvrement_minimal` ne crée
aucun voile. Une perte de moins de 1 cm n'entraîne ni doute ni déclassement.
À partir de 1 cm de vraies faces en vis-à-vis, si la perte concerne un voile
retenu ou son prolongement, seul le voile compatible le plus proche passe
en confiance faible et un doute « Reliquat de voile inférieur au recouvrement
minimal : portion non retenue. » localise la perte. Ce doute n'est jamais filtré
par la règle des doutes courts, y compris après une ouverture.

La fusion recherche les raccords jusqu'à stabilisation. Elle utilise aussi la
tolérance angulaire et garde une épaisseur mesurée identique (à 1 micromètre
près), sauf entre fragments du même groupe consolidé : la mesure de la source
de meilleure qualité est alors conservée. Sur des axes qui se recouvrent, l'écart latéral
aux extrémités du recouvrement est limité à 1 cm ; sur des axes successifs,
la distance entre leurs extrémités doit être au plus de 1 cm. Les extrémités
extrêmes sont conservées pour l'axe fusionné. Toutes les extrémités des portions
d'origine, y compris celles des fusions précédentes, doivent rester à moins de
`tolerance_fusion` du nouvel axe. Sinon, les voiles restent séparés. Cet historique
reste interne et n'ajoute aucun champ aux voiles du JSON. Cette première fusion
ne franchit pas les ouvertures de plus de 1 cm, y compris entre deux vis-à-vis
d'une face longue. Une seconde étape propose les baies, décrite plus bas.
L'isolant doit recouvrir la portion effective du voile ; les
calques complémentaires dont le nom contient « isol » servent d'indice.
Sans indice extérieur suffisant, le classement reste « à confirmer ».
La confiance est indépendante de ce classement : elle est forte avec au moins
80 % de recouvrement du segment le plus court, une épaisseur à 2 mm d'une
valeur admise, aucune ambiguïté d'appariement et une orientation dominante.
Les directions sont comparées modulo 180°, à moins de 1° ; une direction
dominante représente au moins 5 % de la longueur de structure dans la zone.
Une direction oblique peut donc être de confiance forte. Une épaisseur dans
la tolérance de 8 mm mais éloignée de plus de 2 mm reste de confiance faible
et génère un doute.

Les doutes sont regroupés par portion physique et motif, avec `portion` (les deux
extrémités), tous les handles et `sources`, y compris ceux des copies superposées.
Les portions couvertes et celles expliquées par le motif extérieur 20 + 3 + 11
sont retirées de « sans vis-à-vis », « écart non admis » et « face intermédiaire ».
Pour les deux derniers motifs seulement, les restes de moins de
`recouvrement_minimal` sont comptés au lieu d'être publiés individuellement.
Les compteurs `Doute court non publié : <motif>` figurent dans `evenements_comptes`.
`longueur_doutes_courts_non_publies` et sa variante suffixée `_par_motif` donnent
leurs longueurs en mètres ; une portion signalée pour deux motifs contribue à
chacun. Aucun plafond arbitraire n'est appliqué au nombre de doutes.
Les doutes « voile potentiel très court » sont retirés si leur position est sur
un voile retenu, puis regroupés à 2 cm près en conservant leurs sources.
Les vrais segments sans vis-à-vis d'au moins 50 cm restent signalés (sauf le cas
du mur double ci-dessus), comme tous les doutes bloquants. Les autres motifs,
notamment une vraie concurrence, peuvent encore concerner une portion retenue.

Le résumé fournit les longueurs en mètres et les parts entre 0 et 1 :

- `longueur_structure_zone_utile` : longueur des faces physiques de structure dans la zone, sans doublons ;
- `longueur_structure_couverte_par_voiles` et `part_structure_couverte_par_voiles` : union des portions physiques couvertes ;
- `longueur_structure_expliquee_faces_3_11` et `part_structure_expliquee_faces_3_11` : portions des faces du motif extérieur, hors portions déjà couvertes ;
- `segments_structure_expliques_faces_3_11` : nombre de représentants physiques expliqués au moins en partie ;
- `longueur_axes_voiles` : somme des longueurs des axes après fusion.

Une portion physique n'est jamais comptée deux fois, même lorsqu'elle est tracée
sur plusieurs entités DXF. Pour mesurer les copies approchées, les faces retenues
servent de représentants en priorité, puis les sources les plus longues, avec
un ordre géométrique stable. Les parts utilisent ces longueurs dédoublonnées.
Les calques complémentaires ne sont pas inclus
dans ces longueurs de structure. Les parts valent zéro si la longueur totale est
nulle ; couverture et explication valent zéro en cas de blocage global.
Ces mesures ne sont pas le rappel : elles ne remplacent pas le contrôle humain.
L'algorithme compare les segments deux à deux puis recherche les faces
intermédiaires : son coût peut devenir cubique sur les géométries denses.
Les grands fichiers peuvent nécessiter du temps. Il n'a aucune valeur de
validation architecturale.

Les sorties sont `fiche_brouillon.json`, `verification.dxf`,
`liste_verification.csv` (UTF-8 BOM, séparateur point-virgule) et `resume.txt`.
Les quatre fichiers sont d'abord écrits dans des temporaires du dossier de sortie.
Le DXF temporaire est relu avant toute publication. Les anciennes sorties sont
sauvegardées, puis les nouvelles remplacent les anciennes avec `os.replace`.
Si un remplacement échoue, les fichiers déjà remplacés sont restaurés et les
temporaires et sauvegardes sont supprimés ; lors d'une première publication,
les fichiers nouvellement créés sont supprimés. L'erreur donne le code 2 sans
trace d'exception. Si le système refuse aussi la restauration, l'erreur le dit
explicitement et les sauvegardes `.lot1-*.bak` sont conservées pour récupération.
Cette restauration couvre les erreurs d'exécution interceptées, pas une coupure
brutale du processus ; les quatre renommages ne sont pas une opération atomique
pour un lecteur concurrent. L'ouverture du DXF dans AutoCAD reste à vérifier.
Les identifiants sont triés géométriquement, sans horodatage.
Un fichier illisible produit une erreur claire ; un blocage géométrique produit
les rapports et un code de retour 2. Sinon la commande retourne 0.

Dans la liste, remplir le verdict de chaque ligne `type=voile` par `exact`,
`faux` ou `invente`. Pour chaque voile manquant, ajouter une ligne `type=voile`,
un identifiant unique (par exemple `M0001`), le verdict `manquant` et une remarque
permettant de le retrouver. Garder toutes les lignes initiales. Les lignes doute
et joint peuvent recevoir une remarque mais n'entrent pas dans le pourcentage.

Le bilan divise les exacts par tous les voiles retenus, indique les manquants
séparément et reste `incomplet` si un verdict manque ou aucun voile n'est retenu.
À 90 % sans inventé : `continuer` ; de 70 à moins de 90 %, ou à 90 % avec un
inventé : `reexamen` ; sous 70 % : `arret_ou_changement_de_methode`.
À part, `rappel = exact / (exact + manquant)` mesure les voiles exacts parmi les
exacts et les manquants déclarés. Il vaut `null` si ce dénominateur est nul.
`avertissement_rappel` affiche « ATTENTION » si le rappel est inférieur à 90 %,
y compris pour un bilan incomplet ; il vaut `null` sinon. Ce signal ne modifie
pas les conclusions de seuil du cahier des charges. Sans inventaire des voiles
manquants, le rappel calculé reste insuffisant pour juger la couverture réelle.
Le CSV seul ne permet pas de détecter la suppression volontaire d'une ligne.

## Fiche brouillon v2 — reprise générique

`analyser(source, sortie, config, etage=None)` exige un fichier de configuration.
Sans `--config`, la commande renvoie 2 avec les deux clés à renseigner.
`calques_complementaires` peut être une liste vide. Aucun nom de calque, niveau,
altitude ou type propre à un projet n'est inscrit dans les valeurs par défaut.
`--etage` est une étiquette libre facultative (`null` dans le JSON si absente) :
elle ne choisit aucun niveau. La fiche porte `version_fiche: 2`, sans champ
`sols` ni `niveaux` et sans calcul d'emprise par grille.

Après l'appariement historique, deux voiles alignés séparés par une baie peuvent
être réunis : épaisseurs à 2 mm, axes à 1 cm et 0,2°, intervalle de plus de 1 cm,
inférieur ou égal à `longueur_max_baie` (3,50 m par défaut ; zéro désactive cette
fusion). Les raccords de 1 cm ou moins restent soumis aux seules règles du lot 1,
y compris ses refus de fusion pour épaisseurs différentes. Un joint
qui traverse l'intervalle ou un autre voile qui le croise empêche la fusion.
Un repère JD situé à moins de `max(0,50 m, épaisseurs des deux voiles)` de
l'intervalle interdit aussi la fusion, même si son tracé n'a pas pu être déduit.
Les sources sont réunies, la confiance devient faible, et `baies` contient les
intervalles `{debut, fin}` ajoutés. Le doute fixe est
« Baie supposée : voiles alignés réunis », avec décision possible `confirmer_voile`.
Les identifiants V sont réattribués selon le tri géométrique historique. Le CSV,
le DXF, le nombre de voiles et la longueur cumulée décrivent ces voiles fusionnés.
Les mesures de couverture des faces sources restent celles de l'appariement :
une baie supposée n'ajoute aucune longueur à la couverture réellement lue.

Les joints gardent `trace` et `voiles_coupes`. Le tracé est déduit en priorité
près du texte JD de deux murs parallèles dont les faces en regard sont espacées
de 0,5 à 8 cm. Le repli utilise un voile voisin, sinon un autre repère JD.
La droite médiane est prolongée entre les intersections extrêmes avec les faces
lues des voiles ; aucune enveloppe de sol n'est reconstruite. Après fusion,
les listes d'identifiants proches et traversés sont recalculées sur les nouveaux
voiles, sans déplacer la trace. Un joint indéterminé porte le doute fixe
« Tracé du joint non déduit ».

`cages` contient des propositions C avec `contour` au nu intérieur de l'anneau,
`surface_m2`, `voiles_bord`, `portions_bord`, `indices`, `ouvertures`, `classement`,
`motif`, `handles_sources`. `portions_bord` contient `{id, debut, fin}` pour les
portions d'axe réellement utilisées, bornées aux extrémités du voile source ;
les raccords virtuels de porte n'y figurent pas.
Le graphe des axes raccorde les contacts à une demi-épaisseur près et examine
ses faces bornées. Les faces colinéaires successives d'un anneau sont réunies
avant le calcul des coins, en conservant tous les voiles de bord.
Un anneau ouvert par une porte peut être proposé avec au plus un raccord de
`ouverture_max_cage` (défaut 1,30 m ; zéro désactive les raccords). Ce raccord
relie deux extrémités dans le prolongement d'un côté, sans traverser de voile :
une diagonale entre deux coins proches ne ferme pas une cage. Sa longueur est
mesurée le long de ce côté ; `ouvertures` contient `{debut, fin}` sur les axes
(`[]` sans ouverture). Les baies déjà réunies par la fusion des voiles comptent
aussi : une cage ayant deux ouvertures ou une ouverture trop longue est écartée.
Ces raccords ne créent aucun voile et restent des propositions à confirmer.
Une aire intérieure entre `aire_min_cage` et `aire_max_cage`
(défauts 2 et 30 m²) constitue le premier indice. Les indices supplémentaires :

- `texte` : un motif reconnu à l'intérieur ou à moins de 1 m de l'anneau ;
- `bloc` : nom d'un INSERT contenant un motif, avec son point d'insertion dans
  l'anneau ou à moins de 1 m du contour, sur n'importe quel calque, y compris `0` ;
- `dessin_escalier` : au moins cinq traits intérieurs parallèles, de longueurs
  voisines à 10 %, recouverts à 80 %, espacés de 20 à 35 cm avec une variation
  maximale de 2 cm ; ou cinq numéros entiers consécutifs de marches, dans
  l'anneau ou à moins de 1 m, espacés de 20 à 40 cm et distants de moins de 30 cm
  de leur droite moyenne. Les codes MTEXT usuels (par exemple `\pxqr;5`) sont
  retirés avant de lire le numéro. Les numéros suivent l'ordre le long de la droite.

`motifs_texte_cage` est une liste d'expressions régulières Python.
`motifs_bloc_cage` est une liste de sous-chaînes littérales : `ASC` reconnaît aussi
un nom contenant ce fragment, sans imposer l'orthographe du mot entier.
Les deux recherches ignorent casse et accents. Une liste vide désactive l'indice.
Avec un indice supplémentaire, la proposition porte la classe `cage`, avec
« Cage supposée : à confirmer ». Un voile ne prend cette classe que si au moins
90 % de son axe borde une même proposition de classe `cage` ; les portions
superposées ne sont pas comptées deux fois. Sinon, il conserve son classement
et reçoit `borde_cage`, la liste triée des cages bordées. Une façade continue
ne devient donc pas une cage parce qu'une petite partie la borde.
Sans indice supplémentaire, l'anneau
reste proposé en `à confirmer`, avec « Cage supposée : indice unique » ; les voiles
conservent leur classement. Ces propositions exigent toujours une validation humaine.
Les noms et positions des blocs INSERT valides sont conservés pendant la lecture,
y compris dans les insertions imbriquées.

`limites_niveau` contient `{id, trace, texte, cote}`. Pour un nombre explicitement
signé dans un texte (point ou virgule décimale), le trait de structure le plus
proche à moins de 3 m est proposé s'il relie deux voiles distincts à une
demi-épaisseur plus 5 cm près. Seuls les segments figurant dans les `sources`
des voiles sont exclus, par le triplet `(handle, insertions, segment)` : un autre
segment de la même polyligne ou une autre occurrence de bloc reste admissible.
Sans trait approprié, seul un doute localisé au texte est produit. Le motif fixe
est « Limite de décalage de niveau supposée ». Aucune découpe et aucun décalage
ne sont appliqués à ce stade.

Le calque `LIMITE_NIVEAU` existe toujours dans le DXF de vérification, même sans
proposition automatique. Pendant la validation sous AutoCAD, l'utilisateur y
trace la limite en polyligne et ajoute sa cote signée en texte à côté, sur le
même calque. La lecture du DXF ainsi annoté relève de la tâche 2 (`valider`) et
n'est pas implémentée ici. Aucune limite n'est inventée en l'absence de cote.

`groupes_doutes` regroupe les motifs exacts, triés par nombre décroissant puis
par motif, avec `nombre`, `ids` et `decision_possible`. Le CSV conserve les lignes
`voile`, `joint`, `doute` et `groupe` ; `bilan` ignore les groupes dans ses calculs.
Le DXF conserve les calques historiques et ajoute `JOINT_TRACE` (LINE), `CAGE`
(anneaux POLYLINE fermés) et `LIMITE_NIVEAU` (LINE). Aucun calque de sol n'est émis.

Limites : les indices de cages et les altitudes textuelles peuvent produire des
faux positifs ; une géométrie de graphe ambiguë peut manquer une cage. La fusion
d'une baie reste une hypothèse, jamais la preuve d'un mur continu. Les limites
utilisent des traits individuels, pas une reconstruction arbitraire de chaînes.
Les tests synthétiques couvrent la fusion et ses obstacles, les indices de cages,
les limites signées, les exports, les identifiants après fusion, les insertions
imbriquées, les cas vides et le déterminisme des quatre fichiers. Les tests du
lot 1 passent une configuration explicite et désactivent la fusion des baies
pour isoler la non-régression de l'appariement historique.

Pour comparer les diagnostics à ceux d'une ancienne analyse, fournir la même
`zone_utile` dans la configuration du projet. La fenêtre technique par défaut
est volontairement large : les anomalies hors d'une ancienne fenêtre deviennent
des doutes publiés. Le nombre d'entités écartées reste compté sur tout le DXF.
Ce changement de périmètre ne modifie pas la règle de rejet des extrusions.

Le calcul des sols et trémies sera réalisé à partir des voiles posés dans Revit,
dans une tâche ultérieure. Aucun résultat réel de cette reprise n'a été exécuté
par Codex ; tests et mesures restent à faire par Claude.
