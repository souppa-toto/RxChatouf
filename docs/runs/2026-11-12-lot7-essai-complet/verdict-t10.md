# Verdict — correction 1 de la tâche 10 (suppression des types AI_, 2026-11-19)

Correction faite par Codex (`correction-1-t10.md`, effort `medium`, journal `codex-correction1-t10.log`). Vérification par Claude.

**Verdict : ACCEPTÉ**, sous réserve de la revue limitée.

- `TraiteurLot7.Promouvoir` : chaque suppression de type dans une `SubTransaction` ; retour autre que le seul type demandé, ou exception de `Delete` → sous-transaction annulée, type conservé, `types_dependants {type, dependants[{id, classe, categorie}], motif}`, ligne de journal. La promotion des éléments continue.
- `TypesAi.DeciderSuppression` (Core) : 4 cas testés (seul identifiant, identifiant plus dépendants, liste vide, sans l'identifiant).
- README à jour.

**Tests lancés par Claude :** `verifier_lot7.ps1` code 0 : 164 tests Python, six compilations sans avertissement, 248/248 contrôles C# (244 avant), scripts des lots 5 et 7, coffre.

**Remarques :**
- Les descriptions des dépendants sont relevées sur tout le document (types et instances) avant les suppressions : coût d'un parcours complet par promotion, accepté. Un dépendant interne absent des collecteurs aura une classe et une catégorie vides.
- Un type conservé pour « occurrences restantes » figure aussi dans `types_dependants` (dépendants vides) : information en plus, sans effet.
- Non exécuté dans Revit : à confirmer par la relance de S1.

## Correction 2 (cotes automatiques de l'esquisse, 2026-11-19)
`correction-2-t10.md` (Codex, `--resume-last`, effort `medium`, journal `codex-correction2-t10.log`). **ACCEPTÉ**, sous réserve de la revue limitée.
- `TraiteurLot4` (annulation d'un sol) : cotes `Dimension` de catégorie `OST_WeakDims` (cotes automatiques d'esquisse, vérifiée par Codex dans la DLL Revit 2027), prises parmi les dépendants de l'esquisse et les cotes de cette catégorie, autorisées seulement si toutes leurs références (non vides) visent ce sol, son esquisse, ses `CurveElement` ou son `SketchPlane`. Toute autre cote reste refusée.
- `ValidationLot.CoteEsquisseAutorisee` (Core) : 6 cas testés.
- Tests lancés par Claude : `verifier_lot7.ps1` code 0, 164 tests Python, six compilations sans avertissement, 254/254 contrôles C#.
- Réserve : la correspondance `OST_WeakDims` = « Cotes automatiques de l'esquisse » sera confirmée par la relance de S1 ; en cas d'erreur, la garde refuse toujours (sûr).

## Correction 3 (appartenance à l'esquisse, autorisée par l'utilisateur : « Choix 1 », 2026-11-19)
`correction-3-t10.md` (Codex, `--resume-last`, journal `codex-correction3-t10.log`). **ACCEPTÉ**, sous réserve de la revue limitée.
- Cote `Dimension` `OST_WeakDims` autorisée si elle figure parmi les dépendants de l'esquisse du sol (ou `OwnerViewId` égal à l'esquisse), **ou** si toutes ses références visent le sol ou son esquisse. `OST_Dimensions` et toute autre catégorie restent refusées.
- Message de refus enrichi pour les cotes : `BuiltInCategory`, dépendant de l'esquisse, sources, `OwnerViewId`, références (8 au plus).
- `ValidationLot.CoteEsquisseAutorisee` avec `appartientEsquisse` : 12 cas.
- Tests lancés par Claude : `verifier_lot7.ps1` code 0, 164 tests Python, six compilations sans avertissement, 260/260 contrôles C#.

## Correction 4 (réponse tardive et raccords Revit, autorisée par l'utilisateur : « lance la correction. revit peut raccorder les voiles », 2026-11-19)
`correction-4-t10.md` (Codex, `--resume-last`, journal `codex-correction4-t10.log`). **ACCEPTÉ**, sous réserve de la revue limitée.
- `poste_lot7.ps1` : sur `EcritureEnCours`, `rapport_lot` toutes les 5 s jusqu'à un état final (15 min au plus), aucun renvoi ; note « réponse tardive, état relu par rapport_lot ». Ligne d'erreur du contrôle : `releve` au lieu de `obtenu`.
- Relevé des voiles : murs raccordés à chaque extrémité (`LocationCurve.get_ElementsAtJoin`) et leur épaisseur ; champ facultatif `raccords`.
- `ControleLot.PositionVoile` : extrémité à 1 cm, ou raccord Revit (mur raccordé, écart dans l'axe à 1 cm près, longueur au plus demi-épaisseur du plus épais + 1 cm) ; constat `conforme` avec « raccord Revit : écart, mur ».
- Tests lancés par Claude : `verifier_lot7.ps1` code 0, 164 tests Python, six compilations sans avertissement, 273/273 contrôles C#, scénarios FauxRevit (réponse tardive, délai maximal sans renvoi).
- Limite signalée par Codex : une annulation archivée n'est plus lisible par `rapport_lot` ; une annulation tardive attendrait donc 15 min puis échouerait sans rien renvoyer (sûr, mais lent). Les annulations de S1 durent moins d'une seconde.
- **Revue limitée (`revue-t10d.log`) : `needs-attention`, deux constats vérifiés par Claude dans le code.**
  1. [élevé] `TraiteurLot7.RelireVoiles` (garde EF-11 avant les sols) compare chaque voile à son relevé de création par `ComparaisonLot.EcartsGeometrie` (tolérance de l'ordre du millimètre) : un voile raccordé par Revit après coup y est encore « modifié ». S3 passerait le contrôle puis serait refusé à `creer_lot` des sols.
  2. [moyen] Annulation tardive : la trace réussie est archivée et `rapport_lot` ne lit que les traces actives ; le script attendrait 15 min puis échouerait (sans renvoi).
  Livraison suspendue ; décision de l'utilisateur demandée.

## Correction 5 (raccords avant les sols, annulation lisible, autorisée par l'utilisateur : « oui, lance la correction 5 », 2026-11-19)
`correction-5-t10.md` (Codex, `--resume-last`, journal `codex-correction5-t10.log`). **ACCEPTÉ.**
- `ControleLot.RaccordVoile` : règle bornée unique, utilisée par `PositionVoile` et par `ComparaisonLot.EcartsGeometrie` (garde EF-11 avant les sols). Les autres écarts restent signalés ; les `param_` (longueur, volume) étaient déjà ignorés par `EcartsGeometrie`, aucune mesure de longueur n'est relevée.
- `DepotLots.LireRapport` / `rapport_lot` : sans trace active, dernière archive `annule` du lot, avec `archivee` et date (date du fichier). Le script n'accepte qu'une archive postérieure au début de l'attente.
- Tests lancés par Claude : `verifier_lot7.ps1` code 0, 164 tests Python, six compilations sans avertissement, 279/279 contrôles C#, scénarios FauxRevit (annulation tardive archivée récente acceptée, ancienne refusée, aucun renvoi).
- Revue limitée (`revue-t10e.log`) : **`approve`**, aucun constat.

## Correction du lecteur (retours de redents) — 2026-11-20 — À CORRIGER
Vérifié par Claude : vérificateur lot 7 complet réussi (172 tests Python, C#, scripts de poste, coffre). `analyser` RDC et R+1 comparés à la référence d'avant (`lecteur-avant`) :
- RDC : 71 → 76 voiles, 11 retours créés (0,50 / 3,20 / 3,50 m) et façades prolongées aux axes ; extrémités libres du réseau extérieur 23 → 14 ; toujours 0 sol.
- R+1 : 71 → 72 voiles ; extrémités libres 24 → 15 ; 0 sol ; structure couverte par des voiles **en baisse** 947,2 → 927,9 m.
- Défaut 1 : dans `geometrie`, `removed.update(...)` est fait avant la branche du doute : les voiles « locaux » sont supprimés même quand le retour finit en doute. Ex. R+1 : V0063 (62,551;65,303)-(66,572;56,678), 9,52 m, réduit à 0,60 m.
- Défaut 2 : 21 (RDC) et 27 (R+1) doutes « retour non reconnu », la plupart sur un seul trait, loin des façades (ex. (19,10;61,85), (20,85;59,17)) : bruit.
- Défaut 3 : de vrais redents restent non résolus (R+1 V0038/V0040 décalage 1,55 m vers (38,45;52,77) ; R+1 V0024/V0029 décalage 0,50 m vers (27,32;37,30)).
- Les identifiants de voiles sont renumérotés (attendu, la fiche sera revalidée).

### Correction 1 du lecteur — 2026-11-20 — À CORRIGER (partiel)
Tests Python OK. RDC : 76 voiles, couverture 886,9 → 894,9 m, 0 doute de retour, 13 extrémités libres. R+1 : 74 voiles, couverture 947,2 → 956,9 m (régression corrigée), 5 doutes de retour (tous sur des redents réels), 13 extrémités libres. Restent **silencieux** (ni voile, ni doute) : RDC V0047 (44,03;40,56) / V0051 (44,87;39,24), décalage 1,55 m ; R+1 V0011 (20,83;68,52) / V0022 (23,65;70,59), décalage 3,50 m ; R+1 V0025 (27,32;37,30) / V0030 (27,72;37,59), décalage 0,50 m. Correction 2 (dernière) lancée.

### Correction 2 du lecteur — 2026-11-20 — ÉCHEC (limite de deux corrections atteinte)
181 tests, **2 échecs** (`test_redent_ambigu_conserve_voiles_et_facades`, `test_redent_une_face_prolongee_au_dela_du_contact_signalee` : 2 doutes au lieu de 1). DXF réels : voiles et couverture identiques à la correction 1, 13 extrémités libres sur chaque étage, mais 21 (RDC) et 18 (R+1) nouveaux doutes « traits reliant les faces, raccord des axes non résolu » : retour du bruit. Diagnostic de Codex : RDC 1,55 m, une face portée par un trait long dont les bouts ne correspondent pas aux contacts ; R+1 0,50 m, recouvrement 0,29937 m sous le seuil de 0,30 m ; R+1 3,50 m, cause non établie. Arrêt et présentation à l'utilisateur. L'état de la correction 1 était acceptable (tests OK, couverture en hausse, aucun bruit).

## Correction du comparateur — 2026-11-20 — À CORRIGER (erreur du brief)
34 tests OK. Sur S5 réel : `auto` refusé (0 % concordant), et même le calage manuel (34,45 ; 145,07) donne 0/119. Mesure de Claude (Procrustes sur 179 paires d'extrémités) : **rotation ≈ −0,55°** en plus de la translation ≈ (34,34 ; 144,84) m, résidu médian ≈ 1,8 cm (effets des raccords). Le brief excluait la rotation à tort. Les décalages hauts −0,20 existent dans les deux relevés (référence 37, essai 44) : pas un écart systématique.

### Correction 1 du comparateur — 2026-11-20 — ACCEPTÉ
38 tests OK. S5 refait par Claude avec `tests/comparer_reference.py` (même arguments que le script de poste) : calage auto appliqué, rotation −0,579°, translation (35,269 ; 144,891) m, 49 axes concordants (69 %). Exactitude **18/104** (avant : 0/104), 46 inventés, 15 exclus, 12 écarts de règle (`structurel`). Des 77 murs manquants, 63 ont un mur de l'essai à moins de 1 cm en travers : le calage est bon ; les écarts restants sont de contenu :
- 30 : décalage haut 0 dans la référence, −0,20 dans l'essai ;
- 3 : décalage bas +0,30 dans la référence, 0 dans l'essai (zone à −0,65) ;
- 1 : l'inverse (−0,20 en référence) ;
- 41 sans recouvrement (voiles absents ou découpés autrement : retours manquants, fiche de travail non validée).
Revue Codex à faire. La copie `sorties/lot7-local-2027/comparer_reference.py` (utilisée en priorité par `poste_lot7.ps1`) reste l'ancienne version.

## Retour à l'état de la correction 1 du lecteur (décision de l'utilisateur) — ACCEPTÉ

- Brief : `retour-correction1-lecteur-t10.md`. Journal : `codex-retour-correction1-lecteur-t10.log`. La première exécution a été arrêtée par le système, faute de mémoire, avant toute modification. La seconde, relancée à la demande de l'utilisateur, a abouti.
- Codex a inversé les patchs exacts de la correction 2 dans `outil.py` (contrôle après fusion, contacts intérieurs aux traits longs), dans les tests (3 tests retirés) et dans le README (la limite connue est ajoutée).
- Vérifié par Claude :
  - 187 tests Python OK ;
  - `analyser` sur RDC et R+1 : les sorties et les bilans sont **identiques octet pour octet** à `lecteur-apres2` (état de la correction 1) ;
  - le vérificateur complet `verifier_lot7.ps1` réussit (les lignes « ÉCHEC » du journal sont les cas négatifs attendus des tests de poste) ;
  - le texte « raccord des axes non résolu » n'apparaît plus nulle part.
- Restent à traiter dans la fiche : les 3 redents silencieux (RDC V0047/V0051, R+1 V0011/V0022 et V0025/V0030).

## Correction 3 du lecteur (voiles superposés, revue constat 1) — À CORRIGER (partielle)

- Brief : `correction-3-lecteur-t10.md`. Première exécution arrêtée par le système, faute de mémoire, après une modification partielle. Reprise : `reprise-correction-3-lecteur-t10.md`, journal `codex-correction3b-lecteur-t10.log`. Il a d'abord fallu marquer comme annulées, dans l'état du plugin, trois tâches fantômes restées « en cours ».
- Vérifié :
  - 189 tests OK ;
  - R+1 identique octet pour octet ;
  - plus aucun voile superposé (RDC 2 → 0) ;
  - le contre-exemple de la revue donne un seul voile et un doute.
- **Problème** au RDC :
  - les deux retours de 3,50 m sont recouverts par V0005, sauf sur **0,10 m**, soit une demi-épaisseur : l'axe du retour va jusqu'à l'axe de la façade, alors que le voile continu s'arrête au nu ;
  - ils sont donc jugés « recouvrement partiel » : 2 doutes, et les 4 façades voisines ne sont plus prolongées (−0,10 m) ;
  - diagnostic des sols en mode strict : 13 → 17 extrémités libres. En mode large, rien ne change (12 sols).
- Piste : considérer comme couvert un recouvrement complet à une demi-épaisseur près aux bouts, et garder alors le prolongement des façades jusqu'à l'axe du voile existant.

## Correction 4 du lecteur (retour couvert à une demi-épaisseur près) — ACCEPTÉ

- Brief : `correction-4-lecteur-t10.md`. Journal : `codex-correction4-lecteur-t10.log` (coupé à la fin de la session Claude ; la fin réelle `task_complete` à 15:05 a été retrouvée dans la session Codex).
- Codex a ajouté deux tests (voile continu arrêté aux nus, réseau fermé ; recouvrement au-delà de la marge, doute conservé). Il a adapté **trois tests existants** : tous portaient sur un manque de 10 cm, soit exactement une demi-épaisseur, désormais dans la marge. Le cas vraiment partiel reste testé (manque de 37 cm). Écart au brief jugé justifié.
- Vérifié par Claude le 2026-11-20 :
  - 86 tests du lecteur, puis vérificateur complet `verifier_lot7.ps1` code 0 (191 tests Python, 279/279 contrôles C#, six compilations, scripts de poste, coffre) ;
  - `analyser` R+1 : identique octet pour octet à la correction 3 ;
  - `analyser` RDC : les 2 doutes « recouvrement partiel » disparaissent (183 → 181 à vérifier) ; les quatre façades (V0001, V0003, V0013, V0024) retrouvent exactement leurs extrémités de l'état d'avant la correction 3 ; le voile continu V0004 (16,54 m, « à confirmer ») est intact ; par rapport à cet état, seuls les deux retours superposés ont disparu ; **0 voile superposé** sur les deux étages ;
  - diagnostic des sols, mode large : 12 sols, inchangé. Mode strict : 17 extrémités libres, car le voile continu V0004 est « à confirmer » (compté intérieur) alors que les retours qu'il remplace étaient « extérieur ». **Avec V0004 confirmé extérieur, 13 extrémités libres**, comme avant la correction 3. C'est une décision de fiche, pas un défaut du lecteur.
- Reste : revue limitée des corrections 3 et 4 ; constat 2 de la revue (comparateur) non traité ; 3 redents silencieux à traiter dans la fiche.

## Correction 2 du comparateur (calage robuste à un mur mal placé, constat 2 de la revue) — ACCEPTÉ

- Brief : `correction-2-comparateur-t10.md` (option A choisie par l'utilisateur). Journal : `codex-correction2-comparateur-t10.log`.
- Méthode de Codex : pendant l'affinage, les paires dont l'écart dépasse 3 cm ou 0,1° sont écartées pour la suite, avec des seuils nommés. Si trop peu de paires restent, ou si elles sont mal conditionnées, le calcul revient au vote initial. Tolérances de comparaison, `part_min`, borne de rotation et format du rapport inchangés.
- Vérifié par Claude le 2026-11-20 :
  - 44 tests du comparateur OK : les 38 existants, aucune ligne supprimée, plus 6 nouveaux (contre-exemple de la revue, même cas avec rotation et raccords, deux murs déplacés, rejet angulaire, deux replis) ;
  - vérificateur complet `verifier_lot7.ps1` code 0 (197 tests Python, 279/279 C#, six compilations, scripts de poste, coffre) ;
  - S5 réel refait avec les mêmes arguments que le script de poste : calage identique à la correction 1 (rotation −0,578951°, translation 35,2689 ; 144,891 m, 49 axes concordants, 69 %), exactitude 18/104, inventés 46, exclus 15.
- La copie `sorties/lot7-local-2027/comparer_reference.py`, utilisée en priorité par `poste_lot7.ps1`, est toujours l'ancienne version : elle sera rafraîchie lors de la prochaine mise à jour du paquet.
