# Verdict — lot 7A, tâche 1 reprise (plan version 2), passage 1 (2026-11-13)

**À CORRIGER.** La généralité, les joints et la fusion des baies sont bons ; les cages et la limite de niveau ne sont pas trouvées sur le vrai plan, pour des raisons précises.

## Déroulé

Lancement à 20:2x, interrompu par la limite d'usage de Codex ; reprise automatique à 20:51 (`codex-tache1-v2b.log`), fin sans erreur. Cinq fichiers : `outil.py`, `sols.py` (devenu la géométrie des joints, baies, cages et limites), `README.md`, `test_lecture_plan.py`, `test_sols.py`.

## Contrôles de Claude

| Contrôle | Résultat |
|---|---|
| Tests | **81 sur 81** |
| Valeurs du bâtiment A dans le code, les tests, le README | **Aucune** (recherche des calques, altitudes et noms de niveaux) |
| Sans `--config` | Code 2, message clair |
| Vrai RDC, configuration écrite par Claude dans `sorties/lot7-fiches/config-batiment-a.json` | 9 s, code 0 |
| Joints | **3 tracés sur 3** |
| Voiles après fusion | **69 voiles, 458,0 m** (lot 1 : 96 voiles, 443,5 m ; référence : 95 murs, 506,4 m). 19 voiles réunis à travers 27 baies |
| Groupes de doutes | 10 |
| Cages proposées | **1**, « indice unique », 6,6 m², sans texte ni dessin ; ce n'est pas la cage d'ascenseur |
| Limites de niveau proposées | **0** |
| Non-régression sans fusion (`longueur_max_baie` 0,001) | 94 voiles au lieu de 96, même longueur 443,5 m ; doutes « Plan d'extrusion » publiés : 10 au lieu de 4, pour le même nombre d'entités écartées (44) |

## Analyse du plan réel

- **Aucun texte de cote signé** dans le DXF du RDC : la zone à −0,65 n'est pas écrite sur ce plan (elle venait des coupes, des façades et de l'architecte, D-046). La règle « limite proposée près du texte » ne peut donc rien trouver ici. **Question à l'utilisateur.**
- **Ascenseur** : un bloc nommé `ascensseur` existe, mais aucun anneau de voiles ne l'entoure dans la fiche : la cage a une ouverture de porte, donc l'anneau n'est pas fermé.
- **Escalier** : les textes `1` à `10` alignés sont vraisemblablement la numérotation des marches ; le dessin d'escalier n'est pas reconnu par la règle des traits parallèles.
- **Longueur** : il manque encore environ 48 m de voiles par rapport à la référence (−9,6 %). Limite connue du lot 1 (environ 30 m d'axes manquants), aggravée ou non selon le découpage ; à suivre, elle pèse sur le seuil d'exactitude de 90 %.

## À corriger (correction 1, après la réponse de l'utilisateur sur la limite)

1. Anneau de cage fermé malgré une ouverture de porte (écart d'au plus 1,30 m, réglable).
2. Indices de cage : nom de bloc par sous-chaîne insensible à la casse (déjà prévu, à vérifier sur `ascensseur`) ; bloc situé dans l'anneau ou à moins de 1 m ; suite de nombres entiers consécutifs alignés comme dessin d'escalier.
3. Non-régression : retrouver 96 voiles sans fusion, et 4 doutes « Plan d'extrusion » publiés comme au lot 1, ou expliquer l'écart.
4. Source de la limite de niveau : selon la décision de l'utilisateur.

---

# Passage 2 — après la correction 1 (2026-11-13)

**ACCEPTÉ avec réserves.**

| Contrôle | Résultat |
|---|---|
| Tests | **90 sur 90** |
| Vrai RDC avec fusion | 71 voiles, 458,0 m ; 3 joints tracés ; 9 groupes de doutes |
| Vrai RDC sans fusion | **96 voiles, 443,5 m** : identique au lot 1 |
| Doutes « Plan d'extrusion » : 10 au lieu de 4 | Expliqué : la `zone_utile` par défaut n'est plus celle du bâtiment A (règle de généralité, D-052) ; mêmes 44 entités écartées |
| Cages | **0** sur le vrai plan |
| Valeurs du bâtiment A dans le code | Aucune |

## Pourquoi 0 cage est accepté

Le bloc `ascensseur` est dans l'angle de deux voiles de façade (V0034 et V0038) ; les autres voiles de la cage ne figurent pas parmi les voiles lus : ils ne sont pas sur le calque de structure ou ne sont pas appariés par la lecture du lot 1. Aucune règle de cage ne peut former un anneau absent de la fiche. La logique des cages (porte, bloc, numéros de marches) est prouvée par les tests synthétiques seulement. **Sans effet sur ce RDC : la référence n'a aucune trémie (D-049).**

## Réserves

1. Cages non détectées sur le vrai plan, faute de voiles lus autour ; à revoir avec le chantier de lecture des plans.
2. Environ 48 m de voiles manquent par rapport à la référence (458 contre 506 m), limite connue du lot 1 ; elle pèse sur le seuil d'exactitude.
3. Limite de la zone basse : à tracer par l'utilisateur (D-056) ; lecture par la tâche 2.

---

# Passage 3 — après la correction 2 (2026-11-13, 21:49)

**ACCEPTÉ, revue limitée en attente.** Codex a écrit les trois corrections et leurs tests (fichiers modifiés à 21:45), puis s'est arrêté sur sa limite d'usage avant son résumé (« try again at Nov 14th, 2026 1:52 AM », `codex-correction2-v2.log`).

| Contrôle | Résultat |
|---|---|
| Tests | **95 sur 95** |
| Joint sans trace | Garde présente dans `fusionner_baies` : refus si un repère de joint est près de l'intervalle, avec ou sans trace |
| Cage adossée à une façade | `portions_bord` et `borde_cage` présents ; test `test_cage_facade_continue_portions_et_csv` |
| Limite dans une polyligne partiellement utilisée | Test `test_limite_polyligne_partiellement_utilisee_par_voile` |
| Vrai RDC avec fusion | 71 voiles, 458,0 m, 3 joints tracés : **inchangé** |
| Vrai RDC sans fusion | 96 voiles, 443,5 m : **inchangé** |

Limite de corrections atteinte. La revue limitée de Codex sur ces trois points est à lancer dès que Codex est de nouveau disponible.
