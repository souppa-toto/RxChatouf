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

## Sol dessiné par l'utilisateur — relecture du 2026-11-21
Après S3 avec `RDC-travail-2` (2026-11-20 22:28 : 74 voiles, `sols-rdc` et `sols-r1` créés mais limités à 48,08 m², 9 extrémités libres), l'utilisateur a dessiné le sol du RDC à la main dans `ESSAI_LOT7.rvt` (ouvert, **non enregistré**). Lecture seule `lire_elements` par Claude (77 éléments) comparée à la lecture de fin de S3 :
- **Nouveau sol** 4158781, `EC_DALLE_BA_20`, `RDC Archi - PH SS1`, une boucle de 35 côtés, **1 107,13 m²**. Chacun des 35 côtés est à 0,100 m de l'axe d'un voile de 20 cm et dans sa longueur : **sol au nu intérieur sur tout le contour**. Le type diffère de la fiche (`EC_DALLE_BA_23` pour `sols-rdc`).
- **Aucun voile ajouté.** Selon l'utilisateur, un seul voile a été prolongé à la main : V0059 (4158668). La lecture montre pourtant trois voiles modifiés : V0059 et V0065 (4158674) arrivent maintenant à leur coin commun (62,5085 ; 65,394), après un prolongement de 0,32 m et de 0,10 m ; V0045 (4158655) s'est allongé de 0,30 m jusqu'à l'axe de V0046. Explication probable pour V0065 : Revit a raccordé seul les deux voiles quand V0059 a atteint le coin. Pour V0045, situé à environ 30 m de là, la cause n'est pas établie.
- Les 5 voiles extérieurs qui ne portent pas ce sol (V0001, V0002, V0013, V0021, V0023) entourent la partie de 48,08 m² que le calcul avait fermée seule (x 10 à 20,7 ; y 62,9 à 72,6).

**Ce que le calcul a manqué :**
1. **Classement.** Six voiles qui portent le sol sont classés `interieur` dans la fiche, donc exclus du réseau (`ContoursSols.cs` ligne 30) : V0029, V0042 et V0046, qui sont les retours des redents (environ 0,5 m et 1,55 m) et se prolongent ensuite à l'intérieur sur une seule ligne du DXF (7,0 à 7,5 m) ; V0048, V0050 et V0053, qui entourent une encoche de 5,46 × 3,39 m laissée hors du sol. Les jonctions en T sont déjà coupées par `Construire` : seul le classement bloque. Un voile peut donc être **en partie façade et en partie intérieur**.
2. **Deux écarts plus grands que l'épaisseur.** V0045 s'arrête à 0,30 m de l'axe de V0046 ; l'angle V0059/V0065 est ouvert de 0,32 m sur V0059. `Prolonger` limite le prolongement à l'épaisseur du voile (0,20 m) : il ne referme ni l'un ni l'autre.

## S3 avec `RDC-travail-3` — 2026-11-21 19:06 : RÉUSSI
Corrections D-069 et D-070 installées (18:56, non commitées, DLL identiques au build) ; `ESSAI_LOT7.rvt` identique à `DEPART_RDC.rvt`, ouvert par l'utilisateur. Journal : `sorties/lot7-local-2027/resultats-s3-fiche3.log`.
- `voiles-essai` 5/5, `voiles-reste` 69/69 (52,0 s, réponse tardive relue par `rapport_lot`), joints et cages 0/0.
- `sols-rdc` (`EC_DALLE_BA_23`) et `sols-r1` (`EC_DALLE_BA_20`) : 2/2 chacun, **48,08 et 1 109,91 m²**, une boucle chacun. Identique au calcul hors Revit ; la cage CM0001, contre la façade, découpe le contour au nu intérieur (D-063).
- Contrôles : 0 erreur ; seul écart BIM-COM-001 (mode constructif, à renseigner par l'humain). Lecture : 78 éléments, 0 illisible.
- Écart restant avec le sol dessiné par l'utilisateur (1 107,13 m²) : les 4 sommets de la cage (D-063 gardé).

## S5 avec `RDC-travail-3` — 2026-11-21 (étape 6, mesure indicative)
Revit ouvert sur ESSAI ; `reference.json` de S4 (2026-11-20) réutilisé ; ancien rapport gardé dans `rapport-s5-20261120.json`. Comparateur corrigé (calage rigide) : **calage appliqué**, 56 murs concordants (76 %), rotation −0,58°, translation (35,27 ; 144,89) m.

**Résultat : 25/104 retrouvés (24,0 %)**, 79 manquants (70 murs, 9 sols), 32 inventés, 15 exclus (petits sols du R+1). Écart de règle sur les retrouvés : `structurel` vrai chez nous, faux dans la référence pour certains murs.

Analyse des 70 murs manquants (écart le plus proche donné par le comparateur), par Claude :
1. **Découpage différent (≈ 33 murs)** : même axe à moins de 1 cm, mêmes niveaux, mais un de nos voiles couvre plusieurs murs de la référence (par exemple un voile de 16,74 m pour quatre murs de 3,60 m). Le comparateur ne retrouve pas deux références avec un seul mur (règle de D-067).
2. **Décalage haut (24 murs)** : axe à moins de 1 cm ou proche, mais niveaux ou décalages différents. Référence : 55 murs à décalage haut 0, 37 à −0,20, 3 à décalage bas +0,30 (zone basse) ; essai : 33 à 0 et 41 à −0,20, aucun à +0,30.
3. **Position (≈ 13 murs)** : écart latéral ≥ 1 cm ou couverture nulle.

**Sols (9 manquants)** : la référence découpe le grand sol en trois (RDC : 163,46 + 451,18 + 474,09 m² ; R+1 : 163,46 + 451,18 + 475,45 m²) ; nous en créons un seul de 1 109,91 m². Les petits sols sont proches (RDC 45,98 contre 48,08 m², avec un décalage de −0,30 dans la référence ; R+1 48,97 contre 48,08 m², écart de 0,22 m). Les 3 repères de joint J0001 à J0003 sont restés **sans verdict** dans les décisions (« tracé à confirmer ») : la fiche n'a aucun joint, donc rien ne coupe le grand sol. Les tracés proposés par le lecteur suivent V0009, V0030 et V0041, déjà classés extérieurs.

## S3 avec `RDC-travail-4` (joints D-072) — 2026-11-22

Préparation (accord de l'utilisateur) : fiche `RDC-travail-4` publiée (SHA-256 `3a39ecfa…31f2`, identique à l'essai `essai-joints6` sauf nom et date), add-in recompilé avec D-072 non commité et réinstallé (traces archivées dans `lots-ancien-20261122-184407-…`, DLL installées identiques au build), `ESSAI_LOT7.rvt` identique au départ, ouvert par l'utilisateur. Journal : `sorties/lot7-local-2027/resultats-s3-fiche4.log`, sortie `resultats-fiche4/`.

**Résultat : RÉUSSI** (102,3 s, code 0). Voiles 5/5 et 69/69 (réponse tardive relue par `rapport_lot`), joints 3/3, cages 0/0, `sols-r1` et `sols-rdc` 4/4 chacun, 0 extrémité libre, 0 signalement, contrôles sans erreur. Lecture : 85 éléments (77 murs, 8 sols), 0 illisible.

Surfaces lues dans Revit (identiques aux deux niveaux) : **48,08 / 166,33 / 451,91 / 486,15 m²**. Calcul hors Revit sur les coordonnées de la fiche : 48,08 / 166,33 / 451,91 / 485,15.

**Écart de 0,99 m² sur le quatrième sol, analysé par Claude :** un seul sommet diffère, au bout du joint V0046 contre V0049. Calcul sur la fiche : (44,872 ; 39,468), à 0,20 m de l'axe de V0049, soit 10 cm en retrait de son nu intérieur. Calcul dans Revit : (44,914 ; 39,378), à 0,10 m de l'axe, **sur le nu intérieur**. Revit a prolongé V0046 jusqu'à l'axe de V0049 (raccord admis, correction 5) ; le calcul part des voiles relus (`RelireVoiles`). Le résultat Revit est le bon ; le calcul hors Revit sur les coordonnées de la fiche laisse un manque de 10 cm à ce coin (≈ 1 m² par calcul du déplacement du sommet). Limite à signaler à la revue Codex : la prévision hors Revit ne reproduit pas le raccord d'un joint qui s'arrête au nu d'un voile perpendiculaire.

**Fragilité non établie :** recalculé hors Revit avec les coordonnées des murs lues dans `essai_s3.json` (arrondies à 0,1 mm), `ContoursSols.Calculer` lève « Contour non simple : auto-intersection » (dans `Decaler`). Dans Revit, avec les coordonnées complètes, le calcul réussit. Sensibilité possible à des écarts de l'ordre de 0,1 mm ; cause non établie, à signaler à la revue Codex.

## S5 avec `RDC-travail-4` — 2026-11-22 (mesure indicative)

`reference.json` de S4 (2026-11-20) recopié dans `resultats-fiche4/`. Calage appliqué : 61 murs concordants (79 %), rotation −0,58°, translation (35,27 ; 144,89) m.

**Résultat : 26/104 retrouvés (25,0 %)**, 78 manquants, 32 inventés, 15 exclus. Les 9 sols restent manquants, mais leurs formes sont maintenant proches (tolérance du comparateur : 1 cm, 1 % de surface) :
- 163,46 m² (RDC et R+1) : écart max 0,20 m, +1,8 % (double mur de la référence au joint V0011) ;
- 451,18 m² : écart max 0,20 m, +0,2 % ;
- 474,09 / 475,45 m² : écart max 1,61 m, +2,3 % / +2,5 % (cage arrêtée côté logements dans la référence, double mur au joint) ;
- petits sols : 0,22 m, RDC avec décalage −0,30 dans la référence ;
- un sol de référence (4162491) sans équivalent proche.
Les murs restent l'essentiel des manquants (découpage, décalages hauts, positions : voir S5 du 2026-11-21).

`ESSAI_LOT7.rvt` reste ouvert, non enregistré.

## S3 et S5 avec `RDC-travail-5` (cages D-074, mesure D-073) — 2026-11-23

Préparation (accord de l'utilisateur) : fiche `RDC-travail-5` publiée (SHA-256 `6abaacc6…6071`, identique à l'essai `essai-cage5` sauf nom et date ; CM0001 bordée par V0041 V0048 V0050 V0054), add-in recompilé avec D-073 et D-074 non commités, paquet rafraîchi (DLL, `comparer_reference.py`), traces archivées (`lots-ancien-20261123-061055-…`), réinstallé (DLL installées identiques au build). `ESSAI_LOT7.rvt` identique au départ, ouvert par l'utilisateur. Journaux `resultats-s3-fiche5.log`, `resultats-s5-fiche5.log`, sortie `resultats-fiche5/`.

**S3 : RÉUSSI** (88,7 s, code 0). Voiles 5/5 et 65/65, joints 3/3, **cages 6/6**, sols 4/4 par niveau, 0 erreur. Lecture 87 éléments, 0 illisible. Surfaces : **48,08 / 166,33 / 451,91 / 478,79 m²** (prévision hors Revit 477,80, +0,99 dû au raccord de V0046 comme le 2026-11-22). Voiles de cage V0048a, V0050a, V0051 à V0054 : décalage haut **0** ; V0048b et V0050b : −0,20.

**S5 : 60/104 (57,7 %)**, 28 `meme_forme`, 32 `voile_continu` ; 35 murs et 9 sols manquants, 19 inventés, 15 exclus. Murs manquants, analyse de Claude :
- **Bout court d'une demi-épaisseur (≈ 16 murs)** : même axe, mêmes niveaux, couverture 0,94 à 0,99 ; il manque presque toujours **0,10 m à un bout** (V0065, V0042, V0045, V0049, V0056, V0068 aux deux bouts, V0064, V0062, V0038b, V0039, V0029, V0022, V0016, V0014 ; V0059 0,32 m, V0025 0,12 et 0,33 m). La référence prolonge le voile jusqu'à l'axe du voile qu'il rencontre ; le nôtre s'arrête au nu.
- Décalages : zone basse +0,30 (V0001, V0002, V0013), V0005 et V0029 à 0 dans la référence, V0033 à −0,20.
- Position : doubles murs aux joints (V0011, V0046, 0,20 m), et 7 écarts de 1,5 à 3,6 m.
- Excédents : V0011 et V0055 traversent un vide de 1,5 m (baie probable) ; V0033 (5,5 m), V0048b (1,6 m), V0050b (2,4 m) ont une partie à un autre niveau dans la référence.

`ESSAI_LOT7.rvt` ouvert, non enregistré.

## S3 et S5 avec `RDC-travail-6` (raccord d'axe à axe, D-075) — 2026-11-24

Préparation (accord de l'utilisateur, « garde ma cage CM0001 ») : fiche `RDC-travail-6` publiée (SHA-256 `912922e6…184c`, `verifier-fiche` code 0). Elle reprend les décisions de `RDC-travail-5` par identifiant ; la cage C0001 proposée par le lecteur est écartée (groupe G0009 à `ignorer`), CM0001 est gardée. Add-in non recompilé (`src/revit_addin` inchangé depuis l'installation du 2026-11-23). Traces archivées (`lots-ancien-20261124-063228-…`). `ESSAI_LOT7.rvt` identique au départ, ouvert par l'utilisateur. Journaux `resultats-s3-fiche6.log`, `resultats-s5-fiche6.log`, sortie `resultats-fiche6/` (`reference.json` recopié de `resultats-fiche5/`, référence figée D-047).

**S3 : RÉUSSI** (130,7 s, code 0). Voiles 5/5 et 65/65, joints 3/3, cages 6/6, sols 4/4 par niveau, 0 erreur. Lecture 87 éléments, 0 illisible. Surfaces : **48,08 / 166,33 / 451,91 / 478,79 m²**, identiques à la prévision hors Revit.

**S5 : 64/104 (61,5 %)**, contre 60 ; **2 inventés au lieu de 19** ; 40 manquants, 15 exclus. Gain plus faible que les ≈ 16 attendus. Analyse de Claude des murs encore courts de 0,10 m à un bout : leur extrémité est **libre dans l'essai**. Le mur que la référence leur fait rencontrer est ailleurs dans l'essai :
- absent à cet endroit, décalé de 1,4 à 2,1 m (3 murs : écarts de position) ;
- décalé de 0,20 à 0,33 m (3 murs : doubles murs du joint, positions) ;
- angle V0059/V0065 (2 murs), prolongé de 0,32 m à la main dans la référence.
Ces restes dépendent des écarts de position et de joint, pas de la règle D-075.

`ESSAI_LOT7.rvt` ouvert, non enregistré. **Maquette acceptée par l'utilisateur le 2026-11-24**, D-075 commité sur sa demande.

## Repasse S6, S2, S1, S4 avant la clôture de 7A — 2026-11-25 (D-078)

Add-in installé le 2026-11-23, identique au code C# de HEAD (aucun changement C# depuis) ; `poste_lot7.ps1` du paquet identique aux sources ; `ESSAI_LOT7.rvt` identique à `DEPART_RDC.rvt` (empreinte `6b0117b5…`), ouvert par l'utilisateur. Sortie : `sorties/lot7-local-2027/resultats-cloture7a/`.

- **S6 (fiche `RDC-travail-6`) : RÉUSSI.** `creer_lot voiles-essai` → `elements_absents`, 5 éléments absents, aucune recréation.
- **S2 : RÉUSSI.** Empreinte nulle refusée (« fiche modifiée ou empreinte inexacte »).
- **S1 : RÉUSSI.** 5 voiles (7,7 s) et 1 sol créés ; sol refusé avant contrôle (EF-11) ; contrôles 0 erreur ; lecture 6 éléments, 0 illisible ; promotion (types `AI_EC_DALLE_BA_20` et `AI_EC_VOILE_BA_20` conservés, comme le 2026-11-19) ; annulation des quatre lots, disparition vérifiée. Règles relevées par les contrôles identiques au passage réussi du 2026-11-19 (bilan `a_reprendre`, 0 erreur).
- ESSAI fermé sans enregistrer par l'utilisateur, `REFERENCE_RDC.rvt` ouvert.
- **S4 : RÉUSSI.** 119 éléments, 0 illisible ; référence contre elle-même 119/119, 0 inventé ; `reference.json` identique octet pour octet à celui de `resultats-fiche6`.

Les six scénarios du plan sont réussis avec le code actuel (S3 et S5 : séance du 2026-11-24). Prochaine étape : rapport de clôture de 7A.
