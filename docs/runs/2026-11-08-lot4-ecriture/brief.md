# Brief Codex — Lot 4 : première écriture dans Revit

## Objectif

Ajouter à l'add-in C# (`src/revit_addin/`, Revit 2026.5) quatre outils MCP : `creer_voiles`, `creer_sols`, `rapport_lot`, `annuler_lot`, dans une **compilation d'essai distincte**. La compilation normale reste en lecture seule. Cadre : `docs/runs/2026-11-08-lot4-ecriture/plan.html`, décision D-033.

**Revit n'est pas installé sur ce PC.** Sépare le cœur testable des appels Revit, qui ne seront essayés que sur le poste. Signale chaque appel d'API incertain.

## Conception imposée

**Cœur `Chatouf.Revit.Core` (sans type Revit, sans `#if`) :**
- `public sealed record DefinitionOutil(string Nom, string Description, JsonElement SchemaEntree, bool LectureSeule, bool Destructif)`.
- `public sealed record AppelOutil(string Nom, JsonElement Arguments)`.
- `public interface ITraiteurOutils { ResultatLecture Executer(AppelOutil appel); }`.
- `IExecuteurRevit` gagne `Task<ResultatLecture> AppelerAsync(AppelOutil appel, CancellationToken annulation)`.
- `FileRevit.ExecuterEnAttente(ILecteurContexte lecteur, ITraiteurOutils? outils = null)`. Même file, même borne de 4, même attente pour lectures et écritures. Si l'attente expire **avant** le début : `Occupe`, jamais exécutée ensuite (comportement actuel). Si elle expire **après** le début d'un appel d'outil : `isError` avec le message « Écriture peut-être en cours : interrogez rapport_lot avec le même identifiant, sans renvoyer l'écriture. »
- `ProtocoleMcp` et `ServeurHttp` reçoivent en paramètre optionnel `IReadOnlyList<DefinitionOutil>? outils`, vide par défaut. `tools/list` ajoute ces outils avec `readOnlyHint` et `destructiveHint` ; `tools/call` n'accepte que les outils listés et transmet ses arguments (objet JSON exigé). Le comportement de `lire_contexte` ne change pas, y compris le refus d'arguments.
- Validation et trace, testables sans Revit :
  - **Identifiant de lot :** `^[A-Za-z0-9_-]{1,64}$`, sinon refus. Il sert de nom de fichier.
  - **Coordonnées :** nombres finis, en mètres.
  - **Contours :** segments droits, au moins 3 points, sans point double consécutif, polygone simple. Chaque trémie est entièrement à l'intérieur du contour, et les trémies ne se chevauchent pas.
  - **Garde sur le fichier :** titre égal à `ESSAI_LOT4`, sans tenir compte de la casse ni de l'extension `.rvt`.
  - **Trace :** un fichier JSON par lot dans `%LOCALAPPDATA%\ChatoufRevit\lots\<id>.json` (dossier injectable). États `en_attente`, `cree`, `annule`. Écriture atomique (fichier temporaire puis remplacement). Pas de jeton dedans.

**Add-in `Chatouf.Revit.Addin` :** la propriété MSBuild `Ecriture=true` définit `ECRITURE`, comme `Diagnostic=true` pour `DIAGNOSTIC`. Sous `#if ECRITURE`, dans de nouveaux fichiers, l'add-in fournit les `DefinitionOutil` et un `ITraiteurOutils`. Sans cette propriété : aucun nom d'outil d'écriture dans les DLL.

## Outils

Longueurs en mètres, converties par `UnitUtils`. Noms de types et de niveaux exacts. Toute erreur renvoie `isError` avec un message clair en français ; aucune boîte de dialogue.

**Contrôles communs aux écritures, dans cet ordre :** document présent, projet (pas une famille), non en lecture seule, garde `ESSAI_LOT4`, arguments, identifiant de lot.

- **`creer_voiles`** `{id_lot, voiles:[{type, niveau_bas, niveau_haut, decalage_haut_m, debut:{x_m,y_m}, fin:{x_m,y_m}, structurel}]}`. Exactement un voile. `WallType` de genre `Basic`.
- **`creer_sols`** `{id_lot, sols:[{type, niveau, structurel, contour:[{x_m,y_m}...], tremies:[[{x_m,y_m}...]]}]}`. Exactement un sol. `tremies` peut être vide.
- **Refus sans repli :** type introuvable, niveau introuvable ou nom en double, type sans structure composée ou avec `LayerCount != 1` (EF-9, D-028), niveau haut non supérieur au niveau bas, hauteur résultante non positive, longueur nulle.
- **Rejeu :** si la trace du lot existe, ne rien créer et renvoyer son contenu avec `rejeu: true`. Un lot `en_attente` est renvoyé comme `etat_indetermine`.
- **Création du voile :** `Wall.Create(doc, Line, typeId, niveauBasId, hauteur, 0, false, structurel)`, puis `WALL_HEIGHT_TYPE` sur le niveau haut et `WALL_TOP_OFFSET` au décalage. Pas d'attache.
- **Création du sol :** `BoundaryValidation.IsValidHorizontalBoundary`, puis la variante `Floor.Create(doc, boucles, typeId, niveauId, structurel, null, 0)`. Boucles à l'altitude du niveau.
- **Transaction :** une transaction nommée par appel, avec `IFailuresPreprocessor` : avertissements relevés et supprimés, erreurs en `ProceedWithRollBack`, `SetClearAfterRollback(true)`, `SetForcedModalHandling(false)`. Enchaînement : création, `doc.Regenerate()`, relevé, trace `en_attente`, `Commit`. Si l'état n'est pas `Committed` : retour en arrière et suppression de la trace. Sinon, trace `cree`. Aucun `Save`.
- **Relevé à la création**, conservé dans la trace : identifiant, catégorie, type, avertissements ; voile : niveau bas, décalage bas, type de hauteur, décalage haut, hauteur, structurel, extrémités de la courbe ; sol : niveau, décalage, structurel, surface, boucles de `Sketch.Profile`.
- **`rapport_lot`** `{id_lot}` : lecture seule, sans la garde de fichier. Renvoie la trace, l'existence actuelle de chaque élément, ses valeurs actuelles et les écarts avec le relevé (tolérance 1 mm, surface 0,001 m²).
- **`annuler_lot`** `{id_lot}` : contrôles communs, plus chemin du document égal à celui de la trace. Si un élément manque ou a un écart : refus, liste des écarts, **rien de supprimé**. Sinon, transaction, `doc.Delete` des seuls identifiants du lot, vérification de leur disparition, trace `annule`. Un lot déjà annulé : aucune action, message clair. **N'utilise pas `VersionGuid`** : selon l'API, il ne détecte pas les changements en cours de session.

## Script de poste

Nouveau fichier `tests/revit_addin/poste/poste_lot4.ps1` (Windows PowerShell 5.1, UTF-8 avec BOM), sur le modèle de `poste_lot3.ps1`, que tu ne modifies pas. Actions :
- `Installer` (Revit fermé, source `addin\net8` ou `addin\net10`), `Desinstaller`.
- `Scenario -Numero N` pour N de 1 à 11, selon la section 5 du plan. Le scénario 5 est manuel : il affiche ce qu'il faut relever.
- Refus de démarrer un scénario si le nombre de processus Revit n'est pas exactement 1.
- Chaque scénario ajoute son résultat à `Bureau\Resultats_Lot4\rapport.txt` **dès qu'il se termine**, et enregistre les réponses JSON dans ce dossier.

Valeurs d'essai : niveaux `RDC Archi - PH SS1` et `R+1 Archi - PH RDC`, types `EC_VOILE_BA_20` et `EC_DALLE_BA_20`. Voile extérieur `lot4-voile-ext`, (0;0) à (5;0), décalage 0. Voile intérieur `lot4-voile-int`, (0;3) à (5;3), décalage −0,20. Sol `lot4-sol`, rectangle (10;0) à (16;4), trémie (12;1) à (13;2), surface attendue 23 m². Scénario 10 en deux temps : refus après déplacement manuel de `lot4-voile-ext`, puis Ctrl+Z par l'utilisateur ; création de `lot4-supprime`, suppression manuelle, refus.

## Contraintes

- Pas de nouvelle dépendance. `TreatWarningsAsErrors` reste actif. Pas d'exécution de code libre, pas de `Save`.
- Ne dépasse pas ce lot : pas de préfixe `AI_`, pas d'autre outil, pas de lien avec la fiche.
- N'écris que dans `src/revit_addin/` (y compris son README) et `tests/revit_addin/`. Ne modifie pas `DiagnosticSols.cs`, `poste_lot3.ps1`, `docs/`, ni rien dans `00 - WIP\clone`.
- Ne commite rien. Pas de sous-agent : tout doit être écrit avant ta fin de tâche.

## Critères d'acceptation et tests

1. Compilation sans avertissement, net8 et net10, avec et sans `-p:Ecriture=true`, sans DLL Revit en sortie.
2. Compilation normale : `tools/list` identique à aujourd'hui, et aucun des quatre noms d'outils dans `Chatouf.Revit.Addin.dll`.
3. Les 59 contrôles existants passent. Nouveaux contrôles dans `tests/revit_addin/Chatouf.Revit.Tests` :
   - outil listé avec les bonnes annotations ; outil non listé refusé ; arguments non objet refusés ;
   - identifiant de lot invalide (dont `..\x`) refusé ;
   - contours : ouvert, trop court, point double, auto-intersection, trémie dehors, trémies qui se chevauchent ;
   - garde `ESSAI_LOT4` (casse, `.rvt`, nom proche refusé) ;
   - trace : écriture, relecture, états, écriture atomique, absence du jeton ;
   - file : appel d'outil expiré avant début jamais exécuté ; expiré après début, message dédié et exécution unique.
4. Aucun `Save` ni `SaveAs` ; aucune transaction hors des fichiers sous `#if ECRITURE`.
5. Script : analyse syntaxique PowerShell 5.1 sans erreur, BOM présent.

## Environnement

SDK : `C:\Users\sabin\AppData\Local\Microsoft\dotnet\dotnet.exe` (10.0.403), hors du PATH. Mets `DOTNET_CLI_TELEMETRY_OPTOUT=1`. Vérifie chaque API dans les références du paquet NuGet restauré. Si tu ne peux pas lancer `dotnet` ou NuGet, dis-le clairement, sans annoncer de résultat non exécuté : Claude compilera et lancera les tests.

Ne lis pas et n'affiche pas `.env`. Ne lis ni ne modifie `C:\Users\sabin\Desktop\Toufik AI\Cerveau\Feriak Cerveau`.

Termine par un résumé, les modifications, les résultats de tests et les problèmes rencontrés.
