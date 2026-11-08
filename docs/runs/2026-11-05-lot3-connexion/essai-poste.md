# Lot 3 — Dépouillement provisoire de l'essai sur le poste (2026-11-08)

Sources : `sorties/lot3-paquet-poste/Resultat/` (classeur, 10 captures, `Resultats_Lot3/`). Comparaison faite par Claude avec `lire_contexte.json`. Lot non conclu.

## Bilan du classeur

30 étapes : 25 OK, 4 Sans objet, 1 sans statut (B2), 0 Écart, 0 Échec. Relevés : 9 sur 9 remplis. Le classeur a été recalculé par Excel sur le poste, avec les bons comptes.

Poste : Windows 11, Revit 2026.5 (26.5.0.55, 20260731_1210), variante net8.

## Confirmé par une preuve écrite ou une capture

| Point | Résultat | Preuve |
|---|---|---|
| Add-in .NET 8 chargé par Revit 2026.5 | Oui, net10 non nécessaire | `rapport.txt`, A3, JSON |
| Écoute | 127.0.0.1 seulement, processus Revit | `rapport.txt` |
| Refus | Sans jeton 401, mauvais jeton 401, origine extérieure 403 | `rapport.txt` |
| Protocole | `initialize` 2025-06-18, `tools/list` : `lire_contexte` seul | `rapport.txt` |
| Lecture | 339 ms, 17 743 caractères, `isError=False` | `rapport.txt` |
| Stabilité | 20 lectures identiques, 131 à 207 ms, moyenne 147 ms | `rapport.txt` |
| Chatouf | Badge Prêt, 1 outil, environ 61 jetons, lecture seule | B3, B4 |
| Jeton et `mcp.json` | Présents et corrects, valeur non affichée | `rapport.txt`, B1 |
| Maquette non modifiée au moment de la lecture | `modifie: false` | JSON |
| Revit occupé | Réponse « Revit occupé » en 30 062 ms | D3 |

## Comparaison des relevés avec l'add-in

| N° | Revit (utilisateur) | Add-in | Résultat |
|---|---|---|---|
| R1 | 48,80 m | 48,8 | Identique |
| R2 | Type Standard - NGF | Type présent dans la liste | Cohérent ; le JSON ne dit pas quel type porte chaque niveau |
| R3 | Point de topographie | Standard - NGF : `partage` | Identique |
| R4 | Point de base 0, topographie 0 | 0 et 0 | Identique, mais non discriminant : tout vaut 0 |
| R5 | `EC_DALLE_BA_23` : 1 couche, 23 cm | **Type absent** (12 types lus, pas de troncature) | **Contradiction** |
| R6 | `EC_DALLE_DAP_16+5+2` : 3 couches, 23 cm | 2 couches (0,07 B25 et 0,16 Béton Préfabriqué), 0,23 m | Épaisseur identique, **couches différentes** |
| R7 | `EC_VOILE_BA_20` : 1 couche, 20 cm | 1 couche, 0,20 m | Identique |
| R8 | Sans objet | `valeurs: []` | Non vérifiable |
| R9 | Je ne sais pas | Aucune nomenclature de clés trouvée, `liaison: occurrence` | Non vérifiable |

R5 et R6 sont sans capture : les fichiers `R5.png` et `R6.png` ne sont pas dans le dossier. La cause n'est pas établie. Le lecteur prend tous les `FloorType` sans filtre, et l'extraction de la brique 5 ne trouvait pas non plus `EC_DALLE_BA_23`.

## Déclaré OK, sans preuve écrite

- **D4 et F2 :** `rapport.txt` s'arrête à la section `Controler` (16:59:04). Les sections `Occupe` et `Port` sont absentes, alors que D3 date de 17:16.
- **F3 :** `journal-final.log` absent, étape marquée Sans objet. La commande du guide visait `..\Resultats_Lot3`, alors que le paquet était dans `Bureau\Revit chatouf\` et les résultats dans `Bureau\Resultats_Lot3`. Défaut du guide. Le journal copié s'arrête donc à 16:38:56 : l'arrêt propre du serveur en fin d'essai n'est pas confirmé.
- **A2, C4, C1 :** déclarés OK, sans capture (A2 prévue).

## Non testé

- Conversation réelle dans Chatouf où un modèle appelle `lire_contexte`. B4 ne fait que la connexion et la liste d'outils.
- Variante net10.
- Valeurs de `086EC_Clef ModeConstructif` : sans effet sur la suite immédiate, Chatouf ne remplit pas ce paramètre (cadrage).

## Remarques pour la suite

- `famille_pli` renvoie 17 résultats, tous sans rapport (`Rempli`, `remplissage`, `APPLIQUE`). Conforme au brief, mais du bruit à chaque appel. Aucune famille `PLI DE DALLE`, comme en D-028.
- 17 743 caractères par lecture : environ 5 000 à 7 000 jetons (estimation, non mesurée).
- Journal du 2026-11-06 : démarrage à 17:14:34 sans arrêt noté. Séance antérieure à cet essai, cause inconnue.

## Compléments reçus le 2026-11-08 à 18:13

- **`sol-23.png` :** `EC_DALLE_BA_23` existe, 1 couche Structure en B25, 0,23 m. Le relevé R5 est confirmé.
- **`DAP 16-5-2.png` :** 3 couches Structure, B25 0,02 m, B25 0,05 m, Béton Préfab 0,16 m, total 0,23 m. Le relevé R6 est confirmé.
- Les captures ne montrent pas le nom du fichier ouvert.
- **Contradiction maintenue.** La lecture de 16:59 ne contient pas `EC_DALLE_BA_23` et donne pour la DAP B25 0,07 m puis 0,16 m. Or 0,02 + 0,05 = 0,07, avec le même matériau et la même fonction.
- **Deux explications restent possibles, non départagées :** la lecture de 16:59 portait sur une autre version du fichier, ou l'add-in lit mal (deux couches voisines identiques fusionnées, type de sol manquant). La fusion et l'absence d'un type par l'API ne sont pas documentées à notre connaissance ; rien n'est vérifié.
- **`journal-final.log` :** aucune erreur de l'add-in sur toute la période, serveur arrêté proprement à 17:36:37. Cet arrêt appuie F1 et F2 sans prouver la libération du port.
- **`rapport.txt` :** inchangé (16:59:04), sections `Occupe` et `Port` toujours absentes. D4 reste sans preuve écrite.

## Manque pour conclure

Une nouvelle lecture avec Revit ouvert sur le fichier où `EC_DALLE_BA_23` est visible, le nom du fichier étant capturé en même temps. Si le type apparaît, la lecture est juste et le fichier de 16:59 était différent. S'il reste absent, le défaut est dans l'add-in.

## Relecture du 2026-11-08 à 18:27 : non concluante

- `lire_contexte.json` (94 octets) contient seulement « Revit occupé ». `capture page revit.png` montre Revit en mode d'édition (« Modifier | Créer un contour du sol »), ce qui bloque la lecture. L'add-in a réagi comme prévu.
- La capture confirme que le fichier ouvert est `ESSAI_LOT2.rvt` et que `EC_DALLE_BA_23` y figure.
- `rapport.txt` de ce dossier date encore de 16:59:04. Quand Revit est occupé, les 20 lectures attendent 30 s chacune, soit environ 10 minutes avant l'écriture du rapport : il a sans doute été copié avant.
- **Indice nouveau :** Revit liste 12 types de sols, la lecture de 16:59 aussi. Seule différence : `EC_DALLE_BA_23` à la place de `Béton - 300 mm`. Avec les couches de la DAP, cela orientait vers un contenu de fichier différent à 16:59. **Hypothèse infirmée par la relecture de 18:35, ci-dessous.**

## Relecture valide du 2026-11-08 à 18:35 (dossier `Relecture 2`)

- **Résultat :** `isError=False`, 17 742 caractères, 187 ms, puis 20 lectures identiques (107 à 207 ms, moyenne 131 ms). Titre `ESSAI_LOT2`, 48 murs, 12 sols, 18 niveaux.
- **Même contenu qu'à 16:59 :** mêmes noms de murs, de sols et de niveaux, mêmes valeurs de murs, mêmes identifiants de sols. Seul `modifie` passe à `true` (un caractère de moins). Cause probable : l'esquisse de sol commencée puis annulée, la lecture n'écrivant rien.
- **La contradiction persiste, à quelques minutes d'intervalle sur le fichier affiché :** `Béton - 300 mm` (id 77507) au lieu de `EC_DALLE_BA_23`, et DAP à 2 couches au lieu de 3. L'hypothèse d'une version différente à 16:59 est écartée, sauf si un second document était ouvert dans Revit.
- **Vérification de l'utilisateur :** `Béton - 300 mm` existe bien dans l'Arborescence, catégorie Fondation. Sa présence dans la lecture n'est donc pas une anomalie, et l'échange « 12 types contre 12 » relevé plus haut était une coïncidence : Revit a 12 types sous Sols › Sol, plus celui-ci. **Restent seulement deux écarts :** `EC_DALLE_BA_23` manque, seul des 12 types de Sols › Sol, et la DAP est lue à 2 couches. Présence d'un second document : non renseignée.
- **Cause inconnue.** Conséquence : la liste des types de sols de `lire_contexte` n'est pas fiable sur ce fichier tant que ce point n'est pas résolu.
- **Section `Controler` de 18:34:32 :** `ATTENTION` et `ÉCHEC` attendus. La première lecture a reçu « Revit occupé », donc les 6 lectures réussies après la sortie de l'esquisse diffèrent de cette référence. 14 lectures à environ 30 s, puis 6 lectures rapides : la lecture repart seule à la fin du mode d'édition, sans redémarrage.
- **`rapport.txt` du poste :** trois sections `Controler`, aucune `Occupe` ni `Port`. Ces deux actions n'ont donc pas écrit leur rapport : D4 et F2 restent sans preuve écrite (D3 prouvée par capture).

## Diagnostic du 2026-11-08 à 19:03 (dossier `Diagnostic`, D-031)

- **Document lu :** un seul dans le Revit interrogé, `C:\Users\tmeniai\Desktop\Revit chatouf\ESSAI_LOT2.rvt`, actif, non lié, non modifié, sans partage de projet.
- **`EC_DALLE_BA_23` :** absent des trois collectes et de la recherche sur tous les types du document (`recherche_noms` : seule la DAP). Le filtre de `types_sols` n'est donc pas en cause. `OfClass(FloorType)` donne 12 types, soit 11 en catégorie Sols et `Béton - 300 mm` (famille Radier, Fondations).
- **DAP :** `GetLayers()` et les accesseurs par index concordent : 2 couches, B25 0,07 m et Béton Préfabriqué 0,16 m. `StructuralMaterialIndex` vaut 0 (B25), alors que la capture coche « Matériau structurel » sur Béton Préfab. Une simple fusion de couches n'expliquerait pas ce changement. L'add-in restitue ce que l'API donne : aucun indice de défaut de lecture.
- **À noter :** `rapport.txt` indique 2 processus Revit à 19:03, on ne sait pas lequel a été interrogé, celui qui détient le port. Le passage du 18:27 à 18:35 reste à expliquer : 1 seul processus, et la capture de 18:31 montrait `EC_DALLE_BA_23`.
- **Réponse de l'utilisateur :** `EC_DALLE_BA_23` n'était pas présent dans ce fichier, il l'a ajouté. La lecture était donc juste sur ce type. Moment de l'ajout et enregistrement non précisés ; pas de relecture après l'ajout. Les 3 couches de la DAP sur la capture restent non expliquées. Synthèse : `rapport-lot3.pdf`.
