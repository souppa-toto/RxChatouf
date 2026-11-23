# Chatouf Revit — lecture et essai du lot 4

La compilation normale de cet add-in Revit 2026, destiné au poste 2026.5, conserve un seul outil MCP : `lire_contexte`. Elle lit le document actif sur le fil de l’API. Aucun document n’est ouvert par le serveur. La compilation distincte `Ecriture=true` ajoute l’essai du lot 4 décrit ci-dessous ; elle peut modifier uniquement la copie `ESSAI_LOT4.rvt`.

État de vérification : voir le [verdict de Claude](../../docs/runs/2026-11-05-lot3-connexion/verdict.md).

## Lot 4 — compilation d’essai (D-033)

Correction 2 (9 novembre 2026) : les contours sont limités à **200 points au total**, fermetures comprises, et **20 trémies**, avant matérialisation et calcul géométrique. Les schémas MCP indiquent ces bornes ; le total cumulé est contrôlé dans le cœur.

Le relevé inclut maintenant tous les paramètres d’occurrence modifiables sous `param_<Parameter.Id.Value>` : texte, entier, identifiant ou double interne arrondi à six décimales, en culture invariante. Une valeur absente donne une chaîne vide, une lecture impossible donne `illisible`. Le relevé avant Commit sert uniquement à préparer `en_attente` : après validation, une relecture fournit la référence `cree`. Si elle échoue, le relevé précédent est conservé et l’échec journalisé. Cette règle remplace les mentions historiques ci-dessous de conservation systématique du relevé avant Commit.

Le scénario 10 contrôle aussi les Commentaires : après restauration du déplacement, saisir `essai lot 4` sur le voile intérieur (ID affiché), constater le refus, puis annuler uniquement cette saisie par Ctrl+Z et vérifier l’absence d’écart, avant de créer `lot4-supprime`. Ce comportement Revit reste à vérifier sur le poste.

Les quatre outils `creer_voiles`, `creer_sols`, `rapport_lot`, `annuler_lot` sont définis dans `CatalogueLot4.cs`, `TraiteurLot4.cs` et `RelevesLot4.cs`, entièrement sous `#if ECRITURE`. La propriété MSBuild `-p:Ecriture=true` active ce symbole et utilise des sorties/intermédiaires distincts. Sans cette propriété, aucun des quatre noms ne figure dans `Chatouf.Revit.Addin.dll` ; `tools/list` conserve son unique outil et ses annotations. `DiagnosticSols.cs` et le script du lot 3 sont inchangés.

Le cœur ne référence aucun type Revit et ne contient aucun `#if`. Il porte les contrats d’outils, la file commune de quatre demandes, le protocole avec catalogue injectable, les validations, les traces atomiques et la comparaison des relevés. Une demande expirée avant son démarrage est retirée définitivement ; un appel commencé garde sa place jusqu’à sa fin, même après expiration de la réponse. Le message demande alors d’interroger `rapport_lot` avec le même identifiant.

### Contrats et traces

- Noms de niveaux et de types exacts, un seul élément par création, type à une seule couche obligatoire, aucun repli. Le titre `ESSAI_LOT4` accepte les variantes de casse et l’extension `.rvt`, aucune autre variante.
- Coordonnées et décalages en mètres, nombres finis. **Fermeture explicite des contours** : répéter le premier point à la fin, soit au moins quatre entrées pour trois sommets. Ce point de fermeture ne crée pas de segment nul. Le script fournit cette forme. Trémies strictement intérieures, sans contact ni chevauchement. Des segments trop courts pour `Application.ShortCurveTolerance` sont refusés par l’adaptateur.
- Arguments contrôlés indépendamment du schéma MCP : champs obligatoires, aucun champ inconnu ni doublon. Identifiants de 1 à 64 caractères ASCII `[A-Za-z0-9_-]` ; les noms de périphériques Windows (`CON`, `NUL`, etc.) sont également refusés pour éviter des chemins spéciaux.
- La copie doit déjà avoir un chemin : enregistrer **manuellement** `ESSAI_LOT4.rvt` avant l’essai. L’add-in n’enregistre jamais le document. Les altitudes utilisées sont `Level.ProjectElevation` (origine projet), indépendantes du réglage d’affichage des niveaux.
- `%LOCALAPPDATA%\ChatoufRevit\lots\<id>.json` contient l’état, le chemin du document et le relevé de création, sans arguments bruts ni jeton. `DepotLots` accepte un dossier injectable. Un temporaire sur le même volume est vidé sur disque, puis déplacé pour la première écriture ou remplacé atomiquement pour les suivantes. Un lot existant n’est pas écrasé lors d’une création.
- La réponse de création comprend `trace`, `etat`, `rejeu`. Pour une trace `en_attente`, `etat` vaut `etat_indetermine` et un rejeu n’effectue aucune création. Une erreur d’écriture de la trace après validation de la transaction conserve `en_attente` et renvoie `isError` : vérification manuelle requise, ne pas réémettre la création sous un autre identifiant.
- `rapport_lot` ne porte pas la garde de titre. Pour comparer les éléments, il demande toutefois le document dont le chemin figure dans la trace. Il renvoie les valeurs actuelles, l’existence et la liste des écarts. Les identifiants Revit sont doublés du `UniqueId` pour détecter une réutilisation. Tolérances : distance 3D de 1 mm, valeurs linéaires de 1 mm, surface de 0,001 m². L’ordre des boucles/segments est conservé ; un changement de cet ordre peut provoquer un refus conservateur.
- `annuler_lot` contrôle tous les éléments avant toute suppression, puis passe seulement leurs identifiants à `Document.Delete`. Comme cette API supprime aussi les dépendants, le résultat est contrôlé : la liste des objets internes du sketch reste admise. Pour un lot de sols, les `Dimension` de catégorie `BuiltInCategory.OST_WeakDims` (cotes automatiques du sketch) sont aussi admises si elles appartiennent aux dépendants de cette esquisse (ou si leur `OwnerViewId` est exactement son identifiant), ou si leurs références sont non vides et visent toutes le même sol, son esquisse, ses `CurveElement` ou son `SketchPlane`. `OwnerViewId` est documenté comme la vue propriétaire dans RevitAPI.xml 2027 ; aucun propriétaire générique de cote ne lui est substitué. Elles sont recherchées parmi les dépendants du sketch et les cotes de cette catégorie du document. Les cotes utilisateur (`OST_Dimensions`) et toute autre catégorie restent refusées. Une cote automatique sans appartenance prouvée reste refusée si ses références sont vides ou visent un autre objet. Le diagnostic des cotes hors lot relève avant suppression leur `BuiltInCategory`, leur présence dans les dépendants du sketch, leurs sources de candidature et au plus huit références (identifiant, classe, catégorie), avec toujours vingt éléments hors lot au maximum. Le symbole est présent dans RevitAPI.dll 2027 ; sa correspondance est documentée dans [cet échange Autodesk](https://forums.autodesk.com/t5/revit-api-forum/editing-element-types-within-groups/m-p/6435724). D-035 ajoute, uniquement pour un lot sol, les éléments de classe exacte `Element`, sans catégorie et non `ElementType`, dont les métadonnées ont été relevées avant suppression. Leurs descriptions sont renvoyées dans `dependants_internes` et notées par le scénario 11. Métadonnées absentes ou tout autre dépendant non autorisé : refus et retour arrière. Aucun dépendant supplémentaire pour un voile. Une suppression manuelle, un déplacement ou un relevé illisible bloque l’annulation. Un lot déjà annulé ne fait rien. Les types et niveaux ne sont pas supprimés.
- L’annulation prépare aussi une trace `en_attente` avant validation, afin de signaler une interruption entre Revit et le disque. Si le retour arrière est confirmé, elle remet la trace initiale. Si un processus s’arrête pendant l’écriture, un temporaire orphelin peut subsister ; il ne vaut jamais trace de lot et n’est jamais relu.

### Compiler et reproduire les contrôles du lot 4

Depuis la racine, avec les paquets et références de frameworks déjà présents dans le cache :

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File tests/revit_addin/verifier_lot4.ps1
```

Le script utilise le SDK local (`-Dotnet` permet un autre chemin), `DOTNET_CLI_TELEMETRY_OPTOUT=1` et `NuGet.hors-ligne.config`. Il détourne `APPDATA` seulement dans son processus vers un dossier de test pour éviter le refus de lecture du NuGet.Config du compte. Il désactive l’audit réseau NuGet pour cette vérification hors ligne ; aucun audit de vulnérabilités n’est revendiqué. Aucune dépendance nouvelle n’est ajoutée et `TreatWarningsAsErrors` reste actif.

Contrôles exécutés le 8 novembre 2026 : quatre compilations Release (.NET 8 et .NET 10, avec et sans écriture), sans avertissement ; absence de DLL Autodesk en sortie ; recherche des quatre noms dans les binaires normaux et d’essai ; 79 contrôles console réussis dont les 59 existants ; analyse réelle Windows PowerShell 5.1 et BOM UTF-8 ; essais du script dans des dossiers factices (installation, sauvegarde/restauration, refus avec Revit ouvert, zéro/deux processus, scénario 5 et absence du jeton au rapport). Les contrôles C# s’exécutent sur .NET 10, le runtime .NET 8 n’étant pas installé ici. La conformité via le client du dossier `clone` n’a pas été relancée pour ce lot.

Sorties d’essai : `Chatouf.Revit.Addin/bin/Ecriture/Release/net8.0-windows/` et `net10.0-windows/`. Sorties normales : `bin/Release/net8.0-windows/` et `net10.0-windows/`. Exemple de compilation isolée en environnement ordinaire :

```powershell
& $dotnetChatouf build src/revit_addin/Chatouf.Revit.Addin -c Release -p:Ecriture=true -p:CibleAddin=net8.0-windows
```

### Script de poste du lot 4

Préparer près de `poste_lot4.ps1` le même agencement que pour le lot 3 :

```text
poste_lot4.ps1
addin/net8/ChatoufRevit.addin
addin/net8/ChatoufRevit/Chatouf.Revit.Addin.dll
addin/net8/ChatoufRevit/Chatouf.Revit.Addin.deps.json
addin/net8/ChatoufRevit/Chatouf.Revit.Core.dll
addin/net10/… (même agencement, fichiers de la variante net10)
```

```powershell
powershell -ExecutionPolicy Bypass -File .\poste_lot4.ps1 -Action Installer -Variante net8
powershell -ExecutionPolicy Bypass -File .\poste_lot4.ps1 -Action Scenario -Numero 1
# Poursuivre dans l’ordre, un numéro à la fois, jusqu’à 11.
powershell -ExecutionPolicy Bypass -File .\poste_lot4.ps1 -Action Desinstaller
```

Installation/désinstallation exigent Revit fermé. L’installation sauvegarde l’add-in précédent dans `ChatoufRevit\avant-lot4` ; la désinstallation le restaure. Une installation déjà sauvegardée bloque un écrasement. Chaque scénario exige exactement un processus Revit et ajoute immédiatement son résultat à `Bureau\Resultats_Lot4\rapport.txt`, même en cas d’échec. Les réponses JSON ont un nom horodaté. Le scénario 1 conserve la lecture de départ pour comparaison au scénario 11. Le scénario 5 décrit les relevés manuels ; 8, 9 et 10 demandent les actions dans Revit. Au scénario 10 : déplacement du voile extérieur, refus, Ctrl+Z, création d’un autre voile, suppression manuelle, nouveau refus. Le lot `lot4-supprime` reste volontairement tracé comme créé avec élément absent.

Après le scénario 11, fermer Revit **sans enregistrer**, puis désinstaller l’essai. La fermeture sans enregistrement est une vérification humaine, pas un résultat automatisé. Garder les traces et les JSON pour le dépouillement. Un nouvel essai avec les mêmes identifiants rejouera les traces existantes : ne pas effacer celles-ci tant que les éléments peuvent exister ou que l’état est indéterminé.

### API vérifiées et limites à essayer dans Revit

Les signatures et descriptions ont été lues dans les fichiers XML des paquets restaurés `Nice3point.Revit.Api.RevitAPI` et `RevitAPIUI` **2026.4.10**, puis vérifiées par compilation pour les deux cibles. Cela ne prouve pas leur comportement sous Revit **2026.5**, absent de ce PC.

| Appels/propriétés ajoutés | Vérifié dans le paquet ; incertitude sur le poste |
|---|---|
| `Document.Title`, `PathName`, `IsFamilyDocument`, `IsReadOnly`, `IsModifiable`, `UIApplication.ActiveUIDocument` | Gardes présentes ; comportement pendant une édition et disponibilité de l’événement externe à essayer (scénarios 8–9) |
| `FilteredElementCollector.OfClass`, noms, `WallType.Kind`, `GetCompoundStructure`, `LayerCount`, `Level.ProjectElevation` | Sélection exacte et calcul en origine projet ; types/niveaux réels à contrôler |
| `UnitUtils`, `UnitTypeId.Meters/SquareMeters`, `XYZ`, `DistanceTo`, `ShortCurveTolerance`, `Line.CreateBound`, `CurveLoop.Append` | Signatures présentes ; segments et altitudes réels à contrôler |
| `Wall.Create(doc, Curve, typeId, niveauId, hauteur, 0, false, structurel)` ; `Parameter.Set(ElementId/double)` | Variante exacte présente ; contraintes hautes et absence d’attache à contrôler. Les paramètres sont relus après `Set`, sans assimiler une valeur déjà identique à un échec |
| `BoundaryValidation.IsValidHorizontalBoundary` ; `Floor.Create(doc, IList<CurveLoop>, typeId, niveauId, bool, Line, double)` | Variante structurelle avec flèche `null` présente ; interprétation de la trémie, plan horizontal et surface 23 m² **non essayés** |
| `Transaction.Start/Commit/RollBack/GetStatus`, options, `IFailuresPreprocessor`, `GetFailureMessages/DeleteWarning/GetSeverity/GetDescriptionText` | Avertissements collectés/supprimés, erreurs renvoyées en rollback ; absence de boîte de dialogue **non essayée**. L’API documente aussi `Pending` : aucune nouvelle transaction n’est alors permise. Une trace est conservée si le rollback n’est pas confirmé, pour ne pas autoriser un doublon ; intervention manuelle requise |
| `Document.Regenerate`, paramètres `WALL_*`, `FLOOR_*`, `HOST_AREA_COMPUTED`, `LocationCurve`, `Curve.GetEndPoint`, `Floor.SketchId`, `Sketch.Profile` | Membres présents ; valeurs calculées, géométrie et ordre des boucles **non essayés**. Le relevé avant Commit est conservé ; les avertissements du préprocesseur sont ajoutés après Commit |
| `Element.Id/UniqueId/GetTypeId/Category/Name/LevelId/GroupId/Pinned`, `Wall.Flipped`, `Document.GetElement`, `Element.GetDependentElements`, `Document.Delete` | Comparaison sans identifiant de version. L’API confirme la suppression en cascade. D-035 admet le cas observé sur le poste : classe exacte `Element`, sans catégorie et non type, pour un sol uniquement. Annulation du sol avec cette correction **à réessayer** ; autre dépendance non autorisée = refus et rollback |

Les seuls contrôles réalisables ici sont la compilation, le cœur sans Revit et le script avec données/dossiers factices. Aucune création, trémie, relecture ou annulation n’a été exécutée dans Revit. Aucun sous-agent, aucun commit, aucun appel payant. Le suivi de session reste dans ce README conformément au périmètre d’écriture du brief ; `STATUS.md` et `docs/` ne sont pas modifiés.

## Organisation

| Projet | Fonction | Cibles |
|---|---|---|
| `Chatouf.Revit.Core` | Jeton, droits, journal, réglages, HTTP, MCP et file | `net8.0;net10.0`, aucune dépendance Revit |
| `Chatouf.Revit.Addin` | Cycle de vie Revit, événement externe et lecteur | `net8.0-windows`, ou `net10.0-windows` |
| `../../tests/revit_addin/Chatouf.Revit.Tests` | Contrôles console, sans bibliothèque de test | `net10.0` |
| `../../tests/revit_addin/Chatouf.Revit.FauxRevit` | Simulation du fil Revit et du contexte | `net10.0` |

Le cœur utilise exclusivement les bibliothèques du framework .NET et `System.Text.Json`. Les deux paquets NuGet `Nice3point.Revit.Api.RevitAPI` et `Nice3point.Revit.Api.RevitAPIUI`, version exacte `2026.4.10`, servent seulement à compiler l’add-in : `ExcludeAssets="runtime"`, `PrivateAssets="all"`, retrait explicite des fichiers Revit de la copie locale et contrôle de leur absence après compilation. Aucun code de dépôt tiers n’a été repris.

## Compiler et vérifier

Depuis la racine du projet, dans PowerShell, sur une session qui peut lire la configuration NuGet et accéder à sa source :

```powershell
$env:DOTNET_CLI_TELEMETRY_OPTOUT = '1'
$env:DOTNET_SKIP_FIRST_TIME_EXPERIENCE = '1'
$env:DOTNET_GENERATE_ASPNET_CERTIFICATE = 'false'
$env:DOTNET_ADD_GLOBAL_TOOLS_TO_PATH = 'false'
$dotnetChatouf = 'C:\Users\sabin\AppData\Local\Microsoft\dotnet\dotnet.exe'
$nugetChatouf = (Resolve-Path ./NuGet.Config).Path
& $dotnetChatouf build src/revit_addin/ChatoufRevit.sln -c Debug "-p:RestoreConfigFile=$nugetChatouf"
if ($LASTEXITCODE -ne 0) { throw 'Compilation .NET 8 refusée.' }
& $dotnetChatouf build src/revit_addin/ChatoufRevit.sln -c Debug "-p:RestoreConfigFile=$nugetChatouf" -p:CibleAddin=net10.0-windows
if ($LASTEXITCODE -ne 0) { throw 'Compilation .NET 10 refusée.' }
& $dotnetChatouf run --project tests/revit_addin/Chatouf.Revit.Tests --no-build
if ($LASTEXITCODE -ne 0) { throw 'Tests console en échec.' }
node tests/revit_addin/conformite_client.mjs '..\clone\forge\node_modules' $dotnetChatouf
if ($LASTEXITCODE -ne 0) { throw 'Conformité MCP en échec.' }
```

Depuis `src/revit_addin`, la commande `dotnet build -p:CibleAddin=net10.0-windows` sélectionne aussi la variante .NET 10 sans modifier un fichier. Le fichier NuGet.Config de la racine est découvert automatiquement. La solution compile le cœur pour ses deux cibles. Le SDK 10 restaure les références du framework 8 si elles manquent. Les avertissements sont traités comme erreurs ; l’audit de sécurité NuGet n’est pas désactivé. Conserver la version exacte des paquets résolus avec le compte rendu de compilation.

Les tests créent leurs dossiers temporaires sous leur propre `bin/`, avec un jeton aléatoire à chaque scénario. Ils couvrent les contrôles HTTP et leur priorité, les tailles et délais, la limite de huit connexions, le protocole MCP, les droits du jeton, le port occupé, les interfaces réseau, la file, les annulations et les erreurs masquées. Le test du client lent dure environ dix secondes. Le contrôle d’accès par l’adresse réseau indique « NON APPLICABLE » si aucune adresse IPv4 hors boucle locale n’est présente. Les tests de droits Windows doivent être exécutés sous Windows.

`conformite_client.mjs` importe `Client` et `StreamableHTTPClientTransport` du SDK déjà installé dans Chatouf. Il n’installe aucun paquet et ne modifie pas ce `node_modules`. Il lance la DLL de FauxRevit déjà compilée, choisit un port libre, crée des réglages de test, attend le démarrage, lit le jeton de test sans l’afficher, vérifie connexion/liste/appel/refus 401, puis arrête l’hôte et supprime uniquement son dossier temporaire. Le troisième argument optionnel après `dotnet.exe` est le chemin de `Chatouf.Revit.FauxRevit.dll`, pour tester une compilation Release. Aucun modèle ni appel API payant n’intervient.

Pour diagnostiquer FauxRevit manuellement : préparer un dossier de test dans `tests/revit_addin/bin/`, y placer les réglages, puis lancer sa DLL avec ce dossier en argument. Le programme affiche seulement son URL. Entrée ou Ctrl+C l’arrête.

## Installer sur le poste Revit

Fermer Revit. Choisir **une seule** variante, en commençant par .NET 8 comme prévu par le brief. Dans `%APPDATA%\Autodesk\Revit\Addins\2026\`, placer :

```text
2026/
  ChatoufRevit.addin
  ChatoufRevit/
    Chatouf.Revit.Addin.dll
    Chatouf.Revit.Addin.deps.json
    Chatouf.Revit.Core.dll
```

Le manifeste est `Chatouf.Revit.Addin/ChatoufRevit.addin`. Son chemin d’assembly est relatif au dossier du manifeste, son type est `Application`, son identifiant est fixe et son `VendorId` est `CHATOUF`.

Pour .NET 8, prendre les DLL et le fichier `.deps.json` dans `Chatouf.Revit.Addin/bin/Debug/net8.0-windows/`. Pour .NET 10, utiliser `Chatouf.Revit.Addin/bin/Debug/net10.0-windows/`. En Release, remplacer `Debug` par `Release`. Copier ensemble les fichiers d’une même variante ; ne pas mélanger les deux versions du cœur. Les PDB sont facultatifs. Ne pas distribuer les assemblies de l’API Revit : elles sont fournies par le Revit installé.

Relancer Revit avec le compte qui utilisera Chatouf. Le serveur s’ouvre même sans document, afin que l’initialisation et la liste soient immédiatement disponibles. Dans ce cas, `lire_contexte` renvoie une erreur invitant à ouvrir une maquette. Si le port est pris, le serveur ne démarre pas et Revit continue normalement. Fermer Revit avant toute mise à jour des fichiers. Pour désinstaller, retirer le manifeste et le sous-dossier `ChatoufRevit`, Revit fermé.

## Réglages et jeton

Les fichiers locaux sont sous `%LOCALAPPDATA%\ChatoufRevit\` :

| Fichier | Contenu |
|---|---|
| `reglages.json` | Facultatif : port et délai d’attente du fil Revit |
| `jeton.txt` | Secret aléatoire de 32 octets, encodé en base64url, conservé entre démarrages |
| `journal.log` | Diagnostic local, jamais le jeton |

Exemple de réglages :

```json
{
  "port": 47821,
  "attente_revit_secondes": 30
}
```

Port autorisé : 1 à 65535. Délai : 1 à 45 secondes, par défaut 30, pour rester sous le délai de 60 secondes de Chatouf. Une modification prend effet après redémarrage de Revit.

Le dossier et le jeton ont leur héritage de droits désactivé et n’autorisent que le compte courant. Un jeton absent est créé ; un jeton vide, invalide, illisible ou un chemin final de jeton redirigé par un lien empêche le démarrage. Il n’est pas remplacé silencieusement. Le journal est écrit dans ce dossier protégé. Si les droits interdisent aussi l’écriture du journal, aucun diagnostic sur disque ne peut être garanti : vérifier alors les droits du dossier et le journal de chargement des add-ins de Revit.

## Régler Chatouf

Dans le `mcp.json` utilisé par Chatouf, ajouter :

```json
{
  "mcpServers": {
    "revit": {
      "url": "http://127.0.0.1:47821/mcp",
      "bearer_token_env_var": "CHATOUF_REVIT_JETON"
    }
  }
}
```

Chatouf installé lit son `.env` dans son dossier de données (`<userData>\.env`, lecture dans `src/main/engine.ts` de Chatouf). Définir `CHATOUF_REVIT_JETON` dans cet environnement, avec la valeur du fichier local `jeton.txt`, au moyen de votre éditeur ou du mécanisme de configuration habituel. La configuration ci-dessus contient seulement le nom de variable. Ne pas copier le secret dans un message, une capture, le dépôt ou un journal. Ce lot ne lit ni ne modifie le fichier de secrets de Chatouf. Redémarrer Chatouf si nécessaire pour charger sa variable.

Dans les connecteurs MCP, relancer `revit` après ouverture de Revit. La liste doit contenir uniquement `lire_contexte`. `initialize`, `ping` et `tools/list` ne passent jamais par la file Revit. Aucun processus serveur distinct n’est nécessaire sur le poste réel.

## Comportement du transport et de la file

Le serveur utilise un socket TCP IPv4 lié exclusivement à `127.0.0.1`. Il traite une requête HTTP/1.1 par connexion et ferme celle-ci après sa réponse JSON. Le protocole ne crée pas de session. Versions MCP reconnues : `2025-06-18`, `2025-03-26`, `2024-11-05` ; une autre version demandée entraîne une proposition `2025-06-18`.

Après lecture d’en-têtes syntaxiquement valides, l’ordre est : hôte local avec port exact, origine locale avec même port si présente, jeton Bearer, chemin `/mcp`, méthode POST, type JSON, puis cadrage du corps. La comparaison des jetons utilise des empreintes SHA-256 et une comparaison à temps constant. Les contraintes de syntaxe, la limite d’en-têtes et la saturation des connexions peuvent refuser une connexion avant qu’une requête complète soit disponible. Il n’existe aucune adresse de santé.

Les en-têtes sont limités à 16 Kio, le corps à 1 Mio ; sa taille est vérifiée avant le premier octet du corps. La longueur explicite est obligatoire, tout encodage de transfert est refusé. Le délai global de lecture des en-têtes et du corps est de dix secondes. Huit connexions peuvent être traitées simultanément. Le délai d’écriture d’une réponse est de deux secondes.

La file accepte quatre demandes non terminées. Un événement externe réveille le fil Revit ; la notification de repos réessaie si Revit n’avait pas accepté le réveil. Chaque demande est contrôlée à nouveau avant son exécution. Les demandes expirées, annulées, déconnectées ou abandonnées à la fermeture ne sont pas exécutées ensuite. Une lecture API synchrone **déjà commencée** ne peut pas être interrompue : si son délai est atteint, son résultat est abandonné. Aucun appel de l’API Revit n’est effectué depuis le fil réseau.

## Données et limites du lecteur

Les sections sont indépendantes. Une section en échec contient `erreur`, les autres restent présentes, et le résultat MCP porte `isError: true`. Les textes provenant de Revit sont précédés de l’avertissement indiquant qu’il s’agit de données. Le chemin du document n’est jamais renvoyé.

Toutes les longueurs passent par `UnitUtils.ConvertFromInternalUnits(..., UnitTypeId.Meters)`. Chaque liste est limitée à 500 entrées ; son objet contenant porte `tronque: true` si la limite est dépassée. Dans `base_elevation`, les valeurs des points sont le Z de `SharedPosition`, dans les coordonnées partagées du lieu actif ; elles ne sont pas le Z interne. `elevation_projet_m` vient de `Level.ProjectElevation`. Ces conventions doivent être comparées aux valeurs affichées sur le poste.

Les types de murs sont limités au genre `Basic`. Les couches des murs et des sols viennent de leur structure composée ; une structure nulle produit une liste vide. L’épaisseur totale utilise alors `WallType.Width` ou le paramètre natif d’épaisseur de sol. Si elle reste indisponible, la section porte `erreur`, pour ne pas inventer une épaisseur nulle. Les fonctions des couches conservent les identifiants de l’énumération de l’API. Un matériau non affecté donne une chaîne vide.

La recherche de pli parcourt tous les `FamilySymbol` et teste `FamilyName` **et** `Name` sans tenir compte de la casse. Elle ne dépend pas des occurrences placées. Le paramètre `086EC_Clef ModeConstructif` est recherché dans les liaisons, puis dans toutes les nomenclatures à clés correspondantes, même si la première recherche échoue. Une nomenclature correspondante prend la priorité pour `liaison`. Ses clés sont lues par un collecteur restreint à la vue et le paramètre natif `REF_TABLE_ELEM_NAME`. Les valeurs sont les noms distincts des clés, pas les valeurs de toutes les occurrences du modèle. Hors nomenclature de clés, `valeurs` reste vide.

### Appels à confirmer après restauration et sur le poste

Note historique du lot 3 : les signatures n’avaient pas encore pu être vérifiées dans un paquet restauré lors de la rédaction de cette section. Les compilations et vérifications locales du lot 4 sont consignées plus haut. Les références Autodesk ci-dessous concernent la lecture ; les contrôles sur la maquette restent distincts de la compilation :

| Appels ou propriété | Incertitude restante |
|---|---|
| `ExternalEvent.Create`, `Raise`, `Dispose`, `UIControlledApplication.Idling` | Chargement 2026.5, réveil après boîte de dialogue ou mode d’édition, arrêt sans blocage |
| `Application.SubVersionNumber`, `VersionBuild` | Valeurs précises exposées par le poste 2026.5 |
| `Level.ProjectElevation`, `LEVEL_RELATIVE_BASE_TYPE` | Correspondance altimétrique au relevé du lot 2 ; 0 = projet, 1 = partagé |
| `BasePoint.GetProjectBasePoint`, `GetSurveyPoint`, `SharedPosition` | Coordonnées du lieu actif et comportement dans un document de famille |
| `HostObjAttributes.GetCompoundStructure`, `GetLayers`, `GetWidth`, paramètre d’épaisseur du sol | Cas sans couches et propriétés des types présents |
| `ViewSchedule.Definition.IsKeySchedule`, `KeyScheduleParameterName`, `Definition.CategoryId` | Nomenclature réellement à l’origine du paramètre du projet |
| `FilteredElementCollector(document, nomenclature.Id)` et `REF_TABLE_ELEM_NAME` | **Point le plus incertain :** exposition des éléments abstraits et de leurs noms. Si l’API échoue, `valeurs` reste vide et une erreur est signalée ; si aucun nom n’est exposé, la liste reste vide et doit être vérifiée manuellement |

Références consultées, sans reprise de code : [versions de l’application](https://help.autodesk.com/cloudhelp/2025/ENU/Revit-API/files/Revit_API_Developers_Guide/Introduction/Application_and_Document/Application_Functions/Revit_API_Revit_API_Developers_Guide_Introduction_Application_and_Document_Application_Functions_How_to_use_Application_properties_to_enforce_a_correct_version_for_your_add_in_html.html), [niveaux et base d’élévation](https://help.autodesk.com/cloudhelp/2018/ENU/Revit-API/Revit_API_Developers_Guide/Revit_Geometric_Elements/Datum_and_Information_Elements/Levels.html), [points de base](https://help.autodesk.com/cloudhelp/2026/ENU/Revit-API-MainReference/files/html/154074ae-d653-aaff-b84b-6336a1cbafaa.htm), [nom du paramètre de clé](https://help.autodesk.com/cloudhelp/2026/ENU/Revit-API-MainReference/files/html/c6fce00e-ec7c-dccb-7dcc-7297ab6368a9.htm), [paramètres natifs, dont Key Name](https://help.autodesk.com/cloudhelp/2026/ENU/Revit-API-MainReference/files/html/fb011c91-be7e-f737-28c7-3f1e1917a0e0.htm).

## Diagnostic

| Symptôme | Contrôle |
|---|---|
| Serveur injoignable | Revit ouvert, manifeste au bon emplacement, DLL de même variante, journal local, port des réglages identique à celui de Chatouf |
| Journal absent | Droits du dossier local ; chargement de l’add-in dans Revit ; compilation validée |
| Port déjà occupé | Autre instance de Revit ou autre application ; choisir un autre port et redémarrer |
| HTTP 401 | Variable de jeton absente, mal chargée ou différente du fichier local |
| HTTP 403 | Hôte ou origine extérieure, ou port différent ; utiliser l’URL indiquée |
| HTTP 404 / 405 | Chemin incorrect ou méthode différente de POST ; le GET automatique du SDK peut recevoir 405 normalement |
| HTTP 415 / 411 / 501 | Type de contenu incorrect, longueur absente ou encodage de transfert |
| HTTP 413 / 431 | Corps ou en-têtes trop volumineux |
| HTTP 408 / 503 | Client trop lent ou huit connexions déjà prises |
| « Revit occupé » | Fermer les boîtes de dialogue, sortir du mode d’édition, puis réessayer |
| `erreur` dans une section | Consulter le journal local ; conserver les autres sections pour comparaison |
| Aucun nom de clé | Vérifier le nom exact de la nomenclature et son paramètre de choix ; ne pas conclure que le mode constructif n’existe pas |

## Essai requis sur Revit 2026.5

1. Installer une variante compilée et ouvrir la copie `ESSAI_LOT2.rvt`.
2. Vérifier que Chatouf se connecte et ne liste que `lire_contexte`, même sans maquette ouverte.
3. Comparer les niveaux, les deux bases, les couches des types de sols choisis pour l'essai, les familles de pli et les noms de clés aux relevés manuels.
4. Contrôler que l’état modifié du document reste identique après vingt lectures successives.
5. Ouvrir une boîte de dialogue et demander une lecture : obtenir le message d’occupation avant soixante secondes, puis vérifier qu’une demande expirée n’est pas exécutée après fermeture de la boîte.
6. Fermer Revit pendant une demande et vérifier la libération du port. Essayer séparément la variante .NET 10 si le chargement .NET 8 échoue.

Un plantage de Revit arrête l’essai. Ces contrôles ne sont pas encore effectués.

### Compilation Revit 2027

`AnneeRevit` vaut `2026` par défaut. Pour 2027 :
```powershell
& "$env:LOCALAPPDATA\Microsoft\dotnet\dotnet.exe" build src/revit_addin/Chatouf.Revit.Addin -c Release -p:AnneeRevit=2027 -p:CibleAddin=net10.0-windows -p:Ecriture=true --configfile tests/revit_addin/NuGet.hors-ligne.config -p:NuGetAudit=false
```
Références locales dans `C:\Program Files\Autodesk\Revit 2027`, remplaçable avec `-p:DossierRevit=...`, sans Nice3point. Sorties et intermédiaires sous `bin/Revit2027` et `obj/Revit2027`. Pour le script de poste, `-AnneeRevit 2027` exige `-Variante net10` avec Installer.

## Lot 7A : création des voiles et des sols depuis une fiche

La compilation d'essai expose `creer_lot {fiche, empreinte, lot}`. La compilation normale ne l'expose pas.
Les lots disponibles sont `voiles-essai`, `voiles-reste`, `joints`, `cages` et les lots `sols-<nom>` inscrits dans `sols` de la fiche.
Les fiches validées version 2 sont lues dans `dossier_fiches`, par défaut `%LOCALAPPDATA%\ChatoufRevit\fiches`.
L'empreinte fournie est comparée au SHA-256 des octets du JSON avant utilisation.
Le réglage `documents_ecriture` accepte une liste de motifs sans casse, avec `*` comme seul joker ;
son défaut est `["ESSAI_*"]`. Une liste vide interdit toute écriture des lots 4, 5 et 7.
Les niveaux et types doivent exister par leur nom exact. Les décalages bas viennent de la fiche ;
les intérieurs s'arrêtent sous la dalle supérieure, les autres classes au niveau haut.
Un lot vide conserve une trace `cree`, contrôlable, sans transaction Revit. Cela permet de contrôler aussi un prérequis vide avant les sols. Une trace déjà présente n'est jamais recréée : elle est rejouée (voir « Rejeu, annulation et règles de fiche »).
Avant les lots suivants, `controler_lot` doit avoir enregistré un contrôle sans erreur du lot d'essai créé.
La réponse contient les comptages, au plus 50 refus, l'état, l'identifiant de trace et la durée en secondes.
Les compilations, tests console, tests Python et essais Revit sont à exécuter par le vérificateur.

### Sols calculés depuis les voiles posés

`creer_lot` exige un niveau, un type et un `decalage_m` dans la ligne du lot de sols de la fiche.
EF-11 exige les traces `cree` de `voiles-essai`, `voiles-reste` et `joints`, ainsi que `cages` si ce lot contient des voiles.
Chacune doit porter un `DernierControle` avec `nb_erreur == 0`, pour le même document et la même empreinte de fiche.
Un prérequis vide doit donc être créé et contrôlé, sauf `cages` vide.
Chaque voile est retrouvé par `UniqueId` et comparé à son relevé conservé ; un voile absent, modifié ou d'épaisseur incompatible fait refuser le lot en nommant le voile.
Les axes et les épaisseurs utilisés par le calcul viennent de `LocationCurve` et du type actuel dans la maquette.

Le cœur `ContoursSols.Calculer(segments, zones, reglages)` travaille en mètres, sans Revit.
Il coupe les axes aux intersections, fusionne les sommets à la plus grande demi-épaisseur près et prolonge les extrémités libres, y compris les angles ouverts selon la règle mutuelle, jusqu'à `FacteurProlongement × épaisseur` de chaque voile prolongé (`ReglagesContoursSols` : défaut 1,75, nombre fini ≥ 1).
Les voiles `exterieur`, `joint` et `interieur` forment le réseau des sols : les faces bornées séparées uniquement par des intérieurs sont fusionnées avant les seuils d'aire et de largeur de joint (0,50 m), les zones et les trémies ; chaque bord réel est décalé au nu selon son épaisseur, quel que soit son classement, et seuls les voiles des contours et des trémies figurent dans `VoilesBord`.
La ligne de chaque joint de la fiche (`FicheValidee.JointsPourSol`, paramètre facultatif `jointsFiche`) sépare les sols comme un voile de joint de la plus grande épaisseur de ses voiles, sur tout son tracé, ouvertures comprises (D-072) : bord au nu de chaque côté de la bande, jamais fusionnée. Les voiles du joint posés dans la demi-épaisseur de la bande, à 1 cm près (`ToleranceLigneJoint`), y sont ramenés, sans doublon ; le bout d'un voile qui aboutit dans une ouverture n'est donc plus une extrémité libre. La ligne ne crée aucun élément Revit : le lot `joints` ne crée que les voiles.
Les cloisons libres ne créent ni trou ni signalement ; seules les extrémités des voiles `exterieur`, `joint` et `cage` qui ne touchent rien dans le graphe complet sont signalées, et le réseau des cages reste distinct, sans voiles intérieurs.
Le réglage `aire_min_sol` de `reglages.json` fixe l'aire minimale en m² (défaut : 1 ; nombre fini positif ou nul).
Les anneaux fermés de classe `cage` donnent les trémies au nu intérieur des voiles de cage ; une cage ouverte est signalée.
Les zones découpent les faces sans épaisseur de bord et ne s'appliquent qu'au sol dont le niveau est `niveaux.bas`.
Le décalage de zone remplace celui du sol ; les parties hors zone gardent le décalage de la fiche.
Une cage qui touche le bord du sol produit une découpe du contour ; les ouvertures strictement intérieures restent des trémies dans l'esquisse. Les voiles `interieur` listés dans `voiles` d'une cage de la fiche (cage déclarée à la main ou voile qui ne borde la cage que sur une partie) entrent dans le réseau des cages et ferment la trémie ; les autres voiles intérieurs, par exemple ceux qui sont dans la cage, en restent exclus (D-070).

Un groupe de transactions rassemble le lot ; chaque sol a sa transaction et sa sous-transaction, avec refus individuel.
Les sols sont structurels, au type et au niveau demandés, avec un décalage vérifié après application.
La trace conserve la demande de chaque sol (contour, trémies, décalage), sa surface, sa zone, ses voiles de bord et les `extremites_libres`.
Les faces fermées sont créées même lorsqu'une autre partie du réseau reste ouverte. Si aucune face ne peut être créée, la trace conserve néanmoins les extrémités libres.
La réponse et `controler_lot` donnent un constat `a_verifier`, règle `SOL-OUVERT`, par extrémité libre.
Le contrôle compare chaque sol à sa demande, décalage compris, compte les demandes refusées ou absentes et écrit `DernierControle`.
Les anciens `SolLot` se relisent avec un décalage nul ; les appels unitaires du lot 4 gardent leur format.

Les cas synthétiques sont dans `tests/revit_addin/Chatouf.Revit.Tests/Lot7Sols.cs` : rectangle, L, U, double joint, cages, zones, réseau ouvert, prolongement, épaisseurs différentes, garde EF-11 et compatibilité des traces.
Correction des sols du 2026-11-21 : cœur compilé en .NET 8 et .NET 10, 293/293 contrôles C# réussis ; les six compilations de l'add-in, les tests Python et la validation dans Revit restent à effectuer par Claude pour cette correction.

### Rejeu, annulation et règles de fiche (tâche 5)

Ces règles remplacent, pour les outils d'écriture, les mentions historiques du lot 4 ci-dessus (copie `ESSAI_LOT4`, un seul élément par annulation, lot annulé sans effet).

- **Documents :** les outils d'écriture s'appliquent aux documents autorisés par `documents_ecriture`. Les descriptions MCP de `creer_lot`, `controler_lot` et `creer_vue_controle` commencent par « Charger d'abord le skill bim-voiles ou bim-sols du coffre BIM si ce n'est pas fait. » (D-042).
- **Rejeu vérifié** (`creer_voiles`, `creer_sols`, `creer_lot`) : quand la trace existe, chaque élément est cherché par `UniqueId` dans le document de la trace, sans aucune création. Tous présents : `rejeu: true`. Un ou plusieurs absents : état `elements_absents`, liste des absents, trace mise à jour et `DernierControle` effacé (la garde EF-11 des sols se ferme). Si tous reviennent (par exemple après Ctrl+Z), la trace reprend `cree` ou `cree_partiel`. Une trace `en_attente` répond `etat_indetermine`. `creer_lot` refuse le rejeu d'une trace issue d'une autre empreinte de fiche. La décision est la fonction pure `ComparaisonLot.Rejeu`.
- **Annulation** (`annuler_lot`) : accepte les traces `cree`, `cree_partiel` et `elements_absents`, quel que soit le nombre d'éléments. Chaque élément présent est relu et comparé **en entier** (`ComparaisonLot.Ecarts`, paramètres libres compris, EF-14) ; ses faces sont inspectées par `Document.IsPainted`. Un seul élément modifié, peint ou illisible fait tout refuser, sans rien supprimer (`ComparaisonLot.Annulation`). Sinon les éléments présents sont supprimés dans une seule transaction (contrôle des dépendants D-035 inchangé). La trace passe à `annule` puis est **archivée** dans `lots\archives\<id>-<guid>.json` : le même identifiant de lot peut être recréé seulement si aucun élément de ses archives ne subsiste dans le même document. Sans trace active, `creer_voiles`, `creer_sols` et `creer_lot` lisent toutes les archives de cet identifiant et cherchent leurs `UniqueId`. Si un élément existe encore (annulation non enregistrée, Ctrl+Z), refus : « éléments d'un lot annulé encore présents : … ; enregistrer ou fermer sans enregistrer, puis annuler de nouveau ». Une archive d'un autre document ne bloque pas la création (`ComparaisonLot.Recreation`). Sans élément présent, la trace est archivée sans transaction. Une ancienne trace `annule` encore active est archivée si aucun de ses éléments n'est présent.
- **Peinture** (D-034) : `controler_lot` ajoute `DEM-PEINTURE`, à vérifier, pour chaque élément dont une face est peinte. Le parcours des faces n'a pas été essayé dans Revit.
- **Règles de fiche** (D-040), seulement pour une trace issue d'une fiche ; `creer_lot` inscrit `classement` pour chaque voile de la demande, et une trace sans ce champ ne reçoit pas les règles de voile :
  - `BIM-VOI-006` : voile `exterieur`, `joint` ou `cage`, haut au niveau demandé, décalage haut 0 à ± 0,01 m ;
  - `BIM-VOI-007` : voile `interieur`, décalage haut égal à celui de la demande (−`dalle_superieure_m`) à ± 0,01 m ;
  - `BIM-SOL-005` : contour relevé égal au contour demandé dans la trace (calculé au nu intérieur), à 1 cm par sommet, sans sommet en plus ni en moins ;
  - `BIM-SOL-007` : aucun sol du lot ne recouvre l'intérieur d'un autre ; un simple contact est admis, un profil illisible est en erreur.
  Les identifiants sont ceux du coffre BIM (`Coffre BIM/regles/`).

Tests synthétiques : `tests/revit_addin/Chatouf.Revit.Tests/Lot7.cs` et `Lot7Sols.cs` (« réserves : … »). Rien de cette partie n'a été essayé dans Revit.

### Types de travail `AI_` et `promouvoir_types` (tâche 6)

- **Création :** `creer_lot` crée chaque élément dans le type `AI_<type de la fiche>` (D-013, D-048). Le préfixe s'ajoute au nom de la fiche quel qu'il soit : aucun gabarit particulier n'est supposé. Le type de la fiche doit exister (EF-7). Un type `AI_` absent est dupliqué du type de la fiche dans une transaction du groupe du lot, avant les éléments ; un type `AI_` présent doit avoir la même nature, le même nombre de couches et la même épaisseur, sinon refus avant toute transaction. Un type de fiche commençant par `AI_` est refusé. La trace note `types_ai` ; la demande garde le type de la fiche.
- **Contrôle :** `DEM-TYPE` juge conformes le type demandé `X` et son type de travail `AI_X`, rien d'autre.
- **`promouvoir_types {fiche, empreinte, motif_ecarts_acceptes?}`** (écriture, destructif, après accord de l'utilisateur) : prend les lots de la fiche dans le document actif (même nom, même empreinte, même chemin), tous `cree` ou `cree_partiel`, sinon refus. Relance le contrôle de chaque lot et enregistre son `DernierControle` (D-017 A2). Refus s'il reste une `erreur` sans motif (1 à 500 caractères, sans caractère de contrôle). Sinon, une seule transaction : `AI_X` vers `X` pour chaque élément présent inchangé depuis son relevé de trace ; un élément déjà en `X` est compté ; un élément d'un autre type est signalé et laissé tel quel (EF-14). Avant promotion, chaque candidat est relu et comparé en entier à la trace (`TypesAi.DeciderElement`, `ComparaisonLot.Ecarts`). Un candidat retouché est signalé avec « retouché depuis la création » dans `motifs_signales`, sans promotion ni remplacement de son relevé d'origine. Seuls les identifiants des types `AI_` réellement quittés par les éléments promus sont retenus, dédoublonnés, puis supprimés après régénération s'ils n'ont plus aucune occurrence ; un type homonyme d'une autre catégorie reste intact ; chaque suppression est isolée dans une sous-transaction. Seul le retour contenant exactement le type demandé valide sa suppression ; tout autre retour ou une exception de `Delete` annule uniquement cette sous-transaction et conserve le type et ses dépendants. La promotion continue. Après validation, les relevés des éléments promus deviennent la référence de la trace et `promotion {date, motif, signales}` y est écrit (EF-15). Réponse : promus, déjà promus, signalés, absents par lot, bilans de contrôle, types supprimés (`types_supprimes`) et conservés (`types_conserves`), et `types_dependants` : liste `{ type, dependants: [{ id, classe, categorie }], motif }`. Classe .NET et nom de catégorie sont mémorisés avant suppression et annulation (chaîne vide si absents). Une exception de `Delete` donne des dépendants vides et son motif, aucun identifiant supprimé ne pouvant être récupéré. Chaque type conservé est journalisé avec ses dépendants et son motif.
- Tests : `tests/revit_addin/Chatouf.Revit.Tests/Lot7Types.cs`. La duplication, `ChangeTypeId` et la suppression des types n'ont pas été essayés dans Revit (tâche 10).

### Lecture des éléments et mesure d'exactitude (tâche 7)

- **`lire_elements {categorie?, limite?, apres?}`** (lecture seule, compilation d'essai seulement) : aucune garde de nom ni d'écriture, lit aussi un document ouvert en lecture seule (référence). `categorie` : `murs`, `sols` ou `tous` (défaut) ; `limite` 1 à 2000 (défaut 500) ; `apres` : identifiant. Murs droits : `id, categorie, type, niveau_bas, decalage_bas_m, niveau_haut` (`null` sans contrainte), `decalage_haut_m, hauteur_m, epaisseur_m, debut{x_m,y_m}, fin{x_m,y_m}, structurel`. Sols : `id, categorie, type, niveau, decalage_m, epaisseur_m, surface_m2, boucles` (boucles fermées reconstituées par chaînage, contour puis ouvertures dans l'ordre de l'esquisse). Mur courbe, sol incliné ou déformé (boîte englobante plus haute que l'épaisseur), contour courbe ou lecture impossible : `{id, categorie, illisible: true, motif}`. Repère interne du projet, mètres arrondis au dixième de millimètre. Tri par identifiant, `total` toujours donné, `suivant` tant qu'il reste des éléments ; seuls les éléments de la page sont relus.
- **`tests/comparer_reference.py`** (seul calcul de l'exactitude) : `python tests/comparer_reference.py reference.json essai.json [--fiche fiche.json] [--exclure-petits-sols NIVEAU SURFACE_M2]... --sortie rapport.json`. Entrées : une page, une liste de pages (pages incomplètes refusées) ou une liste d'éléments. Mur retrouvé : murs de même épaisseur (± 0,01 m), mêmes niveaux et décalages (hauteur à ± 0,01 m sans contrainte haute), colinéaires (angle ≤ 0,2°, distance latérale ≤ 0,01 m), couvrant ≥ 99 % de l'axe avec extrémités à ± 0,01 m (découpage non pénalisé). À défaut, au moins deux murs parallèles dont l'emprise réunie est celle du mur de référence à ± 0,01 m (joint, forme `deux_murs`, à signaler). En dernier recours (D-073, forme `voile_continu`), des murs colinéaires de même épaisseur et mêmes niveaux qui couvrent la référence la retrouvent même s'ils débordent de son étendue : un voile continu retrouve ainsi tous les murs bout à bout entre lesquels la référence découpe son tracé. Pour chaque voile ainsi utilisé, `excedents` donne la longueur qu'aucun mur colinéaire de la référence ne couvre, au-delà de 0,01 m (voile posé à travers une baie, par exemple) ; cette liste n'entre pas dans le taux. Sol retrouvé : type équivalent (`AI_X` ≡ `X`), même niveau, décalage ± 0,01 m, même nombre de boucles, surface à 1 %, distance maximale entre contours ≤ 0,01 m (échantillonnage tous les 2 cm). Exclusions passées en argument (D-049) : hors dénominateur, un sol de l'essai qui les reproduit n'est pas inventé. Inventés : éléments lisibles de l'essai sans correspondant ; avec `--fiche`, ceux qui ne sont pas non plus dans la fiche (voile d'un lot, même épaisseur, extrémités à ± 0,01 m ; sol : lot de même niveau et type équivalent). Les références illisibles restent au dénominateur et comptent comme non retrouvées, dans `illisibles.reference` et jamais dans `manquants` ; `note_illisibles` le rappelle. Parmi les murs colinéaires, seuls ceux qui ajoutent plus de 1 cm de couverture sont retenus : les copies superposées figurent dans `doublons` et restent inventées, même si leur géométrie figure dans la fiche. Un découpage contigu reste accepté. Rapport : `exactitude`, `exclus`, `retrouves`, `doublons`, `manquants` (écart le plus proche), `inventes`, `dans_fiche`, `illisibles`, `ecarts_regles` (type, structurel), `excedents`, `parametres`.
- Tests : `tests/revit_addin/Chatouf.Revit.Tests/Lot7Lecture.cs`, `tests/test_comparer_reference.py`. `lire_elements` n'a pas été essayé dans Revit (tâche 10).

### Scripts du lot 7 (tâche 9)

- **Vérifier sur ce PC** : `powershell -NoProfile -ExecutionPolicy Bypass -File tests/revit_addin/verifier_lot7.ps1 -SortieTests <dossier hors dépôt>` enchaîne les tests Python, `verifier_lot5.ps1` (six compilations, isolation des DLL sur neuf noms d'outils, contrôles C#, script du lot 5), `test_poste_lot7.ps1` et `verifier_coffre.ps1` ; code de sortie non nul au premier échec.
- **Paquet de poste** : `poste_lot7.ps1`, `comparer_reference.py` à côté, `addin/net10/ChatoufRevit.addin` et `addin/net10/ChatoufRevit/…` (compilation d'essai Revit 2027).
- **`poste_lot7.ps1 -Action Installer|Desinstaller|Reinitialiser|Fiches|Scenario`** (Revit 2027, `net10`) : installation avec sauvegarde `avant-lot7`, restauration à la désinstallation, archivage des traces par renommage. La vérification des cibles refuse aussi les liens et jonctions dans tous les parents existants jusqu'à la racine du lecteur, racine attendue comprise. `Fiches` copie les fiches du dossier `fiches` du paquet (ou `-SourceFiches`) ; `valider` publie toujours hors du dépôt, par défaut directement dans le dossier de l'add-in, vers `%LOCALAPPDATA%\ChatoufRevit\fiches` en lecture seule : une fiche identique est ignorée, une fiche différente de même nom est refusée, jamais remplacée.
- **Scénarios** (`-Scenario`, un seul Revit ouvert, compilation d'essai démarrée) : **S1** fiche synthétique publiée par le script (5 voiles, 1 sol, à `-OrigineX/-OrigineY`, défaut 500 m) : catalogue et annotations, `voiles-essai`, refus EF-11 du sol, contrôle, rejeu, `voiles-reste`, `joints`, sol, lecture (types `AI_`), `promouvoir_types`, annulation des quatre lots ; **S2** empreinte fausse refusée ; **S3** fiche réelle `-Fiche` : `voiles-essai`, `voiles-reste`, `joints`, `cages` avec contrôle après chacun (arrêt si erreur), puis chaque lot de sols de la fiche, durées et lecture `essai_s3.json` ; une relance accepte la réponse de rejeu sans comptages, refus ni constats, et note « rejeu » sans recréer ; **S4** sur `REFERENCE_RDC.rvt` : `reference.json` et comparaison à elle-même (100 %, zéro inventé) ; **S5** `comparer_reference.py reference.json essai_s3.json --fiche … --exclure-petits-sols <-NiveauExclusion> <-SurfaceExclusion>` (mesure indicative) ; **S6** après fermeture sans enregistrer et réouverture : `elements_absents`. Réponses JSON et `rapport.txt` dans `-Sortie` (défaut `Bureau\Resultats_Lot7`), jeton masqué.
- La fiche de S1 est écrite directement au format lu par l'add-in, sans passer par `analyser` et `valider` (écart au plan, voir `verdict-9.md`).

Contrôle `DEM-POSITION` des voiles : le relevé contient désormais `raccords`, facultatif, avec les murs raccordés (identifiant et épaisseur en mètres) pour chacune des deux extrémités de la `LocationCurve`. Lecture par `get_ElementsAtJoin(int)`, propriété `LocationCurve.ElementsAtJoin(System.Int32)` documentée dans RevitAPI.xml 2027. Sans ce champ, la règle ancienne reste applicable. Avec un raccord, un allongement ou raccourcissement est accepté si la distance perpendiculaire à l’axe demandé est inférieure à 1 cm et si la distance au point demandé ne dépasse pas la demi-épaisseur du voisin le plus épais, plus 1 cm. Chaque extrémité est vérifiée, dans les deux sens possibles. Le constat conforme mentionne « raccord Revit », la distance et le voisin utilisé. Les autres écarts restent des erreurs.

Le script de poste traite le texte exact `FileRevit.EcritureEnCours` sans renvoyer l’écriture : lecture de `rapport_lot` environ toutes les 5 secondes, au plus 15 minutes depuis le premier appel. `en_attente` et `etat_indetermine` ne confirment rien. Une création confirmée (`cree` ou `cree_partiel`) reprend avec les comptages de la trace ou ses éléments/refus ; le rapport porte « réponse tardive, état relu par rapport_lot ». Une annulation exige `annule` ; une promotion exige une nouvelle date de promotion dans les traces concernées. Le détail de nettoyage des types ne peut pas être reconstruit depuis ces traces. Sans trace active, `rapport_lot` renvoie la dernière archive du même identifiant avec `archivee: true` et `date_archivage` (dernière écriture UTC du fichier, au format ISO 8601). Une trace active conserve sa priorité et sa réponse habituelle. Le script exige une date archivée supérieure ou égale au début de son attente : une ancienne archive ne confirme jamais une nouvelle annulation. À toute interruption du suivi, ne rien renvoyer et relire la trace avant reprise. Le délai de `FileRevit` est inchangé.
La garde EF-11 avant les sols (`EcartsGeometrie`) utilise la même fonction pure de raccord que le contrôle de position, entre axe initial et relevé actuel. Seuls les raccords actuels justifient cette tolérance ; les autres différences géométriques, types, catégories, niveaux et décalages restent contrôlés, ainsi que les altitudes à 1 mm. La comparaison complète des relevés reste inchangée. Les segments des sols utilisent toujours les axes actuels relus dans Revit.
