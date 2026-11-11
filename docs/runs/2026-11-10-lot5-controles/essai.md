# Lot 5A — Dépouillement de l'essai dans Revit 2027 (2026-11-10 et 2026-11-11)

Sources : `sorties/lot5-local-2027/Resultats_Lot5/` (JSON, `rapport.txt`), hors dépôt. Revit 2027.3, compilation d'essai net10, fichier `ESSAI_LOT5.rvt` (copie de `ESSAI_LOT4.rvt`, jamais enregistré après sa création depuis `Gabarit.rte`). Scénarios lancés par Claude, gestes manuels faits par l'utilisateur. Une seule session Revit, démarrée à 21:43:24, sans erreur au journal.

## Résultats

| N° | Scénario | Résultat |
|---|---|---|
| 1 | Lecture de départ, `tools/list` | Réussi ; 40 types de murs à une couche lus |
| 2 | Création de cinq voiles (`l5-v1` à `l5-v5`) et d'un sol avec trémie (`l5-sol`) | Réussi : identifiants 4102048 à 4102052 et 4102055 |
| 3 | Contrôle sans rien toucher | **Aucune erreur, aucun élément hors lot.** Seul écart : `BIM-COM-001` en `a_reprendre` sur les six éléments (paramètre absent ou vide) |
| 4 | Sept gestes de l'utilisateur | Déclarés faits, sans réserve signalée |
| 5 | Nouveau contrôle | **Tous les verdicts attendus obtenus**, tableau ci-dessous |
| 6 | Vues de contrôle | Cinq vues créées (`CHATOUF_CONTROLE_l5-v1`, `-v2`, `-v4`, `-v5`, `-sol`) ; couleurs confirmées par l'utilisateur |
| 7 | Voile `l5-v6` demandé non structurel, puis contrôle | `BIM-VOI-002` en `erreur`, sans geste manuel |

### Scénario 5 : erreurs introduites

| Geste | Élément | Règle attendue | Classement obtenu |
|---|---|---|---|
| E1, type changé en `EC_VOILE_BA_16` | `l5-v1` | `DEM-TYPE` | erreur |
| E2, déplacé de 5 cm | `l5-v2` | `DEM-POSITION` | erreur |
| E3, supprimé | `l5-v3` | `DEM-PRESENCE` | erreur |
| E4, contrainte supérieure sur R+2 | `l5-v4` | `DEM-NIVEAU` et `BIM-VOI-003` | erreur, erreur |
| E5, sol rendu non structurel | `l5-sol` | `BIM-SOL-002` | erreur |
| E6, voile dessiné à la main | 4102461 | hors lot, total 1 | 1, classé `a_verifier` |
| T1, déplacé de 5 mm | `l5-v5` | `DEM-POSITION` conforme | conforme |

**Seuil du plan atteint :** cinq erreurs sur cinq classées `erreur`, voile ajouté signalé hors lot, déplacement sous la tolérance laissé conforme, aucune fausse alarme sur les éléments intacts.

## Passage écarté

Un premier lancement du scénario 5 a eu lieu avant que les gestes soient faits : Claude avait pris un « ok » de l'utilisateur pour une confirmation. Tous les éléments y étaient intacts, donc tous les verdicts d'erreur « ÉCHEC ». Ce passage figure dans `rapport.txt` et ne compte pas. Il montre au passage qu'un contrôle répété sur des éléments intacts ne signale rien.

## Limites

- **Couleurs constatées par l'utilisateur le 2026-11-11 :** il confirme que les couleurs des cinq vues correspondent (rouge pour `l5-v1`, `l5-v2`, `l5-v4` et le sol ; bleu pour `l5-v5` ; orange pour le voile dessiné à la main). Aucune capture d'écran. Revit a ensuite été fermé sans enregistrer, selon l'utilisateur.
- **Gestes non vérifiés un à un :** leur exécution est déduite des résultats du contrôle ; la valeur exacte des déplacements (5 cm, 5 mm) repose sur la saisie de l'utilisateur.
- **Non essayés :** avertissement Revit sur un élément (`REV-AVERT`), type à plusieurs couches après création (`BIM-VOI-001`, `BIM-SOL-001`), attache (`BIM-VOI-004`), trémie supprimée de l'esquisse (`BIM-SOL-003`), sommet de sol déplacé (`DEM-CONTOUR`), élément illisible, maquette avec de nombreux éléments hors lot. Ces cas ne sont couverts que par les tests sans Revit.
- **Revit 2027 seulement** (D-036). **Aucune revue Codex** du lot 5A à cette date (`revue.md`).
- Le contrôle compare à la demande, pas au plan.

---

# Essai de contrôle après la correction 1 (2026-11-11)

Version corrigée installée à 10:47, Revit rouvert par l'utilisateur sur `ESSAI_LOT5.rvt` (toujours vierge), serveur démarré à 10:49:32. Résultats : `sorties/lot5-local-2027/Resultats_Lot5/` ; ceux du premier essai sont dans `Resultats_Lot5_essai1/`.

| Scénario | Résultat |
|---|---|
| 1. Lecture de départ, `tools/list` | Réussi |
| 2. Création de cinq voiles et d'un sol avec trémie | Réussi |
| 3. Contrôle sans rien toucher | Aucune erreur, aucun élément hors lot : les éléments créés sont bien reconnus par identifiant et `UniqueId` |
| 7. Voile `l5-v6` demandé non structurel | `BIM-VOI-002` en `erreur` |
| Voile dessiné à la main par l'utilisateur, puis contrôle des six lots | **Exactement un élément hors lot (4102114)** dans les six réponses ; aucune erreur sur les six éléments intacts ; `l5-v6`, créé par l'outil, n'est pas compté hors lot |

Le contrôle des six lots a été lancé par le scénario 5 du script, dont le tableau de verdicts attend les sept gestes du premier essai : son « ÉCHEC » final est sans objet ici, seules les réponses JSON sont lues.

**Non rejoués avec la version corrigée :** les gestes E1 à E5 et T1, les vues en couleur. Les règles correspondantes n'ont pas été modifiées par la correction 1, sauf `BIM-VOI-003` (E4) et `DEM-CONTOUR`, vérifiées par les tests sans Revit seulement. Le cas d'un voile traversant un niveau par son décalage et celui d'un contour de mêmes sommets et de forme différente n'ont pas été essayés dans Revit.
