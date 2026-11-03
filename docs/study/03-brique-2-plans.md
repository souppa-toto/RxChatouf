# Brique 2 — Lecture et interprétation des plans (notes de travail, non validées)

Date : 2026-11-01, complété le 2026-11-02. **Les DXF ont été lus le 2026-11-02** : constats et recommandation dans `03-brique-2-synthese.pdf`, en attente de validation. Scripts de mesure : `03-brique-2-scripts/` (exploration, sans revue ni tests ; le contrôle des niveaux de `dxf_checks.py` apparie au plus proche et donne de fausses contradictions : faire foi à `dxf_levels.py`). Les sections ci-dessous datent d'avant cette lecture.

Niveaux de preuve : voir `02-brique-1-connexion.md`, plus `MESURÉ` pour ce que Claude a relevé directement dans les fichiers.

## Besoin (extrait du cadrage validé)

- Identifier voiles, sols, poteaux et poutres du RDC du bâtiment A, avec position et dimensions.
- Détecter la couche de structure d'un mur ; en cas d'échec ou de doute, poser la question.
- Rapprocher plans et façades pour les niveaux, que l'utilisateur confirme de préférence.
- Signaler contradictions et manques, sans jamais inventer.
- Séparer ce qui relève d'outils déterministes et ce qui demande une interprétation par IA.

## Constats sur ce PC

| Constat | Niveau |
|---|---|
| Aucun outil de lecture DWG trouvé : `dwgread`, `dwg2dxf`, `ODAFileConverter`, `accoreconsole`, et pas de dossier Autodesk ou ODA dans `C:\Program Files` | `MESURÉ` |
| Python est présent, sans `ezdxf`, `fitz`, `pdfplumber`, `numpy` ou `cv2` | `MESURÉ` |
| Les 14 DWG contiennent un petit aperçu PNG (environ 1 à 2 Ko) | `MESURÉ` |
| Tailles : `BON-A-RDC` 345 Ko ; `BON-B-RDC` 792 Ko ; `BON--R+2` 1,1 Mo ; façades 108 à 176 Ko | `MESURÉ` |

## Ce que montrent les aperçus (faible résolution, à confirmer)

- `BON-A-RDC` : titre lisible « PLOT A : RDC », plan en couleurs, ailes non alignées sur les axes du dessin.
- `BON-A-FAC-SUD EST` : façade en couleurs, avec à droite des traits qui pourraient être des repères de niveaux.

**Limites :** ces images ne permettent de lire ni les calques, ni les cotes, ni les poteaux et poutres. Aucune conclusion sur la qualité du plan.

**Point de vigilance (`DÉDUCTION`) :** si le bâtiment n'est pas aligné sur les axes, une méthode qui supposerait des murs horizontaux et verticaux échouerait.

## Outils de lecture DWG

| Outil | Ce qui est établi | Niveau | Réserve |
|---|---|---|---|
| Export DXF depuis AutoCAD ou un autre logiciel | Texte lisible sans bibliothèque | `EXPERTISE` | Présence d'AutoCAD sur le poste Eiffage non confirmée |
| ODA File Converter + `ezdxf` | Conversion DWG vers DXF, R2018 (AC1032) prise en charge par l'extension | `SOURCE` | Conditions d'utilisation non trouvées sur la page lue ; un tiers le dit gratuit pour un usage personnel. `ezdxf` signale un risque à lancer un programme externe |
| LibreDWG | Lecture jusqu'à r2018 annoncée à 99 %, manuel 0.13.3 | `RECOUPÉ` | Licence GPLv3 à vérifier sur la source |
| AutoCAD Core Console | Sans interface, avec scripts et API .NET | `RECOUPÉ` | Suppose AutoCAD ; blocage signalé sur 2026 par un tiers |
| Revit, DWG importé | Lignes et calques accessibles par la géométrie de l'import | `RECOUPÉ` | Texte non clairement accessible ; forums de 2019 à 2021 ; Autodesk y conseille AutoCAD .NET ou RealDWG |

## Recherche sur la fiabilité

| Source | Constat | Niveau |
|---|---|---|
| FloorplanVLM (arXiv 2602.06507) | 92,52 % d'IoU sur les murs extérieurs, sur images et non sur DWG | `RECOUPÉ` |
| He Zhang (arXiv 2608.25608) | Sur images : le meilleur mode de lecture dépend des données. La mesure du coût de correction humaine est intéressante pour nos critères | `SOURCE`, résumé seulement |
| Article HKU 2019 | Classement des calques par leur contenu, plutôt que par leur nom : environ 95 % sur 70 dessins | `RECOUPÉ` |
| Article technique sur les plans CAD | Doublons, micro-segments et noms de calques incohérents sont fréquents | `RECOUPÉ`, non évalué |

**Lacune :** aucune étude trouvée sur un modèle d'IA lisant directement un DWG ou un DXF, ni sur la détection de la couche de structure.

**Conséquence provisoire (`DÉDUCTION`) :** un DWG vectoriel donne des coordonnées exactes. Reconnaître une image serait donc une perte de précision. L'IA servirait plutôt à interpréter calques, textes et cas ambigus. À confronter au contenu réel.

## Autres limites

- Le résumé d'une recherche de la brique 1 signale une consigne cachée sur une page du Dynamo Primer : sans suite, voir `02-brique-1-connexion.md`.
- Pages lues à travers un outil de synthèse, sans relecture intégrale.

## Sources

- [ezdxf, extension odafc](https://ezdxf.readthedocs.io/en/stable/addons/odafc.html) · [ODA File Converter](https://www.opendesign.com/guestfiles/oda_file_converter) · [Comparatif tiers citant ODA](https://github.com/zheimr/DWG-to-DXF-Converter)
- [Manuel LibreDWG](https://www.gnu.org/software/libredwg/manual/html_node/Overview.html) · [LibreDWG, Wikipédia](https://en.wikipedia.org/wiki/LibreDWG)
- [Core Console, forum Autodesk](https://forums.autodesk.com/t5/net-forum/net-core-interop-2025-standalone-command-line-executable/m-p/13821119) · [dcc-mcp-autocad](https://pypi.org/project/dcc-mcp-autocad/)
- [Forum : données d'un DWG lié](https://forums.autodesk.com/t5/revit-api-forum/how-to-extract-infomation-from-importance-of-dwg-linked-into/m-p/7057575) · [Géométrie DWG visible](https://jeremytammik.github.io/tbc/a/1653_dwg_layer_visible.html)
- [FloorplanVLM](https://arxiv.org/abs/2602.06507) · [He Zhang](https://arxiv.org/abs/2608.25608) · [Article HKU](https://hub.hku.hk/handle/10722/277922) · [Murs et portes en CAD](https://indoor-mapping-wayfinding.pages.dev/automated-floor-plan-parsing-vectorization/wall-door-detection-algorithms/automating-wall-and-door-detection-in-cad/)

## Questions à discuter, une à la fois

1. Accès au contenu des DWG : **option A retenue par l'utilisateur (2026-11-01)** : export DXF ASCII par ses soins vers `Exemple plans\DXF`. Rien à installer. **Reçu le 2026-11-02 :** 11 DXF du bâtiment A (RDC, R+1, R+2, toiture, 7 façades), tous lus.
2. Plans de structure du bâtiment A disponibles (poteaux, poutres, dalles) ? **Réponse de l'utilisateur (2026-11-02) : non. Les essais porteront sur les voiles et les sols seulement.**
3. Mur extérieur 20 + 3 + 11 cm sur `BDA-Structure` : le 20 cm est-il bien la structure ? **Réponse de l'utilisateur (2026-11-02) : oui, le voile est la couche de 20 cm.** Le 3 cm et le 11 cm ne sont pas modélisés comme voile. Rôle exact de ces deux couches non confirmé.
4. `EST-PIGNION` à 60 cm des 6 autres façades (RDC −0,35 contre −0,95) : erreur ou autre niveau ? **Réponse de l'utilisateur (2026-11-02) : ne sait pas. Point ouvert, à confirmer avant de modéliser le RDC.**
5. Série −0,65, +3,40, +6,00, +6,30 sans étiquette : à quoi correspond-elle ? **Réponse de l'utilisateur (2026-11-02) : une partie du bâtiment qui compte pour le RDC, sans préciser laquelle.** Partie à situer sur le plan, avant de modéliser le RDC. Rôle de +3,40, +6,00 et +6,30 non précisé. L'utilisateur ne sait pas la situer et a demandé un recalage (2026-11-02). Résultat : recalage par les menuiseries peu fiable (`dxf_recalage.py`, `dxf_recalage2.py`). Seule `SUD EST` se distingue (18/25 contre 10/25 pour l'autre aile), et elle ne porte pas cette série. Sur `NORD EST` : 9/17 contre 9/17, cotes à 5-13 m de l'ouverture appariée la plus proche. `MESURÉ` : la série apparaît en miroir sur `NORD EST` et `SUD OUEST`, sur environ 8 m, donc probablement un même volume. `DÉDUCTION` faible : extrémité de l'aile gauche, autour du duplex A007 (`03-brique-2-zone-a-confirmer.png`). **Réponse de l'utilisateur (2026-11-02) : ne sait pas. Point ouvert, à vérifier auprès de l'architecte avec l'écart de `EST-PIGNION`. Aucune dalle à −0,65 sans confirmation.**
6. Les cotes de niveau désignent-elles le sol fini ou la dalle brute ? **Réponse de l'utilisateur (2026-11-02) : le dessus de la dalle brute. La dalle se cale directement sur la cote.**
