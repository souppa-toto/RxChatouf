# Correction 2 — lot 7A, tâche 1 (dernière correction admise)

Lis d'abord la section « Passage 2 » de `docs/runs/2026-11-12-lot7-essai-complet/verdict-1.md` : résultats mesurés par Claude sur ton code. Python reste inaccessible chez toi : n'essaie pas de le lancer.

Bonne nouvelle : l'emprise par grille fonctionne (1 178,9 m² contre 1 134,7 m² attendus, 3 joints tracés, 11 s). Ne change pas la méthode. Corrige seulement les quatre points ci-dessous. C'est la dernière correction : si le résultat n'est pas atteint, l'utilisateur dessinera les sols à la main.

## 1. Découpe locale aux joints (cause principale)

`couper` refuse toute traversée à plus de deux intersections, or la droite d'un joint prolongée traverse plusieurs ailes du bâtiment. Remplace la découpe aux joints par une **découpe locale** :

- Depuis la `position` du joint, projetée sur la droite `trace`, avance dans chaque sens jusqu'à la **première** intersection avec le contour du sol qui contient cette position. Les deux points obtenus forment la corde du joint.
- Le sol n'est pas coupé par une ligne mais **arrêté au nu des deux voiles de joint** : retire du polygone la bande comprise entre les faces extérieures des deux voiles parallèles du joint (les deux voiles de 20 cm et l'espace entre eux), limitée à la corde. Réutilise `couper_chemin` : coupe le polygone par les deux droites des faces extérieures de la paire, chacune réduite à sa corde, puis écarte le morceau étroit du milieu (largeur inférieure à 0,5 m).
- Si la paire de voiles n'est pas connue (trace issue de l'ancienne règle), coupe par la seule corde de la trace avec `couper_chemin`.
- Les arêtes créées par ces coupes sont **recalées par construction** : elles ne comptent jamais comme non recalées.
- Attendu sur le vrai RDC : le grand sol de 964 m² et celui de 205 m² deviennent trois sols de l'ordre de 163, 451 et 474 m², plus la zone basse (point 2).

## 2. Zone basse cherchée dans tous les sols fermés

La recherche de la zone à −0,65 ne se limite plus aux sols `principal` : elle porte sur tout sol fermé (`principal` ou `a_confirmer`) qui contient le texte. Le morceau qui contient le texte devient `zone_basse` ; l'autre garde le classement du sol d'origine.

## 3. Recalage complet

Le grand sol garde 100 sommets et des arêtes non recalées. Après le recalage actuel :

- Toute arête non recalée de moins de 0,50 m comprise entre deux arêtes recalées est supprimée : le sommet devient l'intersection des droites des deux arêtes voisines, si elles ne sont pas parallèles à 2° près ; sinon garde l'arête.
- Fusionne les arêtes consécutives recalées sur des droites colinéaires (même face ou faces alignées à 1 cm et 2° près).
- Répète jusqu'à stabilité.
- Ajoute à chaque sol `aretes_non_recalees` : liste de `{debut, fin, longueur}` des arêtes encore non recalées, triée, vide pour un sol `principal`. Cela sert au diagnostic de Claude.

## 4. Baie de 2 m (test en échec)

`test_baie_deux_metres` donne 0 sol au lieu de 1 : la fermeture de rayon 1,60 m ne referme pas une baie de 2 m. Vérifie l'échelle de la transformée de distance chanfrein 3-4 (une cellule vaut 3 unités en ligne droite : le seuil en unités est `3 × rayon / pas`), et que la dilatation porte sur la distance aux cellules de mur et l'érosion sur la distance aux cellules libres après dilatation. Ne touche pas au test.

## Tests à ajouter

- Bâtiment en U avec un joint en double mur sur une seule aile, dont la droite prolongée recoupe l'autre aile : deux sols, seule l'aile du joint est coupée.
- Zone basse dans un sol `a_confirmer` : morceau `zone_basse` produit.
- Contour avec une petite arête de grille de 0,1 m entre deux arêtes recalées perpendiculaires : remplacée par le coin exact, sol `principal`.
- `aretes_non_recalees` vide pour un `principal`, non vide pour un `a_confirmer` dû au recalage.

## Critères d'acceptation (Claude les mesurera)

1. Tous les tests passent, y compris `test_baie_deux_metres`.
2. Vrai RDC : 96 voiles et 3 joints inchangés, 3 traces, au plus 15 groupes, moins de 60 s, **trois sols `principal` d'environ 163, 451 et 474 m² et une `zone_basse` d'environ 46 m², chacun à 1 % près**, ou, sinon, le résultat exact obtenu sans rien forcer.
3. Mêmes contraintes que le brief : bibliothèque standard, déterminisme, aucun fichier hors des cinq, rien hors du dépôt, aucune coordonnée réelle dans le code, les tests ou le README.

Dans ton résumé final, liste les points dont tu n'es pas sûr sans exécution. N'écris plus aucun fichier après ce résumé.

Ne lis pas et n'affiche pas `.env`. Termine par un résumé, les modifications, les résultats de tests et les problèmes rencontrés.
