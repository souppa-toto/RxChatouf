# Lot 5A — Contrôles par calcul et coffre BIM : plan d'implémentation

> **Pour l'exécution :** ce plan est exécuté tâche par tâche par `/codex-workflow` (règle du projet, ET-7) : Claude écrit un brief par tâche à partir de ce document, Codex exécute, Claude vérifie lui-même, revue Codex à la fin. Les étapes utilisent des cases (`- [ ]`) pour le suivi. **Rien n'est lancé tant que l'utilisateur n'a pas autorisé le lot 5** (`plan.pdf`).

**Objectif :** ajouter à l'add-in deux outils, `controler_lot` (lecture) et `creer_vue_controle` (écriture), créer le coffre BIM limité aux voiles et aux sols, puis prouver dans Revit 2027 que des erreurs introduites volontairement sont détectées.

**Architecture :** les règles calculables vivent dans le cœur `Chatouf.Revit.Core`, sans type Revit, donc testables sans Revit. L'add-in lit Revit, appelle le cœur et renvoie des constats classés. Le contrôle compare la maquette à la **demande conservée dans la trace du lot** et aux règles du coffre, désignées par un identifiant stable. Le coffre BIM est un dépôt Git local séparé, en Markdown, sans dépôt distant.

**Technique :** C# (.NET 8 et .NET 10), API Revit 2026 et 2027, MCP sur HTTP local, PowerShell 5.1 pour les scripts, Markdown et Git pour le coffre.

**Spec :** `docs/spec/cahier-des-charges.pdf` (EF-9, EF-10, EF-12, EF-16, ET-3, ET-4, ET-5, lot 5). Notes : `docs/study/06-brique-6-controle.md`, `docs/study/05-brique-3-connaissances.md`. Décisions : D-012, D-013, D-033 à D-037.

## Périmètre

| Dans ce plan (5A) | Hors de ce plan |
|---|---|
| `controler_lot`, `creer_vue_controle`, demande conservée dans la trace | `appliquer_correction`, `promouvoir_types`, préfixe `AI_` (lot 7) |
| Coffre BIM : règles voiles et sols, texte des skills | **5B** : skills chargés dans une copie de Chatouf, test de déclenchement par un modèle (copie de Chatouf et appels payants, autorisations distinctes) |
| Essai par script sur ce PC, Revit 2027, fichier `ESSAI_LOT5.rvt` | Contrôle sur Revit 2026 (réserve 1 du lot 4) |
| | Comparaison au DXF et à la fiche du lot 1 (lot 7) ; réserves 2 et 3 du lot 4 (peinture, rejeu) |

Le critère « skill déclenché au bon moment » du cahier des charges relève de 5B : le lot 5 ne sera clos qu'après 5B, ou avec une réserve décidée par l'utilisateur.

## Contraintes globales

- Cœur `Chatouf.Revit.Core` : aucun type Revit, aucun `#if`. Tout appel Revit est dans `Chatouf.Revit.Addin`, sous `#if ECRITURE`.
- La compilation normale reste en lecture seule : aucun des noms `controler_lot`, `creer_vue_controle` dans sa DLL.
- Aucun `Save` ni `SaveAs`. Aucune exécution de code libre, aucun chargement d'extension (ES-1). Écoute sur `127.0.0.1`, jeton exigé : inchangé.
- Écriture refusée si le document actif ne s'appelle pas `ESSAI_LOT4` ou `ESSAI_LOT5` (ES-4).
- Aucune nouvelle dépendance. `TreatWarningsAsErrors` reste actif. Six compilations sans avertissement (2026 : net8 et net10 ; 2027 : net10 ; avec et sans `Ecriture`).
- Messages en français. Toute erreur d'outil : `isError` et message clair, jamais de boîte de dialogue.
- Tolérance de position : **0,01 m** (± 1 cm, décision de l'utilisateur). Classements : `erreur`, `a_verifier`, `a_reprendre`, `conforme` (EF-12).
- Couleurs de la vue (D-013) : rouge `erreur`, orange `a_verifier`, bleu `a_reprendre`. Elles ne s'appliquent qu'à la vue de contrôle.
- L'IA ne décide pas de la conformité : le classement vient du calcul (D-013).
- Codex ne commite rien, n'installe rien, ne lance pas Revit, ne lit pas `.env`, ne touche ni à `00 - WIP\clone`, ni à `Feriak Cerveau`, ni à `poste_lot3.ps1`, `poste_lot4.ps1`, `DiagnosticSols.cs`.
- Deux corrections au plus par tâche ; au-delà, retour vers l'utilisateur.
- Tests console : ils se lancent avec une sortie hors dépôt (`-p:OutputPath=<dossier temporaire>`), le dossier `bin/lot4/essais` étant verrouillé.

## Points de revue

Cas que le cahier des charges ne nomme pas et qui feraient mal à l'usage. Chacun a son test dans la tâche indiquée.

1. **Voile dont les extrémités sont dans l'ordre inverse de la demande** (mur retourné ou tracé de droite à gauche) : conforme, pas une erreur de position. Tâche 2.
2. **Écart égal à la tolérance, ou bruit numérique** (`2,7000000000000015`, `0,0100000001`) : pas de fausse alarme ; une valeur non finie est une erreur. Tâche 2.
3. **Élément devenu illisible** (voile transformé en arc, profil de sol courbe, paramètre absent) : un constat `erreur` « relevé impossible », l'outil ne plante pas et contrôle le reste. Tâche 3.
4. **Trace ancienne ou dans un autre état** (créée avant le lot 5 donc sans demande, `annule`, `en_attente`, autre document) : refus clair, jamais un faux « conforme ». Tâche 3.
5. **Maquette contenant beaucoup de murs et de sols hors lot** (un vrai projet) : liste bornée à 50 identifiants avec le total, sans réponse géante. Tâche 3.

---

## Structure des fichiers

| Fichier | Rôle |
|---|---|
| `src/revit_addin/Chatouf.Revit.Core/DepotLots.cs` (modifié) | `TraceLot` porte la demande ; `DepotLots.Lister()` |
| `src/revit_addin/Chatouf.Revit.Core/ValidationLot.cs` (modifié) | Garde de fichier élargie à `ESSAI_LOT5` |
| `src/revit_addin/Chatouf.Revit.Core/ControleLot.cs` (créé) | Règles calculables, constats, classement, couleurs |
| `src/revit_addin/Chatouf.Revit.Addin/TraiteurLot4.cs` (modifié) | Enregistre la demande à la création |
| `src/revit_addin/Chatouf.Revit.Addin/CatalogueLot5.cs` (créé) | Définitions MCP des deux outils |
| `src/revit_addin/Chatouf.Revit.Addin/TraiteurLot5.cs` (créé) | Lecture Revit, contrôle, vue en couleur |
| `src/revit_addin/Chatouf.Revit.Addin/TraiteurEssai.cs` (créé) | Aiguille un appel vers le traiteur du lot 4 ou du lot 5 |
| `src/revit_addin/Chatouf.Revit.Addin/ApplicationChatouf.cs` (modifié) | Branche le catalogue réuni et `TraiteurEssai` |
| `tests/revit_addin/Chatouf.Revit.Tests/Lot5.cs` (créé) | Tests sans Revit |
| `tests/revit_addin/poste/poste_lot5.ps1`, `test_poste_lot5.ps1` (créés) | Scénarios d'essai et leur test |
| `tests/revit_addin/verifier_lot5.ps1`, `verifier_coffre.ps1` (créés) | Vérification complète ; accord entre le code et le coffre |
| `..\Coffre BIM\` (hors dépôt, créé par Claude) | Règles, décisions, texte des skills |

---

### Tâche 1 : la trace conserve la demande

**Fichiers :** modifier `DepotLots.cs`, `ValidationLot.cs`, `TraiteurLot4.cs` ; tests dans `Lot5.cs` (créé, méthode `TesterLot5` appelée depuis `Program.cs` comme `TesterLot4`).

**Interfaces produites :**
- `public sealed record TraceLot(string IdLot, string Etat, string CheminDocument, ReleveElement[] Elements, JsonElement? Demande = null)`
- `public IReadOnlyList<TraceLot> DepotLots.Lister()` : toutes les traces lisibles du dossier ; une trace illisible est ignorée, pas fatale.
- `ValidationLot.Document(string titre)` accepte `ESSAI_LOT4` et `ESSAI_LOT5`, sans tenir compte de la casse ni de `.rvt`.
- `TraiteurLot4.Creer` enregistre `appel.Arguments` dans `Demande`, dès la trace `en_attente`.

- [ ] **Étape 1 : écrire les tests qui échouent**

```csharp
await Test("lot5 : la trace conserve la demande", () => {
    var depot = new DepotLots(DossierTemporaire());
    var demande = Json("""{"id_lot":"l5","voiles":[{"type":"T"}]}""");
    depot.Ecrire(new TraceLot("l5", "cree", "C:\\ESSAI_LOT5.rvt", [], demande), nouveau: true);
    Verifier(depot.Lire("l5")!.Demande!.Value.GetProperty("id_lot").GetString() == "l5", "Demande perdue");
    return Task.CompletedTask; });
await Test("lot5 : une trace du lot 4, sans demande, reste lisible", () => {
    var dossier = DossierTemporaire();
    File.WriteAllText(Path.Combine(dossier, "ancien.json"), """{"id_lot":"ancien","etat":"cree","chemin_document":"C:\\ESSAI_LOT4.rvt","elements":[]}""");
    Verifier(new DepotLots(dossier).Lire("ancien")!.Demande is null, "Demande inventée");
    return Task.CompletedTask; });
await Test("lot5 : Lister ignore un fichier illisible", () => { /* deux traces valides + un .json corrompu => 2 */ });
await Test("lot5 : garde de fichier", () => {
    foreach (var t in new[] { "ESSAI_LOT4", "essai_lot5", "ESSAI_LOT5.rvt" }) ValidationLot.Document(t);
    foreach (var t in new[] { "ESSAI_LOT6", "ESSAI_LOT50", "Projet", "ESSAI_LOT5 copie" }) RefusLot(() => ValidationLot.Document(t));
    return Task.CompletedTask; });
```

- [ ] **Étape 2 :** lancer les tests, constater l'échec de compilation ou des quatre tests.
- [ ] **Étape 3 :** implémenter les quatre interfaces ci-dessus. Le message de refus de la garde nomme les deux fichiers admis.
- [ ] **Étape 4 :** lancer les tests : les 87 existants et les nouveaux passent ; les six compilations sont sans avertissement.

### Tâche 2 : règles calculables dans le cœur

**Fichiers :** créer `Chatouf.Revit.Core/ControleLot.cs` ; tests dans `Lot5.cs`.

**Interfaces consommées :** `VoileLot`, `SolLot`, `PointLot` (`ValidationLot.cs`), `ReleveElement`, `PointReleve` (`DepotLots.cs`). Clés du relevé : `Valeurs["structurel"]`, `["attache_haut"]`, `["attache_bas"]`, `["niveau_bas"]`, `["niveau_haut"]`, `["niveau"]` ; `Mesures["niveau_bas_altitude_m"]`, `["niveau_haut_altitude_m"]`, `["decalage_haut_m"]`, `["decalage_m"]` ; `Boucles` ; `Type`.

**Interfaces produites :**

```csharp
public sealed record Constat(long? IdElement, string Regle, string Attendu, string Releve, string Ecart, string Classement, string CorrectionProposee);
public sealed record ContexteControle(double[] AltitudesNiveauxM, int CouchesDuType, string? ModeConstructif, string[] AvertissementsRevit);
public static class ControleLot
{
    public const double ToleranceM = 0.01;
    public const string Erreur = "erreur", AVerifier = "a_verifier", AReprendre = "a_reprendre", Conforme = "conforme";
    public static IReadOnlyDictionary<string, string> Regles { get; }          // identifiant -> libellé court
    public static Constat[] Voile(VoileLot demande, ReleveElement? actuel, ContexteControle contexte);
    public static Constat[] Sol(SolLot demande, ReleveElement? actuel, ContexteControle contexte);
    public static Constat Illisible(long idElement, string motif);             // classement erreur, règle DEM-PRESENCE
    public static string Bilan(IEnumerable<Constat> constats);                  // le pire : erreur > a_verifier > a_reprendre > conforme
    public static (byte R, byte V, byte B)? Couleur(string classement);        // null pour conforme
}
```

**Règles et classements** (un constat par règle contrôlée, y compris quand elle est conforme) :

| Identifiant | Contrôle | Si écart |
|---|---|---|
| `DEM-PRESENCE` | L'élément existe (`actuel` non nul) ; sinon c'est le seul constat | `erreur` |
| `DEM-TYPE` | `actuel.Type` égal au type demandé (comparaison ordinale) | `erreur` |
| `DEM-NIVEAU` | Noms de niveaux égaux à la demande | `erreur` |
| `DEM-DECALAGE` | Décalage haut (voile) ou décalage (sol, attendu 0) à moins de 0,001 m | `erreur` |
| `DEM-POSITION` | Voile : les deux extrémités à 0,01 m au plus de celles de la demande, **dans un ordre ou dans l'autre**, en plan (X, Y) | `erreur` |
| `DEM-CONTOUR` | Sol : chaque sommet demandé à 0,01 m au plus d'un sommet relevé de la boucle correspondante, et réciproquement | `erreur` |
| `BIM-VOI-001`, `BIM-SOL-001` | Type à une seule couche (`CouchesDuType == 1`) | `erreur` |
| `BIM-VOI-002`, `BIM-SOL-002` | Élément structurel (`structurel == "1"`) | `erreur` |
| `BIM-VOI-003` | Niveau par niveau : aucune altitude de `AltitudesNiveauxM` strictement entre le bas et le haut du voile (marge 0,001 m) | `erreur` |
| `BIM-VOI-004` | Aucune attache (`attache_haut` et `attache_bas` à `"0"`) | `erreur` |
| `BIM-SOL-003` | Trémies dans l'esquisse : nombre de boucles relevées égal à 1 + nombre de trémies demandées | `erreur` |
| `BIM-COM-001` | `086EC_Clef ModeConstructif` renseigné ; vide ou absent : écart voulu à ce stade | `a_reprendre` |
| `REV-AVERT` | Un constat par avertissement Revit de `AvertissementsRevit` ; aucun constat s'il n'y en a pas | `a_verifier` |

`CorrectionProposee` : une phrase précise par écart (par exemple « Remettre le type EC_VOILE_BA_20 »), vide si conforme. Comparaison de position : distance ≤ `ToleranceM + 1e-9`. Toute valeur non finie produit une `erreur`.

- [ ] **Étape 1 : écrire les tests qui échouent** (un relevé de voile conforme `Base()` sert de point de départ, construit à la main dans le test)

```csharp
await Test("lot5 : voile conforme, un seul écart voulu", () => {
    var c = ControleLot.Voile(Demande(), Base(), Contexte());
    Verifier(c.Count(x => x.Classement == ControleLot.Erreur) == 0, "Fausse alarme");
    Verifier(c.Single(x => x.Regle == "BIM-COM-001").Classement == ControleLot.AReprendre, "Mode constructif");
    Verifier(ControleLot.Bilan(c) == ControleLot.AReprendre, "Bilan");
    return Task.CompletedTask; });
foreach (var cas in new (string Nom, Func<ReleveElement> Releve, string Regle)[] {
    ("type changé", () => Base() with { Type = "EC_VOILE_BA_25" }, "DEM-TYPE"),
    ("déplacé de 5 cm", () => Decale(Base(), 0.05), "DEM-POSITION"),
    ("niveau haut changé", () => AvecNiveauHaut(Base(), "R+2 Archi - PH R+1", 54.2), "DEM-NIVEAU"),
    ("non structurel", () => AvecValeur(Base(), "structurel", "0"), "BIM-VOI-002"),
    ("attaché en tête", () => AvecValeur(Base(), "attache_haut", "1"), "BIM-VOI-004") })
    await Test($"lot5 : erreur détectée, {cas.Nom}", () => {
        Verifier(ControleLot.Voile(Demande(), cas.Releve(), Contexte()).Single(x => x.Regle == cas.Regle).Classement == ControleLot.Erreur, cas.Regle);
        return Task.CompletedTask; });
await Test("lot5 : voile sur deux niveaux", () => { /* altitudes 48,8 ; 51,5 ; 54,2, voile de 48,8 à 54,2 => BIM-VOI-003 erreur */ });
await Test("lot5 : type à trois couches", () => { /* Contexte(couches: 3) => BIM-VOI-001 erreur */ });
await Test("lot5 : élément manquant", () => {
    var c = ControleLot.Voile(Demande(), null, Contexte());
    Verifier(c.Length == 1 && c[0].Regle == "DEM-PRESENCE" && c[0].Classement == ControleLot.Erreur, "Manquant");
    return Task.CompletedTask; });
// Points de revue 1 et 2
await Test("lot5 : extrémités inversées, conforme", () => { /* Boucles = [[fin, debut]] => DEM-POSITION conforme */ });
await Test("lot5 : tolérance et bruit numérique", () => {
    Verifier(Position(Decale(Base(), 0.005)) == ControleLot.Conforme, "5 mm");
    Verifier(Position(Decale(Base(), 0.01)) == ControleLot.Conforme, "1 cm juste");
    Verifier(Position(Decale(Base(), 0.0101)) == ControleLot.Erreur, "au-delà");
    Verifier(Position(Decale(Base(), double.NaN)) == ControleLot.Erreur, "non fini");
    /* hauteur 2,7000000000000015 : aucun écart de décalage ni de niveau */
    return Task.CompletedTask; });
await Test("lot5 : sol conforme, trémie supprimée, sol non structurel, sommet déplacé de 5 cm", () => { /* BIM-SOL-003, BIM-SOL-002, DEM-CONTOUR */ });
await Test("lot5 : avertissement Revit classé à vérifier", () => { /* un constat REV-AVERT a_verifier par avertissement */ });
await Test("lot5 : couleurs", () => {
    Verifier(ControleLot.Couleur(ControleLot.Erreur) == (255, 0, 0), "rouge");
    Verifier(ControleLot.Couleur(ControleLot.AVerifier) == (255, 128, 0), "orange");
    Verifier(ControleLot.Couleur(ControleLot.AReprendre) == (0, 112, 255), "bleu");
    Verifier(ControleLot.Couleur(ControleLot.Conforme) is null, "conforme");
    return Task.CompletedTask; });
await Test("lot5 : chaque règle émise figure dans ControleLot.Regles", () => { /* tous les Regle produits ci-dessus sont des clés de Regles */ });
```

- [ ] **Étape 2 :** lancer, constater l'échec.
- [ ] **Étape 3 :** implémenter `ControleLot`. Aucune dépendance à Revit, aucune entrée-sortie.
- [ ] **Étape 4 :** lancer : tous les tests passent, six compilations sans avertissement.

### Tâche 3 : outil `controler_lot`

**Fichiers :** créer `CatalogueLot5.cs`, `TraiteurLot5.cs`, `TraiteurEssai.cs` (tous sous `#if ECRITURE`) ; modifier `ApplicationChatouf.cs` ; tests dans `Lot5.cs`.

**Interfaces consommées :** tâches 1 et 2 ; `RelevesLot4.Lire(Document, Element, string[])` ; `ValidationLot.Voile(JsonElement)`, `ValidationLot.Sol(JsonElement)` pour relire la demande.

**Interfaces produites :**
- `CatalogueLot5.Outils` : `controler_lot` (`{id_lot}`, `LectureSeule: true`, `Destructif: false`) et, à la tâche 4, `creer_vue_controle`.
- `internal sealed class TraiteurEssai(ITraiteurOutils lot4, ITraiteurOutils lot5) : ITraiteurOutils` : envoie `controler_lot` et `creer_vue_controle` au lot 5, le reste au lot 4. `ApplicationChatouf` passe `CatalogueLot4.Outils` suivi de `CatalogueLot5.Outils`.
- `internal ResultatControle TraiteurLot5.Controler(Document doc, TraceLot trace)`, réutilisée par la tâche 4, avec `internal sealed record ResultatControle(string IdLot, string Bilan, Constat[] Constats, long[] HorsLot, int TotalHorsLot)`.
- Réponse de `controler_lot` : `{ id_lot, bilan, constats: [...], hors_lot: { total, identifiants (50 au plus), classement: "a_verifier" }, tolerance_m: 0.01 }`.

**Comportement :**
- Refus (`isError`), dans cet ordre : aucun document ; arguments autres que `{id_lot}` ; aucune trace ; chemin du document différent de celui de la trace ; état autre que `cree` (« lot annulé » ou « état indéterminé ») ; `Demande` absente (« lot créé avant le lot 5 : recréez-le »).
- `ContexteControle` : altitudes de tous les niveaux du document, en mètres ; `CompoundStructure.LayerCount` du type actuel de l'élément (0 si absent) ; valeur du paramètre nommé `086EC_Clef ModeConstructif` par `LookupParameter` (nul si absent) ; descriptions des `doc.GetWarnings()` dont `GetFailingElements` contient l'élément.
- Si l'élément n'existe plus, ou si son `UniqueId` a changé : `ControleLot.Voile(demande, null, …)`. Si `RelevesLot4.Lire` lève : `ControleLot.Illisible(id, motif)`.
- Hors lot : murs et sols du document (instances, par `FilteredElementCollector`) dont l'identifiant ne figure dans aucune trace `cree` de `DepotLots.Lister()` pour ce document.
- Aucune transaction : l'outil ne modifie pas le document.

- [ ] **Étape 1 : écrire le test qui échoue.** Les catalogues et les traiteurs sont dans l'add-in, sous `#if ECRITURE`, donc hors de portée des tests sans Revit. Le test porte sur la seule partie pure, l'aiguillage, placée dans le cœur : `public static bool Outils.EstLot5(string nom)` (ajoutée à `Outils.cs`), vraie pour `controler_lot` et `creer_vue_controle` seulement. Les annotations MCP sont contrôlées à la tâche 7, par `tools/list` sur l'add-in réel.

```csharp
await Test("lot5 : aiguillage entre les deux traiteurs", () => {
    Verifier(Outils.EstLot5("controler_lot") && Outils.EstLot5("creer_vue_controle"), "Outils du lot 5");
    foreach (var nom in new[] { "creer_voiles", "creer_sols", "rapport_lot", "annuler_lot", "lire_contexte", "Controler_Lot", "" })
        Verifier(!Outils.EstLot5(nom), "Aiguillage trop large : " + nom);
    return Task.CompletedTask; });
```

- [ ] **Étape 2 :** lancer, constater l'échec.
- [ ] **Étape 3 :** implémenter. Signaler chaque appel d'API Revit incertain dans le compte rendu : `GetWarnings`, `GetFailingElements`, `LookupParameter`, `CompoundStructure`.
- [ ] **Étape 4 :** lancer les tests et les six compilations. Vérifier par recherche d'octets que `controler_lot` est présent dans la DLL `Ecriture` et absent de la DLL normale (`verifier_lot5.ps1`, tâche 5).

### Tâche 4 : outil `creer_vue_controle`

**Fichiers :** modifier `CatalogueLot5.cs`, `TraiteurLot5.cs` ; tests dans `Lot5.cs`.

**Interfaces consommées :** `TraiteurLot5.Controler`, `ControleLot.Couleur`, `ControleLot.Bilan`.

**Interface produite :** `creer_vue_controle` (`{id_lot}`, `LectureSeule: false`, `Destructif: false`). Réponse : `{ id_lot, vue: { id, nom }, elements_colores: [{ id, classement }], bilan }`.

**Comportement :**
- Mêmes refus que les écritures du lot 4, dans le même ordre (document, projet, lecture seule, garde de fichier, arguments, identifiant), puis ceux de `controler_lot`, puis « Revit occupé » si `doc.IsModifiable`.
- Le contrôle est **recalculé** dans l'appel : la vue reflète toujours l'état présent.
- Nom de la vue : `CHATOUF_CONTROLE_<id_lot>`. Si une vue de ce nom exact existe, elle est supprimée puis recréée dans la même transaction. Ce préfixe est réservé à l'outil.
- Vue 3D isométrique (`View3D.CreateIsometric` avec le premier `ViewFamilyType` de famille `ThreeDimensional`). Pour l'élément du lot, classement = `ControleLot.Bilan` de ses constats ; pour chaque élément hors lot listé : `a_verifier`. `View.SetElementOverrides` avec la couleur de `ControleLot.Couleur` en lignes de projection et en motif de surface plein ; aucun réglage pour `conforme`.
- Une transaction nommée, avec le même traitement des échecs que le lot 4 ; retour en arrière complet en cas d'erreur. Un élément absent n'est pas coloré et figure dans `elements_colores` avec `id` nul.

- [ ] **Étape 1 :** aucun nouveau test sans Revit n'est possible pour cet outil : sa logique pure (`ControleLot.Couleur`, `ControleLot.Bilan`, `Outils.EstLot5`) est déjà testée aux tâches 2 et 3. Sa preuve est l'essai de la tâche 7 (scénario 6).
- [ ] **Étape 2 :** ajouter au scénario 1 de `poste_lot5.ps1` (tâche 5) le contrôle de `tools/list` : `controler_lot` avec `readOnlyHint: true`, `creer_vue_controle` avec `readOnlyHint: false` et `destructiveHint: false`.
- [ ] **Étape 3 :** implémenter. API à signaler comme incertaines : `View3D.CreateIsometric`, `OverrideGraphicSettings.SetSurfaceForegroundPatternId` et `SetSurfaceForegroundPatternColor`, recherche du motif plein (`FillPatternElement` dont `GetFillPattern().IsSolidFill`).
- [ ] **Étape 4 :** lancer les tests et les six compilations ; contrôle par texte : aucun `new Transaction` hors des fichiers sous `#if ECRITURE`, aucun `Save`.

### Tâche 5 : scripts d'essai et de vérification

**Fichiers :** créer `tests/revit_addin/poste/poste_lot5.ps1`, `tests/revit_addin/poste/test_poste_lot5.ps1`, `tests/revit_addin/verifier_lot5.ps1`, `tests/revit_addin/verifier_coffre.ps1`. `poste_lot4.ps1` et `verifier_lot4.ps1` ne sont pas modifiés.

**Interfaces produites :**
- `poste_lot5.ps1 -Action Installer|Desinstaller|Reinitialiser|Scenario -Numero 1..7 [-AnneeRevit 2026|2027] [-Variante net8|net10] [-Sortie <dossier>] [-SansAttente]`. `AnneeRevit` vaut `2027` par défaut. Mêmes gardes que `poste_lot4.ps1` (Revit fermé pour installer, sauvegarde avec `annee.txt`, exactement un Revit pour un scénario, résultat écrit dès la fin de chaque scénario, jeton masqué). Sauvegarde dans `avant-lot5`. `-SansAttente` remplace chaque attente manuelle par un refus clair, pour que Claude lance les scénarios sans console interactive.
- `verifier_lot5.ps1 [-SortieTests <dossier>]` : six compilations, absence de DLL Autodesk, présence des six noms d'outils dans la DLL `Ecriture` et absence dans la DLL normale, contrôles de texte, tests console avec `-p:OutputPath=$SortieTests`, puis `test_poste_lot5.ps1`.
- `verifier_coffre.ps1 -Coffre <dossier>` : chaque identifiant `BIM-…` de `ControleLot.Regles` (lu dans `ControleLot.cs`) a une fiche `regles/<identifiant>.md` dans le coffre avec `place: outil`, et chaque fiche `place: outil` du coffre figure dans `ControleLot.Regles`. Code de sortie non nul et liste des écarts sinon.

**Scénarios** (niveaux `RDC Archi - PH SS1` et `R+1 Archi - PH RDC`, types `EC_VOILE_BA_20` et `EC_DALLE_BA_20`) :

| N° | Contenu | Attendu |
|---|---|---|
| 1 | Lecture de départ ; liste des types de murs à une couche, pour choisir le type de l'erreur E1 | Contexte enregistré |
| 2 | Création : voiles `l5-v1` à `l5-v5` (5 m, à Y = 0, 3, 6, 9, 12), sol `l5-sol` (rectangle (10;0)-(16;4), trémie (12;1)-(13;2)) | Six lots créés |
| 3 | `controler_lot` sur les six lots, sans rien toucher | **Aucune `erreur`** ; `BIM-COM-001` en `a_reprendre` ; `hors_lot.total` = 0 |
| 4 | Erreurs introduites à la main, guidées une à une : E1 type de `l5-v1` changé ; E2 `l5-v2` déplacé de 5 cm ; E3 `l5-v3` supprimé ; E4 niveau haut de `l5-v4` passé à `R+2 Archi - PH R+1` ; E5 sol rendu non structurel ; E6 un voile dessiné à la main ; T1 `l5-v5` déplacé de 5 mm | Sept gestes confirmés |
| 5 | `controler_lot` sur les six lots | E1 `DEM-TYPE`, E2 `DEM-POSITION`, E3 `DEM-PRESENCE`, E4 `DEM-NIVEAU` et `BIM-VOI-003`, E5 `BIM-SOL-002` : tous `erreur` ; E6 : `hors_lot.total` = 1 ; T1 : `DEM-POSITION` `conforme` |
| 6 | `creer_vue_controle` sur chaque lot encore présent | Vues `CHATOUF_CONTROLE_…` créées ; couleurs à constater à l'écran |
| 7 | Création de `l5-v6` avec `structurel: false`, puis contrôle | `BIM-VOI-002` en `erreur`, sans geste manuel |

- [ ] **Étape 1 :** écrire `test_poste_lot5.ps1` sur le modèle de `test_poste_lot4.ps1` : analyse syntaxique PowerShell 5.1, BOM présent, installation et désinstallation dans des dossiers factices, refus croisé d'année, `-SansAttente` refuse le scénario 4, tableau des attendus du scénario 5 vérifié contre une réponse factice.
- [ ] **Étape 2 :** lancer, constater l'échec.
- [ ] **Étape 3 :** écrire les quatre scripts.
- [ ] **Étape 4 :** lancer `verifier_lot5.ps1` avec une sortie hors dépôt : tout passe.

### Tâche 6 : coffre BIM (Claude, sans Codex : texte seulement)

**Emplacement proposé :** `C:\Users\sabin\Desktop\Toufik AI\Projet VSCODE\00 - WIP\Coffre BIM\`, dépôt Git local, **sans dépôt distant** (ES-4), hors de ce dépôt et hors de `Feriak Cerveau`.

```text
Coffre BIM/
  regles/        une fiche par règle : BIM-VOI-001.md … BIM-COM-001.md
  decisions/     décisions de l'utilisateur qui s'écartent des documents
  skills/
    bim-commun/SKILL.md     priorités en cas de conflit, niveaux NGF, nommage
    bim-voiles/SKILL.md     règles des voiles, renvoi aux fiches
    bim-sols/SKILL.md       règles des sols, renvoi aux fiches
  sources/       référence et version des documents d'Eiffage (pas de copie des PDF)
  README.md
```

Fiche d'une règle, en tête de fichier (ET-4) : `identifiant`, `statut` (`en vigueur` ou `à reconfirmer`), `source` (document, version, page), `version`, `place` (`outil`, `fichier` ou `humain`), `portee`, puis le texte de la règle, ses exceptions et la décision liée.

- [ ] **Étape 1 :** relire `Règles de modélisation TCE.pdf`, pages 3 à 5, texte en noir seulement, et lister les règles voiles et sols avec leur page (15 règles attendues d'après la brique 3).
- [ ] **Étape 2 :** écrire les fiches. Les huit règles `BIM-…` du tableau de la tâche 2 ont `place: outil` ; les autres `fichier` ou `humain`. Chaque règle sans source vérifiée reste `à reconfirmer`.
- [ ] **Étape 3 :** écrire les trois `SKILL.md` (moins de 500 lignes chacun, description qui dit quand charger le skill).
- [ ] **Étape 4 :** `git init`, premier commit local, puis `verifier_coffre.ps1 -Coffre "<chemin>"` : aucun écart.
- [ ] **Étape 5 :** remettre à l'utilisateur la liste des règles en PDF, à relire : c'est lui qui confirme le texte de chaque règle.

### Tâche 7 : essai dans Revit 2027 et rapport (Claude et l'utilisateur)

- [ ] **Étape 1 :** revue finale Codex du lot (`adversarial-review`), puis paquet local dans `sorties/lot5-local-2027/`.
- [ ] **Étape 2 (utilisateur) :** créer `ESSAI_LOT5.rvt` depuis `Gabarit.rte` et l'ouvrir dans Revit 2027. Installation par Claude, sur demande.
- [ ] **Étape 3 (Claude) :** scénarios 1 à 3. Seuil : aucune `erreur` sur des lots intacts.
- [ ] **Étape 4 (utilisateur) :** les sept gestes du scénario 4, un par un, guidés par Claude.
- [ ] **Étape 5 (Claude) :** scénarios 5 à 7. **Seuil du lot : les cinq erreurs E1 à E5 classées `erreur`, E6 signalé hors lot, T1 conforme.** Une erreur manquée sans explication arrête le lot (cahier des charges).
- [ ] **Étape 6 (utilisateur) :** regarder les vues de contrôle et dire si les couleurs correspondent.
- [ ] **Étape 7 (Claude) :** dépouillement dans `essai.md`, rapport PDF à valider, mise à jour de `STATUS.md` et de `docs/decisions.md`. Commit seulement sur demande.

---

## Relecture du plan

- **Couverture du cahier des charges :** EF-12 (classement, liste, vue en couleur) : tâches 2 à 4. EF-9 et EF-10 (règles voiles et sols) : tâche 2. EF-16 et ET-4 (coffre, identifiant, source, version, statut) : tâche 6. ET-5 (trace : demande) : tâche 1 ; version du coffre et règles appliquées dans la trace : reportées au lot 7, avec la fiche. Lot 5, « erreurs introduites détectées » : tâche 7. **Non couvert ici :** « skill déclenché au bon moment » (5B) ; liste des constats affichée dans Chatouf (5B) ; EF-13 corrections appliquées (lot 7).
- **Règles non calculées à ce lot, faute de classement extérieur ou intérieur dans la demande :** haut des voiles extérieurs et intérieurs, dalle au nu intérieur, sols disjoints séparés. Elles sont dans le coffre avec `place: fichier`, et le contrôle vérifie seulement la conformité à la demande. À reprendre au lot 7 avec la fiche.
- **Limite assumée :** le contrôle compare à la demande, pas au plan. Une demande fausse passe le contrôle (brique 6, limite connue).
