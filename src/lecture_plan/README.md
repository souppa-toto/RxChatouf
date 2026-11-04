# Lecture du plan — lot 1

Outil Python 3.10+, bibliothèque standard uniquement, sans réseau, sous-processus,
installation ni IA à l'exécution. Il produit un brouillon à contrôler manuellement.
Aucun type final, altitude, sol ou niveau n'est déduit.

Depuis la racine, avec `PYTHONPATH=src` :

```text
python -m lecture_plan analyser <fichier.dxf> --sortie <dossier> [--config <fichier.json>]
python -m lecture_plan bilan <liste_verification.csv>
python -m unittest discover -s tests -v
```

PowerShell : définir d'abord `$env:PYTHONPATH='src'`. Le dossier de sortie doit
être extérieur au dossier source et à ses sous-dossiers. Les quatre fichiers
existants de sortie sont remplacés par génération ; les liens sont refusés. Conserver la liste
remplie ailleurs avant de relancer une analyse.

Ne pas lancer deux analyses simultanées vers le même dossier de sortie : aucun verrou ne les protège.

Configuration JSON facultative (seules ces clés sont acceptées) :

```json
{
  "calque_structure": "BDA-Structure",
  "calques_complementaires": ["BDA-Isolant", "BDA-Cloison", "BDA-cloisons", "02 - cloisons"],
  "epaisseurs": [0.16, 0.18, 0.20],
  "tolerance_epaisseur": 0.008,
  "tolerance_parallelisme_deg": 0.2,
  "tolerance_superposition": 0.012,
  "tolerance_fusion": 0.005,
  "recouvrement_minimal": 0.30,
  "longueur_minimale_segment": 0.30,
  "zone_utile": [-50, 200, -50, 200]
}
```

La zone donne `[xmin, xmax, ymin, ymax]` en mètres. Aucune conversion d'unité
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
reste interne et n'ajoute aucun champ aux voiles du JSON. Les ouvertures
de plus de 1 cm ne sont pas franchies, y compris entre deux vis-à-vis d'une face
longue. L'isolant doit recouvrir la portion effective du voile ; les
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
