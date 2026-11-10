# Lot 4 — Dépouillement de l'essai sur le poste (2026-11-09)

Sources : `sorties/lot4-paquet-poste/Resultat/` (classeur, 4 captures, `Resultats_Lot4/`). Lot non conclu.

## Bilan

Classeur : 23 OK, 1 Échec (S11), 2 Sans objet. S9 est marqué OK, mais le rapport indique deux ÉCHEC.

| Scénario | Résultat | Preuve |
|---|---|---|
| 1. Lecture de départ | Réussi | `rapport.txt`, `contexte-depart.json` |
| 2. Voile extérieur | Réussi, conforme au relevé | `rapport.txt`, V5.png, relevés |
| 3. Voile intérieur, décalage −0,20 m | Réussi, 2,50 m | `rapport.txt`, relevés V6 et V7 |
| 4. Sol avec trémie | Réussi, 23 m², structurel, 2 boucles | `rapport.txt`, S4.png, S5.png (trémie traversante) |
| 5. Vérification manuelle | 12 relevés sur 12, conformes ; V2 et V3 réduits à « 0 » | Classeur |
| 6. Cinq refus | Réussi, aucune trace | `rapport.txt` |
| 7. Second envoi | Réussi, même identifiant | `rapport.txt` |
| 8. Autre fichier | Refus, réussi | `rapport.txt` |
| 9. Revit occupé | **Non concluant** | Voir ci-dessous |
| 10. Annulations refusées | Réussi : déplacement, Commentaires, élément supprimé | `rapport.txt` |
| 11. Annulation normale | **Échec partiel** : 2 voiles annulés, sol refusé | `rapport.txt`, S11.png |

Journal : aucune erreur de l'add-in, arrêt du serveur à 14:09:37. Le relevé après `Commit` n'a créé aucun faux écart.

## Écart 1 : annulation du sol refusée (S11)

`annuler_lot` sur `lot4-sol` : « Revit supprimerait aussi des éléments dépendants hors du lot. 4102168 : classe Element, catégorie sans catégorie. » Retour en arrière, rien de supprimé : la garde a fonctionné, mais elle est trop stricte. Le critère « annulation sans résidu » n'est pas atteint pour le sol. Types et niveaux finaux non comparés, le scénario s'étant arrêté. La nature de l'élément 4102168 reste inconnue.

## Écart 2 : scénario 9 non concluant

- **Première tentative (13:55) :** écriture acceptée, le voile `lot4-occupe-dialogue` a été créé en (0;9). Il reste visible sur S11.png. Cause la plus probable : Entrée pressée avant l'ouverture de la boîte, car la même boîte a bloqué la tentative suivante. Non démontré.
- **Seconde tentative (13:56-13:58) :** « Revit occupé », puis `rapport_lot` encore occupé : boîte sans doute encore ouverte. Résultat : ÉCHEC du script.
- **Mode édition :** non testé.

La maquette n'a pas été enregistrée : aucun résidu sur disque d'après le classeur (F1 OK, réponse Non).

## Réserves du lot 3 levées

`contexte-depart.json`, lu sur `ESSAI_LOT4`, copie de `ESSAI_LOT2` : `EC_DALLE_BA_23` présent (1 couche B25, 0,23 m), `EC_DALLE_DAP_16+5+2` lu à **3 couches** (0,02 ; 0,05 ; 0,16), identique à la capture du lot 3. 13 types de sols. La lecture correspond désormais au fichier affiché. La contradiction du lot 3 venait donc du contenu du fichier lu à ce moment.

## Manque pour conclure

Faire accepter à l'annulation les dépendants internes du sol, puis refaire sur le poste : `Reinitialiser`, S1 à S4, S9 (deux modes), S11. Nécessite une correction au-delà de la limite du workflow.

---

# Reprise du 2026-11-10 (correction 3)

Sources : `sorties/lot4-paquet-poste/Lot4_Reprise/Resultat/` (classeur, `Resultats_Lot4/`). Ni capture, ni journal, ni dossier `traces`. **Lot non conclu : l'annulation du sol n'a pas été tentée.**

## Déroulé reconstitué

| Heure | Fait | Résultat |
|---|---|---|
| 15:59 | `Reinitialiser`, puis installation net8 | Traces archivées (classeur, I1 et I2) |
| 16:04 à 16:08 | S1 à S4 | Réussis : voiles 4102028 et 4102029, sol 4102045 (23 m², 2 boucles), `rejeu: false`, aucun écart |
| 16:11 à 16:14 | S9 (4 fois), S11 (2 fois) | Arrêt du script avant tout appel : « Le scénario exige exactement un processus Revit » |
| 16:16 à 16:19 | S1, S2, S4, S1, S2 | S2 et S4 en ÉCHEC : `rejeu: true`, « Élément absent » |
| 16:23 | S9, modes dialogue et édition | Réussi : deux refus « Revit occupé », aucune trace ensuite |
| 16:24 | S11 | ÉCHEC : « Annulation refusée : éléments absents ou modifiés. Rien de supprimé. » (voile 4102028 absent) |

## Lecture

- **Cause des échecs de 16:16 et de S11 (déduite des JSON, non observée) :** Revit a été relancé entre 16:08 et 16:16 et `ESSAI_LOT4` rouvert sans les éléments créés, la maquette n'étant jamais enregistrée. Les traces de 16:06 et 16:08 étaient restées sur le disque : l'add-in a répondu par un rejeu, sans rien recréer, et le rapport a signalé à juste titre les éléments absents. `Reinitialiser` n'a pas été relancé après ce redémarrage.
- **Le refus de S11 est le comportement prévu** (élément absent, rien supprimé). Il ne dit rien de la correction 3 : S11 s'arrête au premier lot, le sol n'a pas été atteint.
- **Message de 16:11 :** le nombre de processus Revit n'était pas 1 (zéro ou plusieurs) ; lequel des deux, inconnu.
- **S9 :** contrôles automatiques réussis dans les deux modes, ce qui lève l'écart 2 de l'essai du 2026-11-09 côté script. L'absence de voile en (0;9)-(5;9) n'est pas confirmée par l'utilisateur ; le classeur porte « Échec » sur S9 alors que le rapport indique TERMINÉ.
- **`EC_DALLE_BA_23` présent : False** dans les trois lectures, alors qu'il était lu le 2026-11-09. La copie `ESSAI_LOT2` utilisée pour recréer `ESSAI_LOT4` ne le contient donc pas ; sans effet sur cet essai (sol en `EC_DALLE_BA_20`).
- **F3 en échec :** les deux commandes du guide ont été collées sur une seule ligne. Défaut du guide déjà noté ; journal et traces non récupérés.

## Constat nouveau (hors correction 3)

Si Revit est fermé sans enregistrer après une création, la trace survit aux éléments. Un nouvel envoi du même lot répond alors `etat: cree, rejeu: true` sans vérifier que les éléments existent (`TraiteurLot4.cs`, ligne 47) ; seul `rapport_lot` révèle l'absence, et `annuler_lot` refuse. Aucun doublon ni suppression, mais le lot reste bloqué jusqu'à une réinitialisation manuelle. À traiter avant le lot 7 ; aucune modification faite.

## Manque pour conclure

Dans une seule session Revit, sans la fermer : `Reinitialiser` (Revit fermé), ouvrir `ESSAI_LOT4`, S2, S3, S4, puis S11. Le paquet `Lot4_Reprise` reste valable.

---

# Essai sur le PC de développement, Revit 2027 (2026-11-10, D-036)

Sources : `sorties/lot4-local-2027/Resultats_Lot4/` (JSON, `rapport.txt`). Revit 2027.3 (build 27.3.0.28), compilation d'essai net10 issue des corrections 4 et 4b, fichier `ESSAI_LOT4.rvt` créé par l'utilisateur depuis `Exemple plans\Gabarit.rte`. Scénarios lancés par Claude, de 20:47 à 20:48, dans une seule session Revit.

| Scénario | Résultat |
|---|---|
| Chargement de l'add-in dans Revit 2027 | Réussi : serveur démarré à 20:40:52, aucune erreur au journal |
| 1. Lecture de départ | Réussi ; `EC_DALLE_BA_23` absent du gabarit |
| 2. Voile extérieur | Réussi, conforme au relevé, ID 4102048 |
| 3. Voile intérieur, décalage −0,20 m | Réussi, ID 4102049 |
| 4. Sol avec trémie | Réussi : structurel, 23 m², 2 boucles, ID 4102052 |
| 11. Annulation | **Réussi pour les trois lots** : disparition confirmée, second appel sans action, types et niveaux identiques à la lecture de départ |

**Annulation du sol :** elle aboutit pour la première fois dans Revit. Dépendant interne admis par la règle de la correction 3 : `4102062 : classe Element, catégorie sans catégorie`, de même nature que l'élément 4102168 observé sur Revit 2026. Sa nature exacte reste inconnue.

## Limites

- **Obtenu sur Revit 2027, pas sur Revit 2026.** La correction 3 n'a toujours pas abouti sur le poste 2026 (essai du 2026-11-10 interrompu avant le sol).
- **Aucune observation visuelle :** les éléments ont été créés puis annulés en moins d'une minute, sans relevé manuel ni capture ; la trémie n'a pas été vue en 3D sur 2027.
- Scénarios 5 à 10 non rejoués sur 2027. Fermeture sans enregistrement et contrôle final du modèle : à confirmer par l'utilisateur.

## Seconde passe sur Revit 2027 (2026-11-10, vers 20:53)

Traces archivées par `Reinitialiser` (Revit fermé, fichier non enregistré), Revit rouvert par l'utilisateur sur `ESSAI_LOT4.rvt`, scénarios lancés par Claude.

| Scénario | Résultat |
|---|---|
| 1. Lecture de départ | Réussi |
| 2. Voile extérieur | Réussi, ID 4102048 |
| 6. Cinq refus | Réussi : type absent, niveau absent, contour ouvert, type à plusieurs couches, trémie hors contour ; aucune trace pour les cinq lots |
| 7. Second envoi | Réussi : rejeu, même identifiant, aucune création annoncée |

Absence d'élément parasite après les refus : à confirmer à l'écran par l'utilisateur. Scénarios 5, 8, 9 et 10 non rejoués sur 2027 (réussis sur 2026, sauf réserves notées plus haut). Le voile `lot4-voile-ext` reste dans la maquette ouverte, non enregistrée.

**Observation de l'utilisateur (2026-11-10, Revit 2027 ouvert après la seconde passe) :** un seul voile de 5 m est visible. Aucun élément parasite après les cinq refus ni après le second envoi.
