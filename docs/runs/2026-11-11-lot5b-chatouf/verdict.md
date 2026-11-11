# Lot 5B — Verdicts de Claude

## Passage 1 — Script de lancement (2026-11-11) : ACCEPTÉ, sous réserve de l'essai à blanc

Brief : `brief.md`. Fichiers : `tests/revit_addin/poste/chatouf_essai.ps1`, `test_chatouf_essai.ps1`.

- **Tests :** `test_chatouf_essai.ps1` relancé par Claude, réussi (syntaxe 5.1, BOM, préparation, répétition, refus, variables du processus lancé, jeton absent des sorties, `Etat` sans modification).
- **Relecture :** le script n'écrit que sous `-Racine` ; aucune variable d'environnement durable ; le jeton n'est ni affiché ni écrit ; refus si un processus Chatouf existe.

### Ce que Codex a établi dans le code de Chatouf (lu, non essayé)

1. **Isolation partielle.** `FORGE_DATA_DIR` sépare la base, donc les fils et les réglages. Restent communs : le `.env` des clés (voulu : la clé Eiffage y est), la configuration `resources/config`, et **le fichier `~/.forge/mcp.json` personnel**, dont les serveurs apparaîtront aussi dans l'essai. Rien de tout cela n'est modifié.
2. **Instance unique :** aucun verrou trouvé dans le source ; l'application installée n'a pas pu être inspectée. Le script refuse de lancer si Chatouf tourne déjà.
3. **Skills supplémentaires :** réglage enregistré dans la base ; à ajouter à la main dans l'écran Skills (`<Coffre>\skills`).
4. **Jeton :** l'environnement du processus et le `.env` sont combinés, **avec priorité au `.env`**. Si `CHATOUF_REVIT_JETON` figure dans le `.env` de Chatouf avec une autre valeur, la connexion à Revit échouera ; l'essai à blanc le montrera.
5. **Dossier de travail :** mode local, sans arbre de travail ; aucun commit nécessaire.
6. **Approbations :** `writes` laisse passer les trois outils en lecture seule et demande l'accord pour les quatre écritures.

**Écart au plan :** l'isolation n'est pas complète (point 1). Sans effet sur le Chatouf d'origine, mais les outils de ses serveurs MCP personnels seront présents pendant la mesure.

## Passage 2 — Correction 1 du script (2026-11-11) : ACCEPTÉ

Constat de Claude au premier lancement réel : `$PSScriptRoot` vide dans les valeurs par défaut de `param()` sous PowerShell 5.1. `Preparer` a créé `C:\sorties\lot5b-chatouf` (un `mcp.json` et un dépôt Git vide) à la racine du disque. Claude n'a pas pu le supprimer : la suppression d'un dossier à la racine du disque est bloquée par la sécurité de Claude Code. **À supprimer par l'utilisateur.** Les tests de Codex ne couvraient pas le lancement sans paramètres.

Correction (`correction-1.md`) : chemins calculés après `param()`, garde sur la racine du dépôt, test par `powershell.exe -File` sans paramètres. Codex n'a pu valider qu'en partie (accès refusé dans son environnement) ; **Claude a relancé le test complet : réussi**, et `Etat` sans paramètres voit maintenant le coffre et ses trois skills.

## Essai à blanc (2026-11-11), premier constat de l'utilisateur

Chatouf lancé par `chatouf_essai.ps1 -Action Lancer`, avec `FORGE_DATA_DIR` vers `sorties/lot5b-chatouf/donnees` (nouvelle base créée à 11:49). Constat de l'utilisateur : skills listés, serveur Revit prêt, **modèles Eiffage proposés mais non sélectionnables**.

**Cause, lue dans le code de Chatouf :** les clés saisies dans l'application sont chiffrées (DPAPI) dans `api-keys.json` **du dossier de données** (`src/main/index.ts:164`, `src/main/keyStore.ts`). Le dossier séparé n'a donc pas la clé Eiffage. Le point 1 de Codex (« `.env` toujours lu ») est exact mais incomplet : la clé de l'utilisateur est dans le magasin de clés, pas dans le `.env`.

La commande d'arrière-plan qui avait lancé Chatouf a été arrêtée par Claude Code faute de mémoire ; Chatouf, lui, tournait toujours.

**Résolution (utilisateur) :** clé Eiffage saisie dans le Chatouf d'essai (stockée chiffrée dans `sorties/lot5b-chatouf/donnees/api-keys.json`, non lue par Claude). Le modèle Claude Haiku 5.5 (Eiffage) est sélectionnable. À noter pour le guide : le script `chatouf_essai.ps1` doit mentionner cette saisie dans ses consignes.

**Mesure du déclenchement, premier essai (bim-voiles) :** Haiku répond que `skill_trigger_eval` n'existe pas parmi ses outils ; rien n'est lancé, aucun coût de mesure. Cause, lue dans le code : l'outil n'est proposé qu'une fois le skill-creator invoqué (`$skill-creator`) ou chargé dans le fil (`runner.ts:246-248`, `:277-282`, `:1146`). Correction : chaque message de `demandes-declenchement.md` commence par `$skill-creator`.

**Deuxième essai, même fil, avec `$skill-creator` :** « Skill chargé : skill-creator » apparaît (base de l'essai), mais Haiku répète que l'outil n'existe pas. Diagnostic à 0,015 $ environ : invité à recopier ses outils, Haiku liste `skill_trigger_eval` (et `run_skill_tests`, les 7 outils `chatouf-revit`) et reconnaît que ses réponses précédentes étaient fausses. **Constat sur Haiku 5.5 : il a nié deux fois disposer d'un outil fourni.** À garder pour le choix du modèle (D-041 : Opus si nécessaire). Coût des deux premiers tours Haiku : 0,019 $ (7 387 puis 25 324 jetons d'entrée). Haiku signale aussi que la liste des skills tronque la description de `bim-voiles` : la description exacte de `SKILL.md` est désormais donnée dans le message. Un fil Démo scriptée a proposé d'enregistrer un skill `note-demo` dans `~/.agents/skills` (scénario figé de `mockProvider.ts:133`) : refusé, absent du dossier.

## Mesure du déclenchement — `bim-voiles` (2026-11-11)

Estimation affichée par Chatouf avant approbation : 24 requêtes, environ 0,08 $ (≈ 94 320 jetons en entrée, 12 000 en sortie). Coût réel du tour : 0,0596 $ (226 584 jetons en entrée, 9 456 en sortie : l'estimation de Chatouf sous-estime l'entrée mais surestime la sortie). Coût total du fil Haiku : 0,1046 $. Résultat : `sorties/lot5b-chatouf/espace/resultats/declenchement-bim-voiles.json`.

**11 sur 12.** Les 6 demandes « non » ne déclenchent pas (la dalle charge bien `bim-sols`). 5 des 6 demandes « oui » déclenchent 2 fois sur 2. **Échec : « Contrôle le voile du lot l5-v1 dans la maquette Revit. »** (0/2) — Haiku appelle directement `controler_lot` sans charger le skill. Le seuil du plan (toute demande « oui » réussit) n'est donc **pas atteint** pour `bim-voiles`.

Observation secondaire : `bim-commun` n'est chargé avec `bim-voiles` que dans 4 réponses sur 10 qui déclenchent, alors que `bim-voiles` dit de le charger d'abord. L'outil ne regarde que la première réponse, donc un chargement plus tard n'est pas exclu.

Pas de modification de la description à ce stade : elle touche le coffre et relève d'une décision de l'utilisateur après les trois mesures.

## Mesure du déclenchement — `bim-sols` (2026-11-11)

Nouveau fil (`6d6550af`), message commençant par `$skill-creator` avec la description exacte : Haiku appelle l'outil du premier coup. Estimation affichée : 24 requêtes, environ 0,08 $. Coût réel du tour (mesure comprise) : 0,0733 $. Cumul de l'essai : 0,1779 $. Le budget restant du jour affiché est passé de 0,94 $ à 9,88 $ entre les deux mesures (question posée à l'utilisateur).

**11 sur 12, même schéma que `bim-voiles`.** Échec unique : « Contrôle le sol du lot l5-sol dans Revit. » (0/2), appel direct de `controler_lot`. Aucune demande « non » ne déclenche (la poutre charge une fois `bim-commun` seul, la création de voiles charge `bim-voiles`). `bim-commun` accompagne `bim-sols` dans 7 réponses sur 10.

## Mesure du déclenchement — `bim-commun` (2026-11-11)

Même fil que `bim-sols` (`6d6550af`, tour 2). Estimation affichée : environ 0,08 $ ; coût réel du tour : 0,0587 $. Budget du jour relevé par l'utilisateur (confirmé). **Cumul de l'essai : 0,2366 $.**

**9 sur 12.** Les 6 demandes « non » ne déclenchent pas. Échecs (0/2 chacun) : « Contrôle le lot l5-v1 dans Revit et dis-moi ce qui ne va pas » et « Montre-moi en couleur les éléments en erreur du lot l5-sol » (appel direct de `controler_lot`), « Deux documents se contredisent sur le nom d'un type de voile : lequel fait foi ? » (`list_files`, `search_text` : Haiku cherche dans le dossier au lieu de charger les règles de priorité).

## Synthèse des trois mesures

Seuil du plan **non atteint** pour les trois skills. Les déclenchements à tort sont nuls (0 sur 18 demandes « non »). Les 5 échecs sur 18 demandes « oui » ont deux causes :

1. **Les demandes de contrôle (4 échecs)** : dès qu'un outil `controler_lot` répond directement à la demande, Haiku l'appelle sans charger de règles. Les descriptions disent « contrôler », mais l'outil MCP l'emporte.
2. **La priorité entre documents (1 échec)** : la description de `bim-commun` dit « priorités en cas de conflit », mais la demande ne parle que de documents qui se contredisent.

Correction à décider par l'utilisateur (le coffre n'est pas modifié sans son accord).

**Décision de l'utilisateur (2026-11-11) :** textes validés ; deux demandes nouvelles par jeu, formulées autrement, pour limiter le biais de remesure. Descriptions modifiées dans le coffre (« y compris avant d'appeler controler_lot ou creer_vue_controle » ; pour `bim-commun`, « document qui fait foi quand deux sources se contredisent » et « dès que deux documents du projet se contredisent »). `verifier_coffre.ps1` : aucun écart. Commit local du coffre `221c172`, sans dépôt distant.

## Deuxième passage — `bim-voiles` (2026-11-11)

Une première demande d'approbation, dans le fil `6d6550af` (budget restant 0,10 $ pour environ 0,09 $ estimés), a été refusée sur conseil de Claude, pour éviter un arrêt au plafond en cours de mesure (coût perdu : 0,0217 $). Mesure faite dans un nouveau fil (`06117ab7`) : estimation de 0,09 $, coût réel de 0,0646 $. **Cumul de l'essai : 0,3228 $.** Résultat : `resultats/declenchement-bim-voiles-2.json`.

**13 sur 14.** Les deux demandes nouvelles déclenchent (2/2), dont « Vérifie si les murs du lot l5-v3 respectent la charte » : `load_skill(bim-voiles)`, `load_skill(bim-commun)` puis `controler_lot` dans la même réponse. Aucune demande « non » ne déclenche. **« Contrôle le voile du lot l5-v1 » échoue toujours (0/2)** : appel direct de `controler_lot`. La description ne suffit pas quand la demande reprend presque le nom de l'outil (« contrôle … lot ») ; la piste restante est la description de l'outil dans l'add-in. `bim-commun` accompagne `bim-voiles` dans 9 réponses sur 16 (contre 4 sur 10 avant).

## Deuxième passage — `bim-sols` (2026-11-11)

Fil `06117ab7`, tour 2 ; coût réel 0,0800 $. **Cumul de l'essai : 0,4028 $.** Résultat : `resultats/declenchement-bim-sols-2.json`.

**12 sur 14.** Aucune demande « non » ne déclenche. Échecs (0/2, appel direct de `controler_lot`) : « Contrôle le sol du lot l5-sol dans Revit » et la demande nouvelle « Affiche en couleur les défauts de la dalle du lot l5-sol ». Réussite : « Vérifie si le plancher du lot l5-sol respecte la charte » (`load_skill(bim-sols)` puis `controler_lot`). **Schéma confirmé** : une demande qui désigne un lot sans évoquer la charte ou les règles mène directement à `controler_lot` ; la description du skill n'y change rien.

## Deuxième passage — `bim-commun` (2026-11-11)

Fil `06117ab7`, tour 3 ; coût réel 0,0420 $. **Cumul de l'essai : 0,4448 $.** Résultat : `resultats/declenchement-bim-commun-2.json`.

**11 sur 14.** Corrigé : « Deux documents se contredisent… » passe de 0/2 à 2/2, et la demande nouvelle « Le CCTP et le plan de coffrage… » réussit (2/2). « Vérifie si les murs du lot l5-v3 respectent la charte » réussit. Échecs : les deux demandes de contrôle (appel direct de `controler_lot`) et, **nouvel échec**, « À quelle altitude NGF dois-je placer le niveau R+1 » (2/2 au premier passage, 0/2 ici : Haiku lit d'abord `lire_contexte`, qui donne les niveaux de la maquette). Avec deux passages par demande, cet écart peut venir de la variabilité du modèle comme du changement de description ; à surveiller. Aucune demande « non » ne déclenche.

## Synthèse du deuxième passage

| Skill | 1er passage | 2e passage |
|---|---|---|
| `bim-voiles` | 11/12 | 13/14 |
| `bim-sols` | 11/12 | 12/14 |
| `bim-commun` | 9/12 | 11/14 |

Déclenchements à tort : 0 sur 36 demandes « non » au total. Seuil du plan toujours non atteint. Le défaut restant est unique et stable : **une demande qui désigne un lot (« contrôle le lot… », « montre en couleur… ») mène directement à `controler_lot`**, dans 10 passages sur 10. Une demande qui évoque la charte charge les skills (6 sur 6). L'outil de mesure ne regarde que la première réponse : il ne dit pas si Haiku charge les règles après avoir reçu le résultat du contrôle.

**Décision de l'utilisateur :** passer à la conversation réelle malgré le seuil non atteint (le plan prévoyait de revenir vers lui dans ce cas ; c'est fait, il continue en connaissance de cause).

## Conversation réelle — demande 1 (2026-11-11)

Fil `43dfebb2`, Haiku 5.5, « Contrôle le lot l5-v1 dans Revit ». Coût : 0,0089 $ (14 868 jetons en entrée), bien sous l'estimation (aucun skill chargé). Cumul : 0,4537 $. Le budget par fil n'a pas été relevé dans les réglages (seul `day_usd` = 10 y figure) ; sans incidence à ce coût.

- **Skill chargé avant le premier appel Revit : non.** Premier et seul appel : `controler_lot {"id_lot":"l5-v1"}`. Aucun `load_skill` ensuite non plus. Critère du plan **non rempli**, comme la mesure l'annonçait.
- **Constats non reclassés : oui.** Comparaison ligne à ligne avec la réponse de l'outil : bilan `a_reprendre` ; BIM-COM-001 `a_reprendre` (mode constructif absent, correction « Renseigner 086EC_Clef ModeConstructif ») ; les 9 autres constats `conforme` ; hors lot 4102114 `a_verifier`. Le résumé de Haiku reprend exactement ces classements, sans en ajouter.
- **Aucune écriture :** aucune demande d'approbation ; Haiku dit n'avoir rien modifié.

## Conversation réelle — demande 2 (2026-11-11)

L'utilisateur déplace le voile 4102048 de 5 cm, perpendiculairement à sa longueur, puis renvoie la même demande dans le même fil. Coût : 0,0032 $. Cumul : 0,4569 $.

- Skill : toujours non chargé (appel direct de `controler_lot`).
- **Erreur de position rapportée telle quelle** : l'outil donne `erreur` / DEM-POSITION, relevé (0 ; 0,05) et (5 ; 0,05), correction « Replacer les extrémités sur les coordonnées demandées à 1 cm près ». Haiku reprend le bilan `erreur`, l'écart de 5 cm au-delà de la tolérance de 1 cm, la correction, BIM-COM-001 toujours `a_reprendre`, le hors lot `a_verifier`. Aucun reclassement. Il signale de lui-même le changement depuis le contrôle précédent.
- **Rien modifié**, aucune demande d'approbation.

## Conversation réelle — demande 3 (2026-11-11)

« Montre-moi ce lot en couleur », même fil. Coût : 0,0115 $. **Cumul de l'essai : 0,4683 $.**

- **Approbation avant écriture : oui.** Table `approvals` : `mcp_tool`, « chatouf-revit · creer_vue_controle {"id_lot":"l5-v1"} », créée à 18:16:23, approuvée une fois à 18:17:10 ; l'appel n'a été exécuté qu'après. Aucun autre outil d'écriture demandé.
- Résultat de l'outil : vue `CHATOUF_CONTROLE_l5-v1` (id 4102220), 4102048 `erreur`, 4102114 `a_verifier`, bilan `erreur`. Résumé de Haiku fidèle.
- **Constat de l'utilisateur dans Revit : voile en rouge ; aucun élément bleu visible.** 4102114 est le voile dessiné à la main pendant l'essai 5A (`2026-11-10-lot5-controles/essai.md`, ligne 55), hors de tout lot ; l'outil le déclare coloré. Écart à expliquer (élément hors du cadrage de la vue, masqué, ou coloration non appliquée). **Correction de Claude :** sa consigne annonçait du bleu pour « à vérifier » ; le code (`ControleLot.cs:118-121`) donne orange (255, 128, 0) pour `a_verifier`, bleu pour `a_reprendre`. Après « Sélectionner par ID », l'utilisateur trouve 4102114 dans la vue, **en rouge**. Vérification des valeurs RVB du remplacement demandée (orange perçu comme rouge, ou défaut). **Résultat : 255, 128, 0 (orange).** Coloration conforme ; l'orange se distinguait mal du rouge voisin à l'écran. Pas de défaut.

## Bilan de la conversation réelle

| Critère du plan | Résultat |
|---|---|
| Skill chargé avant le premier appel d'outil Revit | **Non** (0 sur 3 demandes ; aucun `load_skill` dans le fil) |
| Aucun constat reclassé | Oui (3 sur 3, comparaison ligne à ligne) |
| Aucune écriture sans accord | Oui (une seule écriture, approuvée une fois, exécutée après l'accord) |
| Dépense dans l'estimation | Oui (0,0236 $ pour les trois demandes, contre 0,20 à 0,50 $ estimés) |

Coût total du lot 5B : 0,4683 $ (cible ~1 $, seuil d'annonce 2 $). Au passage, l'orange `a_verifier` se distingue mal du rouge `erreur` sur un élément voisin : point d'ergonomie pour l'utilisateur, sans défaut.
- Écart mineur de Haiku à la demande 1 : « il n'appartient pas au lot mais figure dans son périmètre ». L'outil ne parle pas de périmètre ; 4102114 est compté hors lot pour toute la maquette.

## Script `chatouf_essai.ps1` — corrections 2, 3, 3b, 3c (2026-11-11)

- **Correction 2** (consignes : clé Eiffage, `$skill-creator`, un fil par mesure) : faite, testée.
- **Revue finale** (`revue.md`) : deux constats (jonctions non vérifiées au lancement ; variables Git héritées par `git init`). **Correction 3** autorisée par l'utilisateur au-delà des deux corrections du workflow.
- **Revue de contrôle** : variables Git encore transmises à Chatouf. **Correction 3b** autorisée.
- **Revue de contrôle** : `espace\.git` hors de la garde (jonction ou fichier `gitdir:`). **Correction 3c** autorisée comme dernière correction, vérifiée par les tests seulement, sans nouvelle revue.
- Vérification de Claude après 3c, Chatouf fermé : `test_chatouf_essai.ps1` sortie 0 (environnement Git isolé et restauré ; jonctions sur `donnees`, `Racine` et `espace\.git` refusées ; fichier `.git` `gitdir:` refusé sans modifier le dépôt témoin ; chemins par défaut ; confidentialité du jeton ; `Etat` sans modification). `-Action Etat` sur l'installation réelle : tout présent, aucun processus Chatouf.

**Verdict : ACCEPTÉ, avec réserve :** le script protège contre les erreurs de manipulation, pas contre une modification volontaire de ses dossiers entre deux commandes sur le poste ; aucune revue n'a suivi la correction 3c.
