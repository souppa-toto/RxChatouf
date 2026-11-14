# Revue finale — tâche 4 (2026-11-14), faite par Claude

**Revue faite par Claude, sur autorisation exceptionnelle de l'utilisateur** (« pour cette fois je t'autorise à faire toi-même la revue »), Codex étant indisponible jusqu'à 23:53. Revue statique du diff et des nouveaux fichiers ; les tests avaient été lancés au passage 1 de `verdict-4.md`.

**Verdict : `needs-attention`, livraison suspendue.**

| # | Gravité | Constat | Où | Effet |
|---|---|---|---|---|
| 1 | Haut | La relecture des voiles avant les sols compare **tous les paramètres modifiables** au relevé de création (`ComparaisonLot.Ecarts` sur les `param_*`). Renseigner `086EC_Clef ModeConstructif`, que le contrôle demande (BIM-COM-001, `a_reprendre`), ou une marque, fait refuser tout le lot de sols pour « voile modifié ». | `TraiteurLot7.RelireVoiles` | Chaîne voiles → sols bloquée dans l'usage normal. À limiter à la géométrie : axe, type et épaisseur, niveaux, décalages. Ambiguïté du brief (« modifié »). |
| 2 | Moyen | Les parties écartées par le seuil d'aire (1 m²) ou de largeur (0,50 m) disparaissent **sans signal**, y compris les morceaux découpés par une zone ou une trémie. Une limite de zone tracée à quelques centimètres d'un nu laisse une bande de dalle manquante sans constat. | `ContoursSols.Calculer`, lignes 43 et 75 | Trou dans la dalle invisible. À signaler (réponse, trace, constat `a_verifier`). |
| 3 | Moyen | `PreparerSol` est appelé dans chaque transaction (préparation différée) : un type de sol ou un niveau absent fait refuser chaque sol un par un, la trace passe à `cree_partiel` avec 0 élément et bloque toute nouvelle tentative (« Trace déjà présente ») tant que le rejeu vérifié (tâche 5) n'existe pas. | `TraiteurLot7`, préparation des sols | Impasse après une simple faute de nom. Préparer type et niveau avant la transaction, comme pour les voiles. |
| 4 | Moyen | Une cage fermée par une façade (trois voiles de cage contre un voile extérieur) ne donne **aucune trémie** : le graphe des cages ignore les voiles extérieurs. Les extrémités libres sont signalées (`SOL-OUVERT`), rien n'est inventé. | `ContoursSols.Calculer`, ligne 41 | Cas fréquent dans les bâtiments. Choix à faire par l'utilisateur. |
| 5 | Bas | Deux bords voisins colinéaires d'épaisseurs différentes : le sommet est pris au milieu, d'où un petit biais au lieu d'un ressaut. | `ContoursSols.Decaler` | Écart de quelques centimètres au changement d'épaisseur. |

Points vérifiés sans constat : garde EF-11 des sols (quatre lots, même document, même empreinte, éléments conformes à la fiche), zones limitées au niveau bas, décalage absolu de la zone, faces au nu intérieur orientées, trémies emboîtées, ponts écartés, décalage du sol posé et vérifié, contrôle des sols manquants et des extrémités libres.

**Suite :** les cinq constats ont été corrigés par Claude (D-063), voir `verdict-4.md`, passage 2. Pas de revue indépendante après correction.
