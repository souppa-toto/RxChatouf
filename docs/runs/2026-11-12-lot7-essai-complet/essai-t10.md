# Tâche 10 — essai sur Revit 2027 (2026-11-19)

## Préparation
- DXF du R+1 réexporté en mètres par l'utilisateur (`INSUNITS = 6`) : 71 voiles, 4 joints (lecture hors dépôt).
- Fiche `RDC-travail-1` validée et publiée dans `%LOCALAPPDATA%\ChatoufRevit\fiches` (SHA-256 `b8819e61…d49`, `verifier-fiche` code 0).
- `ESSAI_LOT7.rvt` copié depuis `DEPART_RDC.rvt` (empreinte vérifiée), ouvert par l'utilisateur dans Revit 2027.

## S1 — 12:51, interrompu
Commande : `poste_lot7.ps1 -Action Scenario -Scenario S1 -Sortie sorties/lot7-local-2027/resultats`.

| Étape | Résultat |
|---|---|
| Lot voiles-essai | 5/5 créés, 5,0 s |
| Garde EF-11 | refus confirmé |
| Contrôles voiles-essai, sols-s1 | `a_reprendre`, 0 erreur : seul écart BIM-COM-001 (mode constructif absent, à renseigner par l'humain) |
| Lots voiles-reste, joints | 0/0, `conforme` |
| Lot sols-s1 | 1/1 créé, 1,4 s, contour conforme à 1 cm |
| `lire_elements` | 6 éléments, 0 illisible |
| `promouvoir_types` | **erreur** |

Journal de l'add-in : `InvalidOperationException: Suppression du type AI_EC_DALLE_BA_20 : dépendants inattendus, retour arrière` (`TraiteurLot7.Promouvoir`, ligne 239). `doc.Delete` d'un type de sol sans occurrence renvoie plus d'un identifiant ; la garde annule toute la transaction. Le type de voile `AI_EC_VOILE_BA_20`, traité avant, n'a pas déclenché la garde.

**Effet :** transaction annulée, aucun élément promu, traces sans `promotion`. Les éléments S1 restent dans le document ouvert, non enregistré.

**Non encore connu :** la nature des éléments supprimés avec le type de sol (le message ne les liste pas).

## Correction 1 (13:00-13:11)
`correction-1-t10.md` (Codex), `verdict-t10.md` ACCEPTÉ, revue limitée `approve` (`revue-t10.log`). Traces S1 archivées par `-Action Reinitialiser`, add-in désinstallé puis réinstallé avec la correction (DLL identiques au build). `ESSAI_LOT7.rvt` inchangé depuis la copie (empreinte du départ) : pas de recopie.

## S1 — 13:18, second passage, interrompu à l'annulation
Création, EF-11, contrôles et lecture identiques au premier passage (voiles-essai 8,6 s, sols-s1 1,2 s).

**Promotion réussie** (`etat: promu`) : 5 voiles et 1 sol passés en `EC_…`, aucun signalé. Les deux types `AI_EC_VOILE_BA_20` et `AI_EC_DALLE_BA_20` sont **conservés** : leur suppression emporterait chacun un élément `Autodesk.Revit.DB.Element` de catégorie « Composants de légende » (4158587, 4158604). Conservation voulue : on ne distingue pas un composant interne d'un composant placé dans une légende.

**Annulation refusée** (`annuler_lot`, garde de `TraiteurLot4.cs` ligne 285, D-035) : supprimer le sol emporterait 4 `LinearDimension` de catégorie « Cotes automatiques de l'esquisse » (4158633 à 4158636), absentes de la liste autorisée (sketch, `CurveElement`, `SketchPlane`, `Element` interne sans catégorie). Refus prudent : transaction annulée, sol toujours présent.

**État :** document ouvert, non enregistré, avec les éléments S1 promus.

## S1 — 13:31, troisième passage (après correction 2), interrompu à l'annulation
Même déroulé jusqu'à la promotion (réussie, types `AI_` conservés). **Annulation du sol refusée de nouveau, sur les mêmes cotes** 4158633 à 4158636 (`LinearDimension`, « Cotes automatiques de l'esquisse ») : la règle de la correction 2 ne les a pas reconnues.
- `OST_WeakDims` existe bien dans `RevitAPI.dll` 2027 ; c'est la seule catégorie de cote liée aux esquisses (les autres : `OST_Dimensions`, `OST_DimLockControlLeader`).
- Cause non établie : soit ces cotes ne sont pas trouvées comme candidates, soit une de leurs références vise autre chose que le sol, son esquisse ou ses lignes (par exemple les voiles, le contour du sol étant au nu intérieur), soit la catégorie diffère. Le message de refus ne donne ni la catégorie intégrée ni les références.
- **Limite de deux corrections atteinte (workflow Codex) : arrêt, décision demandée à l'utilisateur.**

## Correction 3 installée (18:49)
Traces archivées (`lots-ancien-20261119-184923-…`), add-in désinstallé puis réinstallé, DLL installées identiques au build, `ESSAI_LOT7.rvt` identique au départ.

## S1 — 19:17, quatrième passage : RÉUSSI
Création, EF-11, contrôles, lecture (6 éléments), promotion (types `AI_` conservés), **annulation des quatre lots réussie** (sol compris, disparition vérifiée). `TERMINÉ : scénario S1 ; contrôles automatiques réussis.` La correction 3 est donc confirmée dans Revit.

## S2 — 19:18 : RÉUSSI
Avec `-Fiche RDC-travail-1` (le premier appel sans `-Fiche` est refusé par le script, sans appel à Revit). Refus confirmé : fiche modifiée ou empreinte inexacte ; rien créé.

## S3 — 19:18, interrompu (deux constats)
1. **Délai d'attente de l'add-in.** `voiles-essai` 5/5 créés (3,7 s), contrôle `a_reprendre`, 0 erreur. `creer_lot voiles-reste` : réponse « Écriture peut-être en cours » après 30 s (`FileRevit`, attente `AttenteRevitSecondes`, 30 s par défaut, 45 s au plus). L'écriture avait abouti : trace `cree`, 66/66, 0 refusé, écrite à 19:19:00 ; confirmé par `rapport_lot` en lecture (réponse dans `resultats/20261119-S3-reprise-rapport_lot-voiles-reste.json`). Le script de scénario ne prend pas en charge cette réponse : il s'arrête au lieu d'interroger `rapport_lot`.
2. **Raccords de Revit (relance à 19:20).** `creer_lot` rejoue les deux lots sans recréer (conforme). Mais le contrôle de `voiles-essai`, conforme avant `voiles-reste`, donne maintenant **5 erreurs DEM-POSITION** : sur chaque voile, une ou deux extrémités ont été **prolongées de 0,100 m exactement dans l'axe** (demi-épaisseur d'un voile de 20 cm). Interprétation : en créant les voisins, Revit raccorde les extrémités qui touchaient la face d'un voile voisin et les ramène sur l'axe de ce voisin. La matière visible est la même ; seule la ligne d'implantation change. Tolérance du contrôle : 1 cm. Le script s'arrête (EF-11 : les lots suivants seraient refusés).

**État :** `ESSAI_LOT7.rvt` ouvert, non enregistré, avec `voiles-essai` (5) et `voiles-reste` (66). Joints, cages et sols non créés. Décision de l'utilisateur demandée.

## Correction 5 installée (20:15), S1, S2, S3 — 20:22
- Traces archivées (`lots-ancien-20261119-201510-…`), DLL installées identiques au build, `ESSAI_LOT7.rvt` identique au départ, script de poste recopié.
- **S1 réussi.** `voiles-essai` a dépassé l'attente de 30 s (36,4 s, premier appel après ouverture) : « réponse tardive, état relu par rapport_lot », sans renvoi. Correction 4 confirmée dans Revit. Annulations réussies.
- **S2 réussi.**
- **S3 terminé** (« contrôles automatiques réussis », 57,2 s) : `voiles-essai` 5/5 (10,0 s, contrôle 0 erreur après raccords), `voiles-reste` 66/66 (39,0 s, réponse tardive relue par `rapport_lot`), contrôle 0 erreur, joints et cages 0/0. **Aucun sol créé** : `sols-r1` et `sols-rdc` 0/0, 25 constats `SOL-OUVERT` chacun (bilan `a_verifier`). Lecture : 71 éléments, 0 illisible (`essai_s3.json`).
- **Diagnostic hors Revit (Claude)** : `ContoursSols.Calculer` (même DLL Core) sur les coordonnées de la **fiche** : 0 sol, 25 extrémités libres sur 18 voiles extérieurs (V0001, V0003, V0007, V0010, V0013, V0020, V0023, V0026, V0028, V0029, V0031, V0038, V0040, V0043, V0047, V0058, V0065, V0068). Le réseau des 27 voiles extérieurs de la fiche n'est pas fermé ; Revit et les corrections 4 et 5 n'y sont pour rien. Seuls les voiles `exterieur`, `joint` et `cage` comptent (44 voiles `interieur` exclus).
- Défaut mineur d'affichage : le script écrit les lignes `SOL-OUVERT` sans détail (le détail est dans la réponse JSON `extremites_libres`).
- **État :** `ESSAI_LOT7.rvt` ouvert, non enregistré, avec les 71 voiles de S3 (prépare S6). Prochaine étape du plan : regard de l'utilisateur sur la maquette (étape 5).

## Captures de l'utilisateur et mesure des trous (20:45)
L'utilisateur a déposé quatre paires de captures (plan / Revit) dans `sorties/lot7-local-2027/erreurs revit/`. Sur trois d'entre elles, la façade fait un **décrochement** (redent) sur le plan ; dans Revit, les deux voiles parallèles sont posés mais le **petit retour perpendiculaire** qui les relie manque. La quatrième montre un angle non fermé près d'un repère de joint (JD).

Mesure hors Revit (Claude, même DLL Core, coordonnées de la fiche), extrémité libre → plus proche extrémité libre :
- 11 paires de voiles **parallèles**, décalés de travers de **0,50 m** (6 paires), **1,55 m** (2 paires), **3,50 m** (2 paires) ou **3,20 m** (1 paire), qui se recouvrent de 0,20 m dans l'axe : c'est le retour du redent qui manque (V0003/V0010, V0010/V0020, V0023/V0028, V0026/V0029, V0040/V0058, V0047/V0065, V0038/V0040, V0043/V0047, V0001/V0003, V0013/V0023, V0058/V0068).
- 2 voiles isolés : V0007 (3,06 m) et V0031 (6,92 m), sans voisin libre proche.
- Les fenêtres ne sont pas en cause : les voiles de façade traversent déjà les baies (V0040 et V0047 mesurent 20 m).

## Correction du lecteur DXF — interrompue (limite d'utilisation de Codex)
`correction-lecteur-t10.md` lancé (`--fresh`, effort `high`, journal `codex-correction-lecteur-t10.log`). Lecture de référence du code actuel gardée hors dépôt (`scratchpad/lecteur-avant`, RDC et R+1, code 0). **Codex arrêté par sa limite d'utilisation** (reprise possible le 2026-11-20 à 00:27) **avant toute modification** (aucun fichier changé).
Piste notée par Codex et vérifiée par Claude sur la fiche : une partie des retours existe déjà, mais **trop courte et mal classée**. V0008 (retour V0003/V0010) et V0064 (retour V0047/V0065) mesurent 0,300 m pour un ressaut de 0,50 m (ils s'arrêtent aux faces des façades au lieu de rejoindre leurs axes) et sont classés `interieur` : ils sont donc exclus du réseau des sols. Les retours de 1,55, 3,50 et 3,20 m sont absents.

## S6 — 2026-11-20 06:11
ESSAI fermé sans enregistrer puis rouvert par l'utilisateur. `creer_lot` (lot `voiles-essai`) répond `elements_absents`, `rejeu: true` : les 5 voiles de la trace (V0010, V0028, V0035, V0040, V0047) sont absents, aucune recréation silencieuse. Contrôles automatiques réussis. Réponse : `sorties/lot7-local-2027/resultats/20261120-061116-693-S6-01-creer_lot.json`.
Correction du lecteur relancée chez Codex à 06:07 (`codex-correction-lecteur-t10b.log`).

## S4 — 2026-11-20 06:24
Premier essai refusé sans écriture (document actif encore ESSAI_LOT7). Après fermeture d'ESSAI : `reference.json` 119 éléments (95 murs, 24 sols), 0 illisible ; référence contre elle-même 119/119 (100 %), 0 inventé. Contrôles réussis.

## S5 — 2026-11-20 06:26
Contrôles automatiques réussis, mais mesure : **0/104 retrouvés**, 64 inventés, 15 exclus. Analyse de Claude : les types ne sont pas en cause (`AI_` équivalent). Les murs de la référence et de l'essai ont la même forme et la même orientation (angles dominants 26°/116°/127°/37° contre 25°/126°/115°/36°), mais **une translation d'environ (+34,45 ; +145,07) m** sépare les deux (référence x −24,6…40,8, y −117,0…−72,3 ; essai x 9,9…75,2, y 27,9…72,8). L'add-in crée aux coordonnées du DXF dans le repère interne du projet ; la référence n'a pas son origine au même endroit. Aucune décision ne traite ce calage. Question posée à l'utilisateur.
