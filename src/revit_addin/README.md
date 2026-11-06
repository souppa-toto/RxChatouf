# Chatouf Revit — lot 3

Add-in Revit 2026, destiné au poste 2026.5, avec un seul outil MCP : `lire_contexte`. Il lit le document actif sur le fil de l’API. Aucun document n’est ouvert par le serveur et aucune modification de maquette n’est effectuée.

État de vérification : voir le [verdict de Claude](../../docs/runs/2026-11-05-lot3-connexion/verdict.md).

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

Aucune signature n’a pu être vérifiée dans un paquet restauré. Les références Autodesk ci-dessous confirment plusieurs des propriétés de lecture ; cette liste recense tous les points qui restent à confirmer à la compilation ou sur la maquette :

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
3. Comparer les niveaux, les deux bases, les couches de `EC_DALLE_BA_23` et `EC_DALLE_DAP_16+5+2`, `PLI DE DALLE` et les noms de clés aux relevés manuels.
4. Contrôler que l’état modifié du document reste identique après vingt lectures successives.
5. Ouvrir une boîte de dialogue et demander une lecture : obtenir le message d’occupation avant soixante secondes, puis vérifier qu’une demande expirée n’est pas exécutée après fermeture de la boîte.
6. Fermer Revit pendant une demande et vérifier la libération du port. Essayer séparément la variante .NET 10 si le chargement .NET 8 échoue.

Un plantage de Revit arrête l’essai. Ces contrôles ne sont pas encore effectués.
