# Verdict — lot 7A, tâche 1 (passage 1, 2026-11-13)

**À CORRIGER, et seuil d'arrêt du plan atteint** (plan d'implémentation, « Plus gros risque de 7A ») : les trois grands sols du RDC ne sont pas obtenus. Retour vers l'utilisateur avant toute correction.

## Déroulé

- Lancement 1 : Codex s'arrête sans rien écrire, il a cru devoir charger `/codex-workflow` lui-même (consigne de `CLAUDE.md` destinée à Claude).
- Lancement 2 (suite) : Python « Accès refusé » dans le bac à sable de Codex (connu depuis le lot 1). Seul `tests/test_sols.py` écrit.
- Lancement 3 (suite 2, effort élevé, sans exécution) : cinq fichiers écrits : `outil.py`, `sols.py` (créé), `README.md`, `test_lecture_plan.py`, `test_sols.py`. Aucun autre fichier touché.

## Contrôles de Claude

| Contrôle | Résultat |
|---|---|
| Tests du dépôt tels quels | 67 lancés, 2 erreurs : `test_sols.py` ligne 169, parenthèse non fermée (`SyntaxError`), qui fait aussi tomber `test_v2_determinisme_quatre_fichiers` |
| Même tests, copie avec la parenthèse ajoutée (scratchpad, dépôt intact) | **81 sur 81 réussis** |
| DXF réel du RDC | Code 0. **96 voiles et 3 joints : inchangés** (non-régression tenue). 31 extérieurs, 65 à confirmer |
| Sols du RDC | **21 sols, tous `a_confirmer`** ; 3 fermés ou partiels de 47,9, 54,1 et 38,0 m², les autres à 0 m² (2 ou 3 sommets). **Aucun sol `principal`, aucune `zone_basse`.** Référence : 163, 451, 474 m² et 46 m² |
| Joints du RDC | 1 tracé sur 3 (J0003, 4 voiles coupés) ; J0001 et J0002 sans trace |
| Groupes de doutes du RDC | **31 groupes** au lieu de 9 à 10 : chaque doute de sol a un motif propre, coordonnées incluses dans le texte |
| DXF réel du R+1 | Code 2, **0 voile** : en-tête `INSUNITS = 1` (pouces) alors que les coordonnées sont en mètres (même étendue que le RDC) ; l'outil classe le cas « bloquant », comme prévu au lot 1 |

## Causes

1. **Méthode des sols trop fragile pour ce plan** : l'enveloppe est construite à partir des seuls voiles classés `extérieur` (31 sur 96) ; les façades classées `à confirmer` laissent l'enveloppe ouverte partout. Le repli par voiles à confirmer ne ferme qu'un petit morceau.
2. **DXF du R+1 exporté avec une unité fausse** : défaut de la source, pas de l'outil.
3. Défauts simples : parenthèse ligne 169 ; motifs de doutes de sols non fixes.

## Constats sans effet bloquant

- Codex signale lui-même ses incertitudes : côté intérieur, enveloppes fragmentées, traversées concaves. Elles se sont avérées.
- Aucune lecture de `.env`, aucun commit, aucun fichier hors liste.

---

# Passage 2 — après la correction 1 (2026-11-13)

**À CORRIGER. Critère des sols toujours non atteint, mais causes précises et étroites.**

| Contrôle | Résultat |
|---|---|
| Tests | 88 lancés, **87 réussis**, 1 échec : `test_baie_deux_metres` (baie de 2 m non refermée, 0 sol au lieu de 1 ; Codex l'avait signalé) |
| Vrai RDC, durée | 11 s (seuil 60 s) |
| Voiles et joints | 96 et 3, inchangés |
| Traces de joints | **3 sur 3** (J0001, J0002, J0003) |
| Groupes de doutes | **10** (seuil 15) |
| Sols | 4 sols `a_confirmer` : **964,27 m² (100 sommets)**, 204,86 m² (38 sommets), 4,89 et 4,85 m². 47 petites composantes ignorées. Aucun `principal`, aucune `zone_basse` |
| Surface totale | **1 178,9 m² contre 1 134,7 m² dans la référence (+3,9 %)** : l'emprise est presque juste |

## Causes, lues dans `sols.py`

1. **Découpe aux joints jamais appliquée** : `couper` n'accepte qu'une traversée à exactement deux intersections. La droite d'un joint, prolongée d'un bord à l'autre d'un bâtiment en ailes, coupe le contour plus de deux fois : le polygone est rendu entier et classé `a_confirmer`.
2. **Zone basse jamais cherchée** : la recherche ne porte que sur les sols `principal` ; tous sont `a_confirmer`.
3. **Recalage incomplet** : des arêtes restent issues de la grille (100 sommets pour le grand sol), d'où `a_confirmer` partout.
4. Fermeture des baies : le rayon de 1,60 m ne referme pas une baie de 2 m entre deux voiles minces (test en échec) ; sans effet visible sur l'emprise réelle, mais à corriger.

Limite de corrections : la correction 1 était la seule prévue par l'utilisateur pour les sols ; le workflow en admet une seconde. Retour vers l'utilisateur.

---

# Passage 3 — après la correction 2 (2026-11-13)

**ÉCHEC sur les sols. Limite de deux corrections atteinte. Repli convenu avec l'utilisateur : sols tracés à la main.** Pas de revue Codex : le verdict n'est pas ACCEPTÉ.

| Contrôle | Résultat |
|---|---|
| Tests | 95 lancés, 94 réussis ; `test_baie_deux_metres` toujours en échec (Codex dit n'avoir rien trouvé à corriger) |
| Vrai RDC | 10 s ; 96 voiles, 3 joints, 3 traces, 10 groupes : inchangés et conformes |
| Sols | **2 sols `a_confirmer`** : 1 175,30 m² (133 sommets, 105 arêtes non recalées, 96,65 m) et 4,89 m². Total 1 180,19 m². **Plus aucune découpe** : la découpe locale aux joints n'a rien coupé, et le recalage a empiré (100 → 133 sommets) |

## Ce qui reste utilisable de la tâche 1

- Option `--etage`, `version_fiche: 2`, `niveaux` constants (EF-8).
- Traces des 3 joints et `voiles_coupes` sur le vrai RDC.
- `groupes_doutes` : 10 groupes au lieu de 177 doutes isolés.
- Lignes `groupe` du CSV, calque `JOINT_TRACE`.
- L'emprise totale par grille (1 180 m² contre 1 134,7 m², +4 %), utile comme contrôle grossier, pas comme contour.

## Ce qui ne l'est pas

- Les contours de sols : aucun n'est `principal`, aucun n'est utilisable pour créer un sol dans Revit.

## Leçon

Un algorithme géométrique écrit sans pouvoir être exécuté, sur un vrai plan, ne converge pas en deux corrections : chaque passe corrige à l'aveugle. Voir la mémoire « Codex sans Python ».
