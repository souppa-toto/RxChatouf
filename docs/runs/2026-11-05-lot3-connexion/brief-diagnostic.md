# Brief Codex — Lot 3 : diagnostic temporaire de la lecture des sols

## Objectif

Sur le poste (Revit 2026.5, add-in net8), `lire_contexte` diffère de ce que Revit affiche pour `ESSAI_LOT2.rvt` :

- `EC_DALLE_BA_23` est visible dans l'Arborescence sous Sols › Sol (1 couche B25, 0,23 m), mais absent de `types_sols`. Les 11 autres types de Sols › Sol sont lus, ainsi que `Béton - 300 mm`, type de la catégorie Fondation.
- `EC_DALLE_DAP_16+5+2` est lu à 2 couches (B25 0,07 ; Béton Préfabriqué 0,16). Revit affiche 3 couches (B25 0,02 ; B25 0,05 ; Béton Préfab 0,16).

Ajoute un diagnostic qui donne les faits nécessaires pour expliquer ces écarts. Ne cherche pas à les corriger et ne modifie pas la lecture existante.

## Conception imposée

- **Compilation distincte.** Dans `Chatouf.Revit.Addin.csproj` : la propriété MSBuild `Diagnostic=true` définit la constante `DIAGNOSTIC`, en conservant les constantes existantes. Sans cette propriété, le comportement et la sortie JSON restent exactement ceux d'aujourd'hui.
- **Aucun nouvel outil MCP, aucune modification du cœur** (`Chatouf.Revit.Core`, `tools/list` inchangé).
- Sous `#if DIAGNOSTIC` uniquement, `LecteurContexte.Lire()` ajoute une section `"diagnostic_sols"`, via la méthode `Section` existante.
- Le code du diagnostic va dans un nouveau fichier `src/revit_addin/Chatouf.Revit.Addin/DiagnosticSols.cs`, entièrement sous `#if DIAGNOSTIC`.
- Le script de poste n'a pas à changer : `-Action Controler` enregistre déjà la réponse dans `lire_contexte.json`.

## Contenu de `diagnostic_sols`

Chaque bloc ci-dessous est indépendant : l'échec d'un bloc écrit `{"erreur": "<type de l'exception> : <message>"}` à sa place, sans perdre les autres. Ce message reste sur le poste et sert au diagnostic. Listes limitées à 500 éléments, avec `"tronque": true` au-delà. Longueurs en mètres par `UnitUtils.ConvertFromInternalUnits`.

1. `documents` : pour chaque document de `Application.Documents` : `titre`, `chemin` (`PathName`), `actif` (même document que `ActiveUIDocument.Document`), `lie` (`IsLinked`), `famille`, `modifie`, `workshared`.
2. `methodes` : nombre d'éléments et liste, pour chacune de ces collectes :
   - `of_class_floor_type` : `OfClass(typeof(FloorType))` ;
   - `categorie_sols` : `OfCategory(BuiltInCategory.OST_Floors).WhereElementIsElementType()` ;
   - `categorie_fondations` : `OfCategory(BuiltInCategory.OST_StructuralFoundation).WhereElementIsElementType()`.

   Pour chaque élément : `id`, `nom`, `classe` (`GetType().Name`), `famille` (`FamilyName` si `ElementType`), `categorie` (nom, ou vide).
3. `recherche_noms` : parmi tous les éléments de `WhereElementIsElementType()` sur tout le document, ceux dont le nom contient `DALLE_BA_23` ou `DALLE_DAP`, sans tenir compte de la casse, avec les mêmes champs, plus les valeurs des paramètres `ALL_MODEL_TYPE_NAME` et `SYMBOL_NAME_PARAM` si présents.
4. `couches` : pour chaque type de `recherche_noms` qui est un `HostObjAttributes` : `id`, `nom`, puis, à partir de `GetCompoundStructure()` : `structure_nulle` ; `nb_couches_getlayers` ; `LayerCount` ; `largeur_totale_m` ; indices de première et dernière couche du noyau ; `IsVerticallyCompound` ; `VariableLayerIndex` ; `StructuralMaterialIndex`. Pour chaque élément de `GetLayers()` : `index`, `fonction`, `epaisseur_m`, `materiau_id`, `materiau`, `layer_id`. Pour chaque index de `0` à `LayerCount - 1` : `fonction`, `epaisseur_m`, `materiau_id` par les accesseurs à l'index (`GetLayerFunction`, `GetLayerWidth`, `GetMaterialId`).

Vérifie chaque API dans les références du paquet NuGet restauré. Si l'une n'existe pas sous ce nom, omets le champ et signale-le dans ton résumé. Signale tout appel incertain : il ne pourra être essayé que sur le poste.

## Contraintes

- **Lecture seule stricte :** aucune `Transaction`, `SubTransaction`, `TransactionGroup`, `Regenerate`, `Save`, ni écriture de paramètre ou de fichier.
- Pas de nouvelle dépendance. `TreatWarningsAsErrors` reste actif.
- N'écris que dans `src/revit_addin/Chatouf.Revit.Addin/` et `tests/revit_addin/` si un test simple du cœur le demande. Ne modifie pas `Chatouf.Revit.Core`, `tests/revit_addin/poste/`, `docs/`, ni rien dans `00 - WIP\clone`.
- Ne commite rien. Pas de sous-agent : tout doit être écrit avant ta fin de tâche.

## Critères d'acceptation

1. Compilation sans avertissement, en `net8.0-windows` et `net10.0-windows`, avec et sans `-p:Diagnostic=true`, sans DLL Revit en sortie.
2. La compilation normale ne contient ni `diagnostic_sols` ni le type `DiagnosticSols`.
3. Les tests console existants passent sans changement.
4. Aucun appel interdit dans le nouveau code ; `git diff` limité au `.csproj`, à `LecteurContexte.cs` (bloc `#if DIAGNOSTIC`) et au nouveau fichier.

## Environnement

SDK : `C:\Users\sabin\AppData\Local\Microsoft\dotnet\dotnet.exe` (10.0.403), hors du PATH. Mets `DOTNET_CLI_TELEMETRY_OPTOUT=1`. Revit n'est pas installé sur ce PC. Si tu ne peux pas lancer `dotnet` ou NuGet, dis-le clairement, sans annoncer de résultat non exécuté : Claude compilera et lancera les tests.

Ne lis pas et n'affiche pas `.env`. Ne lis ni ne modifie `C:\Users\sabin\Desktop\Toufik AI\Cerveau\Feriak Cerveau`.

Termine par un résumé, les modifications, les résultats de tests et les problèmes rencontrés.
