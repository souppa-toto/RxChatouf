# Lot 5B — Demandes pour la mesure du déclenchement

Trois messages à coller dans Chatouf, un par skill, chacun dans un nouveau fil ouvert sur le dossier `espace` (budget de 0,25 $ par fil). Chaque message commence par `$skill-creator` : Chatouf ne propose `skill_trigger_eval` qu'une fois le skill-creator utilisé dans le fil (`clone/forge/src/engine/runner.ts:246-248`, `:277`, `:1146`), avec le modèle Claude Haiku 5.5 (Eiffage). Chaque message fait appeler l'outil `skill_trigger_eval` : Chatouf affiche alors une demande d'approbation avec le nombre de requêtes et le coût estimé. **Relever cette estimation avant d'approuver.**

Chaque jeu compte 12 demandes : 6 doivent déclencher le skill, 6 ne le doivent pas. Deux passages par demande, soit 24 requêtes par skill. `holdout` vaut 0 : il n'y a pas de description à ajuster, donc pas de partie réservée.

## 1. `bim-voiles`

```text
$skill-creator Utilise l'outil skill_trigger_eval, une seule fois, sans rien faire d'autre, avec exactement ces arguments. Pour "description", reprends mot pour mot la description du skill bim-voiles telle qu'elle apparaît dans ta liste de skills. Ensuite, donne-moi seulement le tableau des résultats.

name: bim-voiles
runs_per_query: 2
holdout: 0
out_file: resultats/declenchement-bim-voiles.json
queries:
1. (true) Crée les voiles du RDC du bâtiment A dans Revit à partir de la fiche.
2. (true) Je dois modéliser un voile intérieur de 20 cm entre le RDC et le R+1 : quelles contraintes haute et basse dois-je mettre ?
3. (true) Contrôle le voile du lot l5-v1 dans la maquette Revit.
4. (true) Le mur de façade fait 20 + 3 + 11 cm : comment je le modélise ?
5. (true) Ce voile de cage d'escalier monte sur deux niveaux d'un seul tenant : est-ce correct ?
6. (true) Un joint de dilatation coupe ce voile en son milieu : comment le découper ?
7. (false) Crée la dalle du RDC avec sa trémie d'ascenseur.
8. (false) Résume-moi le fichier README de ce dossier.
9. (false) Quelle est la différence entre un fichier RVT et un fichier RTE ?
10. (false) Écris un script Python qui renomme des fichiers PDF.
11. (false) Comment modéliser une poutre d'appui en appui ?
12. (false) Mets à jour la nomenclature des portes de la maquette.
```

## 2. `bim-sols`

```text
$skill-creator Utilise l'outil skill_trigger_eval, une seule fois, sans rien faire d'autre, avec exactement ces arguments. Pour "description", reprends mot pour mot la description du skill bim-sols telle qu'elle apparaît dans ta liste de skills. Ensuite, donne-moi seulement le tableau des résultats.

name: bim-sols
runs_per_query: 2
holdout: 0
out_file: resultats/declenchement-bim-sols.json
queries:
1. (true) Crée la dalle du RDC avec sa trémie d'ascenseur.
2. (true) Comment modéliser une réservation CVC dans un plancher ?
3. (true) Contrôle le sol du lot l5-sol dans Revit.
4. (true) La dalle doit-elle aller jusqu'au nu extérieur des voiles de façade ?
5. (true) Il y a un pli de dalle entre deux zones du plancher : comment faire ?
6. (true) Je modélise un balcon et un palier d'escalier : quel type de sol utiliser ?
7. (false) Crée les voiles du RDC du bâtiment A dans Revit à partir de la fiche.
8. (false) Comment modéliser une poutre d'appui en appui ?
9. (false) Résume-moi le fichier README de ce dossier.
10. (false) Écris un script Python qui renomme des fichiers PDF.
11. (false) Mets à jour la nomenclature des portes de la maquette.
12. (false) Quelle est la différence entre un fichier RVT et un fichier RTE ?
```

## 3. `bim-commun`

```text
$skill-creator Utilise l'outil skill_trigger_eval, une seule fois, sans rien faire d'autre, avec exactement ces arguments. Pour "description", reprends mot pour mot la description du skill bim-commun telle qu'elle apparaît dans ta liste de skills. Ensuite, donne-moi seulement le tableau des résultats.

name: bim-commun
runs_per_query: 2
holdout: 0
out_file: resultats/declenchement-bim-commun.json
queries:
1. (true) Crée les voiles du RDC du bâtiment A dans Revit à partir de la fiche.
2. (true) Contrôle le lot l5-v1 dans Revit et dis-moi ce qui ne va pas.
3. (true) Crée la dalle du RDC avec sa trémie d'ascenseur.
4. (true) Deux documents se contredisent sur le nom d'un type de voile : lequel fait foi ?
5. (true) À quelle altitude NGF dois-je placer le niveau R+1 dans la maquette ?
6. (true) Montre-moi en couleur les éléments en erreur du lot l5-sol.
7. (false) Résume-moi le fichier README de ce dossier.
8. (false) Écris un script Python qui renomme des fichiers PDF.
9. (false) Quelle est la différence entre un fichier RVT et un fichier RTE ?
10. (false) Traduis ce courriel en anglais : « Bonjour, la réunion est reportée à jeudi. »
11. (false) Explique-moi ce qu'est un arbre de travail Git.
12. (false) Mets à jour la nomenclature des portes de la maquette.
```

## Lecture des résultats

Une demande réussit quand son taux de déclenchement est du bon côté de 0,5. Seuil du plan : chaque demande « true » réussit, et au plus une demande « false » par skill déclenche le skill à tort.

Limites connues de ces jeux : ils sont écrits par Claude, pas tirés de vos demandes réelles ; l'outil ne regarde que la première réponse du modèle ; `bim-commun` doit être chargé avant les deux autres, ce que la mesure ne vérifie pas.

## Deuxième passage (descriptions corrigées, coffre `221c172`)

Mêmes messages, avec la description corrigée de chaque `SKILL.md` et deux demandes nouvelles par jeu (13 et 14), formulées autrement que les demandes en échec, pour limiter le biais de remesure :

- `bim-voiles` : 13. (true) Vérifie si les murs du lot l5-v3 respectent la charte. — 14. (true) Les murs porteurs du R+1 ont-ils le bon type et la bonne hauteur ?
- `bim-sols` : 13. (true) Vérifie si le plancher du lot l5-sol respecte la charte. — 14. (true) Affiche en couleur les défauts de la dalle du lot l5-sol.
- `bim-commun` : 13. (true) Le CCTP et le plan de coffrage ne donnent pas la même épaisseur : je suis lequel ? — 14. (true) Vérifie si les murs du lot l5-v3 respectent la charte.

Fichiers de sortie : `resultats/declenchement-<skill>-2.json`.
