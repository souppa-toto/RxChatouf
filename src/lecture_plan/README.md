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
  "distance_joint": 1.50,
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

Les retours de décrochement sont traités localement après cet appariement.
Les traits doivent réellement toucher les faces dessinées de deux voiles
parallèles décalés, près de leurs extrémités, et leur être perpendiculaires
à la tolérance angulaire configurée. Les deux voiles doivent repartir dans
des directions opposées : un U ou une façade droite ne constitue pas un redent.
La paire de faces du retour doit être unique, hors copies superposées, sans
face intermédiaire, avec une épaisseur admise. Si plusieurs paires sont possibles
et que les deux façades ont la même épaisseur nominale, les paires de cette
épaisseur sont prioritaires. Si plusieurs subsistent, le lecteur ne tranche pas.
Les seuils de longueur des
sources et de longueur finale restent ceux de la configuration. Des extrémités
libres seules ne créent jamais de retour.

L'axe du retour rejoint les deux axes adjacents ; les extrémités concernées
des façades sont ajustées à ces intersections. Le déplacement reste borné par
la demi-épaisseur du voile rencontré, plus la tolérance de superposition.
Les autres extrémités, épaisseurs et classements des façades restent inchangés.
Le retour conserve une épaisseur mesurée et les règles de classement habituelles
(calque d'isolant ou succession 20 + 3 + 11), sans hériter automatiquement du
classement de ses voisins. Pour rechercher ces indices, son enveloppe de faces
dessinées remplace le seul intervalle commun : les couches d'un ressaut ont
des bouts décalés. Leurs traits ne sont pas extrapolés et les seuils ne baissent pas.
Un seul trait, même dupliqué, ne produit ni doute de redent ni conflit avec une
autre proposition. Au moins deux faces physiques parallèles en vis-à-vis sont
requises. Une paire indécidable ou un raccord concurrent produit un seul doute
« Retour de décrochement non reconnu » par paire d'extrémités de façade, avec
position, handles et sources, copies comprises. Dans ce cas, aucun voile n'est
supprimé ni ajusté par cette proposition : les portions reconnues par le lecteur
historique sont conservées. Avant d'ajouter un retour, le lecteur contrôle tous
les voiles qui resteraient dans le résultat, y compris les voiles fusionnés avec
d'autres sources et les retours déjà ajoutés. Seules les portions locales
effectivement remplacées par ce retour sont exclues de ce contrôle. Un voile de
même direction (tolérance angulaire configurée), à un écart latéral inférieur
ou égal à `tolerance_superposition`, bloque l'ajout dès que le recouvrement axial
dépasse cette tolérance de contact. Le voile existant reste intact, sans découpe
ni prolongement. Il couvre le retour si le manque à chaque bout ne dépasse pas
la demi-épaisseur de la façade raccordée à ce bout, plus la tolérance de contact.
Cette marge tient compte d'un arrêt au nu de la façade au lieu de son axe ;
elle est calculée séparément pour les deux façades. Dans ce cas, aucun retour
ni doute supplémentaire : les extrémités des façades rejoignent l'intersection
de leur axe avec l'axe réel du voile existant. Au-delà de cette marge, les façades
restent inchangées et le doute « Retour de décrochement non reconnu » porte
les handles et les sources du retour et des voiles chevauchés. Un voile
continu plus long partageant les faces du retour reste également conservé.
Limite connue : un redent dont une face est portée par un trait long aux bouts
décalés, ou dont les faces se recouvrent de moins que `recouvrement_minimal`,
peut rester sans voile de retour ni doute. Il est alors à traiter dans la fiche.
Autre limite connue (D-068) : un voile déjà présent sur l'axe du retour, qui ne
dépasse les façades que d'une demi-épaisseur au plus, est remplacé par le retour
au lieu d'être conservé, sans doute. Depuis D-075, la géométrie obtenue est celle
que le voile conservé aurait eue (raccord d'axe à axe) ; seuls sa provenance et
son classement viennent du retour.

Raccord d'axe à axe (D-075) : une fois tous les voiles construits (fusions,
fragments et retours compris) et les baies supposées réunies, une extrémité arrêtée
au nu d'un voile non parallèle est prolongée sur son propre axe jusqu'à l'axe de ce
voile, comme dans Revit. Le raccord vient après la fusion des baies : un voile en T
prolongé plus tôt croiserait l'espace entre deux morceaux d'un voile traversant et
empêcherait de les réunir. Les tracés de joint sont recalculés sur les axes prolongés.
Il faut que l'extrémité soit à une demi-épaisseur de cet axe et que sa projection
tombe dans l'étendue dessinée du voile (hors de ses baies supposées), élargie de la
demi-épaisseur du voile prolongé (à `tolerance_superposition` près) ; le prolongement ne dépasse pas la demi-épaisseur
rencontrée divisée par le sinus de l'angle et ne traverse l'axe d'aucun autre voile.
Toutes les extrémités sont examinées avant tout déplacement : dans un angle où chacun
s'arrête au nu de l'autre, les deux vont au croisement des axes, quel que soit l'ordre
du DXF. Une extrémité libre, déjà à l'axe ou en face d'une ouverture ne bouge pas, et
aucun voile n'est raccourci. Deux points de raccord possibles : rien n'est prolongé,
un doute « Raccord d'axe ambigu » nomme les voiles en cause. Le contour des sols n'en
dépend pas : il reste au nu intérieur. Limite : l'axe d'un voile oblique dont les
deux faces sont coupées le long du nu rencontré s'arrête au-delà de la
demi-épaisseur ; ce voile n'est pas prolongé.
Les diagnostics généraux restent disponibles. Les identifiants triés
peuvent changer après ajout ou déplacement : refaire les décisions sur le
nouveau brouillon, sans réutiliser la liste liée à l'ancienne empreinte.

Cause du défaut corrigé : `opposition` limite l'axe au recouvrement des faces.
Pour un ressaut de 0,50 m dont les faces de 20 cm sont décalées longitudinalement,
ce recouvrement n'est que de 0,30 m ; les deux raccords d'axe restent ouverts.
La recherche des couches sur ce même intervalle peut aussi manquer le classement
extérieur. Le retour peut donc déjà exister, raccourci et « à confirmer », et
être ensuite validé intérieur : son absence du réseau des sols ne prouve pas
son absence du brouillon. Ce défaut ne vient pas d'une occupation de ses traits
par les façades perpendiculaires, qui ont des indices de segments distincts.

Tests synthétiques ajoutés : ressauts multicouches de 0,50 et 1,55 m avec
réseau d'axes fermé et connexe, recouvrement initial sous le seuil, rotation
et copie inversée d'une face, ambiguïté avec doute sans voile, absence de
traits sans raccord inventé, façade droite et éléments éloignés inchangés.
La correction suivante ajoute la conservation des voiles et façades en cas
de doute, le trait isolé et sa copie, les deux faces et l'isolant dupliqués,
le choix de l'épaisseur commune et la conservation d'un voile continu dont
les faces ont des copies partielles au droit du redent.
La garde contre les superpositions est couverte par le contre-exemple d'un
voile fusionné avec des traits supplémentaires, puis par un recouvrement
partiel au-delà de la marge (un doute) et complet (aucun doute de retour).
Le montage P0/P1 manque de 10 cm au bout d'une façade de 20 cm : il est désormais
couvert et ses façades sont raccordées. Les autres attentes portant sur ce même
manque sont adaptées à la nouvelle règle. Un montage arrêté aux nus vérifie
aussi la fermeture du réseau avec les raccords aux demi-épaisseurs, sans allonger
le voile porteur. Ces montages vérifient l'absence de toute paire de voiles
superposés et les extrémités des façades, ajustées seulement si le retour est couvert.
Tests écrits sans exécution de Python par Codex ;
exécution, comparaison des DXF réels RDC/R+1 et calcul des sols à faire par Claude.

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

Le trait du joint n'est pas dessiné : sa proposition part du texte `JD` (D-057).
Cette proximité peut désigner une façade voisine. Le champ
`voiles_joint_proposes` est une aide à la revue, jamais une décision (D-058).
Les voiles retenus d'au moins 1 m, dont le segment d'axe est à au plus
`distance_joint` du repère (1,50 m par défaut, seuil strictement positif), sont
examinés. Le plus long donne la direction dominante ; les voiles parallèles
à cette direction à 2° près forment `voiles_joint_proposes`. Les égalités de longueur
sont départagées par identifiant. Le nombre de voiles proposés n'est pas limité
à deux ; aucune épaisseur ni distance entre murs n'est imposée.

Les repères partageant un voile proposé sont réunis, transitivement, en un joint
qui garde le plus petit identifiant. `reperes` contient leurs positions et
`handles_sources` ; les handles du joint sont réunis. Tous ces repères restent
actifs pour la garde de fusion des baies et visibles dans le DXF, avec le même
identifiant. Le CSV contient une seule ligne par joint réuni. Après fusion des
baies, les identifiants de voiles sont réaffectés et les joints partageant un
voile fusionné sont également réunis.

`trace` suit l'axe du plus long voile proposé. Chaque bout est prolongé jusqu'au
premier axe de voile retenu non parallèle traversé, avec au plus 30 m de
prolongement par bout. Un bout pénétrant déjà dans l'épaisseur du voile terminal
est raccordé à son axe. Les axes non parallèles traversés à l'intérieur de la
trace, bornes comprises, forment `voiles_coupes`, hors `voiles_joint_proposes`. Un simple
contact avec un about n'est pas une traversée. Les éventuels morceaux de moins
de 30 cm seront refusés à la validation. Aucune enveloppe de sol n'est calculée.
Si un prolongement atteint 30 m, `trace_non_bornee` vaut `true` et le doute fixe
est « Tracé du joint non borné ». Sans voile proche admissible, `voiles_joint_proposes`
est vide, `trace` vaut `null`, `trace_non_bornee` vaut `false` et le doute fixe
est « Tracé du joint non déduit » ; un autre texte JD ne suffit pas à déduire
une direction. Ces traces et `voiles_coupes` sont affichés pour la revue ;
la validation ne les utilise pas pour couper les voiles.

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
trace une polyligne fermée entourant la zone et place sa cote signée en texte
à l'intérieur, sur le même calque. `valider` lit ces contours et ces textes.
Aucune zone n'est inventée à partir d'une simple trace proposée par le lecteur.

`groupes_doutes` regroupe les motifs exacts, triés par nombre décroissant puis
par motif, avec `nombre`, `ids` et `decision_possible`. Le CSV conserve les lignes
`voile`, `joint`, `doute` et `groupe`, puis une ligne finale `empreinte_brouillon`.
Son `id` est le SHA-256 des octets du `fiche_brouillon.json` produit ; toutes ses
autres colonnes sont vides. `bilan` ignore les groupes et cette ligne technique.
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

## Fiche validée — tâche 2

```text
python -m lecture_plan valider <fiche_brouillon.json> <decisions.csv> --nom <nom> [--verification <verification.dxf>] [--sortie <dossier>]
python -m lecture_plan verifier-fiche <fiche_validee.json>
```

Copier la liste de vérification sous le nom `decisions.csv`, conserver son en-tête
et son séparateur `;`, remplir les verdicts et ajouter les lignes de paramètres.
Conserver aussi l'unique ligne `empreinte_brouillon`, sans la modifier ; les
lignes ajoutées peuvent la suivre. `valider` exige que son empreinte corresponde
au fichier brouillon fourni. Une empreinte absente, dupliquée ou différente
provoque un refus demandant de reprendre la liste de la dernière analyse.
Après une nouvelle analyse, repartir de sa nouvelle liste : les identifiants
de voiles peuvent avoir changé d'affectation.

Conserver les colonnes `x1`, `y1`, `x2`, `y2` et `epaisseur` des lignes `voile`.
Elles sont comparées à celles du brouillon, avec une tolérance de 1 mm par
coordonnée et sur l'épaisseur ; les extrémités peuvent être inversées.
Une valeur absente, non finie ou un écart est refusé avec l'identifiant du voile,
y compris pour un voile marqué `non`. Ces contrôles lient les décisions à leur
analyse avant toute publication.
Les anciennes valeurs du bilan (`exact`, `faux`, `invente`) ne sont pas des
verdicts de validation : employer ceux du tableau ci-dessous.

| type | id | Colonnes à remplir | Effet |
|---|---|---|---|
| `voile` | identifiant du brouillon | `verdict` : `non`, `oui`, `exterieur`, `interieur`, `joint`, `cage` | Exclusion, conservation de la classe proposée, ou choix explicite de classe |
| `cage` | identifiant proposé | `verdict` : `oui` ou `non` | Confirmation ou exclusion ; vide vaut exclusion |
| `cage` | nouvel identifiant `CM0001`, `CM0002`… | `x1`, `y1` : point dans la cage ; `x2` : voiles de bord séparés par des espaces ou des virgules ; `verdict` : `oui` | Cage absente du brouillon (D-070) : plus petit anneau des axes listés autour du point, prolongés jusqu'à 1,75 fois leur épaisseur. Un voile peut border la cage sur une partie seulement ; les voiles intérieurs sont reclassés ou coupés au bord de la cage (D-074). Refus si un voile est inconnu ou exclu, hors de l'anneau, ou si le point n'est dans aucun anneau |
| `joint`, `doute`, `groupe` | identifiant existant | `verdict` | Décision conservée dans la fiche ; aucun voile n'est inventé par une décision de groupe |
| `niveau` | `bas`, puis `haut` | `x1` : nom du niveau | Deux lignes obligatoires, sans altitude |
| `dalle` | `superieure` | `x1` : épaisseur en mètres | Obligatoire si un voile intérieur est gardé |
| `type` | `voile` | `x1` : épaisseur en mètres ; `y1` : nom du type Revit ; `x2` : classe facultative | Type correspondant à chaque épaisseur conservée, à 2 mm près ; priorité au type propre à la classe |
| `sol` | nom distinct commençant par `sols-` | `x1` : niveau ; `y1` : type ; `x2` : décalage en mètres | Au moins un sol, sans contour |
| `classe_defaut` | `a_confirmer` | `x1` : `interieur` ou `exterieur` | Classe des voiles à confirmer conservés par `oui` |
| `voiles_sans_verdict` | `oui` ou `non` | — | Une seule règle ; défaut `non` |
| `essai` | identifiant de voile | — | Choix facultatif du lot d'essai, au plus cinq voiles après coupe |

Exemples de valeurs fictives : niveaux `Niveau A` et `Niveau B`, types
`TYPE_MUR_20` et `TYPE_DALLE`, lot `sols-a`. Les noms de niveaux et de types sont
des choix humains ; leur existence dans Revit sera vérifiée par l'add-in.
Les nombres CSV acceptent le point ou la virgule décimale, sans unité écrite.
Par exemple, dans les colonnes `type`, `id`, `x1`, `y1`, `x2`, inscrire
`type`, `voile`, `0.16`, `TYPE_MUR_16`, puis une classe vide ; une autre ligne
peut associer `0.20` à `TYPE_MUR_20`. La classe facultative est `exterieur`,
`interieur`, `joint` ou `cage`. L'ancienne forme `type;voile_exterieur;…` est
refusée avec un rappel de la nouvelle forme. Parmi les correspondances à 2 mm,
une règle propre à la classe prime, puis l'épaisseur la plus proche est choisie.
Deux noms différents à égale distance sont ambigus et refusés. Un doublon
épaisseur/classe est refusé, même avec une écriture décimale différente.
L'absence de type indique l'identifiant et l'épaisseur du voile concerné.
Un voile `à confirmer` conservé sans classe explicite ni `classe_defaut` bloque
la validation avec son identifiant. Les lignes inconnues, les identifiants
inconnus et les doublons de décision sont refusés.

Les lignes `limite` sont **refusées**. Les traces proposées par le brouillon
restent des aides au dessin. Une zone ne provient que d'une polyligne **fermée**
du calque `LIMITE_NIVEAU` dans le fichier fourni par `--verification`. Il faut
exactement un TEXT ou MTEXT intérieur, sur ce calque, contenant un nombre signé,
par exemple `+0.30` ou `+0,30` (décalage par rapport au niveau bas, en mètres).
Une polyligne ouverte, croisée, sans texte ou avec plusieurs textes est refusée
avec son identifiant. Les LWPOLYLINE et les anciennes POLYLINE 2D sont reconnues ;
les courbes et les zones non planes doivent être corrigées. Toute entité sur
`LIMITE_NIVEAU` dans la définition d'un bloc inséré, même via des blocs imbriqués
et une insertion sur le calque `0` ou un autre calque, est explicitement refusée :
« Zone dessinée dans un bloc : redessinez-la directement dans le dessin, sur le
calque LIMITE_NIVEAU. » Les définitions de blocs non insérés ne créent pas de zone.
L'unité DXF doit être explicitement le mètre. Les LINE du calque
ne sont pas transformées en zones. Sans `--verification`, la liste des zones est
vide. Un texte de cote ne peut pas servir à deux zones. Des décalages différents
au même milieu de voile sont refusés.

Pour confirmer un voile de joint, inscrire **`joint` dans la colonne `verdict`
de sa ligne `type=voile`**, en conservant son identifiant. Lui seul autorise la
classe `joint`. Un `oui` sur une ligne `type=joint`, une proposition automatique
ou un verdict de voile vide ne la confirment pas. La ligne `type=joint` conserve
une décision de revue informative ; elle n'annule pas le verdict explicite du
voile. Si une ancienne fiche propose déjà la classe `joint`, un simple `oui`
sur le voile est refusé : renseigner sa classe explicitement.

La validation travaille ensuite sur les seuls voiles gardés. Les voiles marqués
`joint` sont regroupés transitivement lorsqu'ils sont parallèles à 2° près,
se recouvrent en projection et restent à moins de 1,50 m sur ce recouvrement.
Ils le sont aussi lorsqu'ils sont alignés bout à bout (D-072) : écart en travers
au plus égal à la plus grande épaisseur des deux plus 1 cm
(`TOLERANCE_JOINT_ALIGNE`, faces alignées), écart dans l'axe d'au plus
3,0 m (`ECART_MAX_JOINT_ALIGNE`), par exemple de part et d'autre d'une ouverture.
Les groupes reçoivent les identifiants déterministes `JC0001`, `JC0002`, etc.
La direction du plus long axe (égalité départagée par identifiant) sert de
référence ; la droite médiane est à mi-distance des positions transversales
extrêmes des axes du groupe et couvre leur étendue projetée. Pour deux axes
parallèles, c'est la droite à égale distance des deux axes.

Chaque bout est prolongé jusqu'au premier voile gardé non parallèle traversé,
avec au plus 30 m de prolongement par bout. Si une borne manque ou atteint
30 m, la validation refuse avec l'identifiant du groupe. Elle coupe les voiles
gardés traversés dans cette trace locale, bornes comprises, hors des membres
du groupe. **Les `trace` et `voiles_coupes` du brouillon sont ignorés.**
Un bout qui passe à moins d'une demi-épaisseur de l'about d'un voile non
parallèle (coin de redent) est raccordé : ce voile borne la trace sans être
coupé et figure dans `voiles_raccordes`, champ présent seulement s'il n'est pas vide.
Les morceaux gardent leur classe et leur type et reçoivent les suffixes `a`,
`b`, `c`, etc., dans l'ordre des intersections le long de leur axe. Leurs
milieux déterminent ensuite `decalage_bas_m` dans les zones ; hors zone, il
vaut 0. Tout morceau de moins de 0,30 m est refusé avec son identifiant.

Un repère JD sans voile confirmé `joint` à moins de 3 m ajoute le doute ouvert
« Repère JD sans voile de joint confirmé », sans bloquer. Tous les repères
d'un joint réuni sont examinés ; si l'un reste sans confirmation proche, ce
joint figure une fois dans `doutes_ouverts` sous son identifiant de brouillon.
La classe `joint` correspond à la hauteur des voiles extérieurs, de dessus de
dalle à dessus de dalle (D-057). Cette hauteur sera appliquée à la tâche 3 ;
la validation Python n'ajoute ici ni hauteur ni altitude.

Une confirmation de cage conserve son contour et ses portions de bord, avec
réaffectation aux morceaux après coupe. Ses voiles de bord doivent être gardés.
Les verdicts des voiles restent déterminants : confirmer une cage ne reclasse
pas une façade partiellement bordée. Un voile simplement gardé par `oui`, dont
la classe proposée est `cage`, est exclu si aucune cage correspondante n'est
confirmée. Une classe `cage` explicitement choisie sur la ligne du voile reste
une décision humaine, si le voile touche une cage confirmée (D-074).

Après la confirmation des cages (proposées ou déclarées à la main), la partie de
l'axe d'un voile `interieur` dans le contour d'une cage ou sur son bord (à une
demi-épaisseur plus `TOLERANCE_BORD_CAGE`, 1 cm, près) devient `cage`, lot `cages`,
décalage haut nul ; le reste reste `interieur`, coupé au bord avec les suffixes des
joints, et un bout de moins de 0,30 m au-delà du bord est rattaché à son voisin
(D-074). Les voiles `exterieur` et `joint` ne changent pas ; un voile `cage` hors
de toute cage ou `interieur` dans une cage est refusé, aussi par `verifier-fiche`.
Limite : avec le contour au nu intérieur d'une cage proposée, un voile qui traverse
un voile de bord est coupé au nu intérieur, pas à l'axe.

Les lots sont `voiles-essai`, `voiles-reste`, `joints`, `cages` et les lots
`sols-…`. Sans lignes `essai`, les cinq plus longs morceaux extérieurs constituent
l'essai (égalité départagée par identifiant). Un choix explicite peut inclure
des voiles extérieurs ou intérieurs. Désigner un voile coupé sélectionne tous
ses morceaux ; leurs identifiants suffixés peuvent aussi être désignés. Un essai
de plus de cinq morceaux est refusé. Les autres voiles extérieurs et intérieurs
vont dans `voiles-reste`. Les lots de sols ont une liste de voiles vide ; leur
description se trouve dans `sols`. Les groupes sans décision sont conservés dans
`doutes_ouverts` sans bloquer la validation.

La sortie est par défaut `%LOCALAPPDATA%\ChatoufRevit\fiches` ; si cette variable
est absente, préciser `--sortie`. Tout dossier situé sous le dépôt, y compris
après résolution d'un lien, est refusé. Le nom comporte 1 à 64 lettres ASCII,
chiffres, `-` ou `_`, sans extension ; les noms réservés de Windows sont refusés.
`<nom>.json` et `<nom>.sha256` sont créés exclusivement : aucun des deux fichiers
existants n'est remplacé. Le JSON est mis en lecture seule. En cas d'erreur de
publication interceptée, seuls les fichiers créés par cet appel sont retirés.
Les deux créations ne constituent pas une transaction contre une coupure du
processus ; choisir un nouveau nom après une publication interrompue.

La fiche contient `version_fiche: 2`, `statut: "validee"`, `nom`, une `date` ISO UTC,
la `source` du DXF et son SHA-256, `fiche_brouillon_sha256`, `etage`, `niveaux`
par noms, `dalle_superieure_m` (ou `null` si inutile), `types`, `voiles`, `cages`, `joints`,
`zones`, `sols`, `lots`, `doutes_ouverts` et `decisions`. Les zones ont toujours
`source: "trace"`. Aucun contour de sol ni altitude n'est ajouté. Les décisions
conservent les champs utiles et les remarques, sans recopier les coordonnées
des doutes écartés. À entrées identiques, seule la date peut varier.
Chaque voile porte son nom de `type`. La table `types` est une liste triée de
`{epaisseur, type, classe}` ; `classe` vaut `null` pour une règle commune.
Le contrôle de format vérifie la concordance entre cette table et chaque voile.
`joints` décrit les groupes confirmés : `{id, voiles, trace, voiles_coupes}`.
Les références désignent les identifiants présents dans la fiche validée,
après découpe : `voiles` contient les membres du groupe, `voiles_coupes` les
morceaux adjacents aux intersections avec sa trace. Le contrôle vérifie les
références, les bornes, les groupes et les verdicts explicites des voiles de joint.

`verifier-fiche` compare les octets du JSON à son fichier `.sha256`, contrôle le
format, les types requis, les géométries, les références et l'affectation unique
des voiles aux lots, puis affiche les comptages de voiles par lot. Une erreur
donne le code 2 ; un contrôle réussi donne 0. Le SHA-256 détecte une modification
accidentelle ; il n'est pas une signature contre la modification des deux fichiers.
La lecture seule est également une protection contre les modifications accidentelles.

Les tests de validation sont synthétiques et écrits sans exécution de Python
par Codex. Leur exécution et l'essai sur une fiche réelle restent à faire par Claude.
