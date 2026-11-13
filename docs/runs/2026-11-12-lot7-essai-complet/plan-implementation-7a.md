# Lot 7A — Outils restants : plan d'implémentation

> **Pour l'exécution :** ce plan est exécuté tâche par tâche par `/codex-workflow` : Claude écrit un brief par tâche à partir de ce document, Codex exécute, Claude vérifie lui-même (compilations, tests, scripts), revue Codex à la fin. Les étapes utilisent des cases (`- [ ]`) pour le suivi. **Rien n'est lancé tant que l'utilisateur n'a pas autorisé 7A** (plan du lot 7 validé par D-048 ; autorisation de 7A distincte). L'installation de l'add-in de 7A dans Revit 2027 et l'essai par script sur la fiche complète (tâche 8) demandent aussi leur accord.

**Objectif :** rendre la chaîne capable de créer le RDC complet depuis une fiche validée, par lots, avec un seul accord par lot ; traiter les réserves dues avant le lot 7 ; fournir de quoi mesurer l'exactitude contre la référence du lot 6. Aucun appel payant, aucune conversation Chatouf dans 7A.

**Architecture (D-048) :** la fiche validée est un fichier JSON à empreinte SHA-256, rangé dans `%LOCALAPPDATA%\ChatoufRevit\fiches`, hors du dossier de travail de l'agent (ES-2). Chatouf ne transmet jamais de coordonnées : il nomme la fiche, son empreinte et le lot à créer. L'add-in lit la fiche, vérifie l'empreinte, crée les éléments en une transaction par lot, et écrit la trace. Les calculs (lecture de la fiche, découpage en lots, règles) vivent dans `Chatouf.Revit.Core` sans type Revit, donc testables sans Revit. La lecture des DXF, la validation de la fiche et le calcul d'exactitude restent en Python, bibliothèque standard seulement, comme au lot 1.

**Technique :** Python 3.10+ sans dépendance ; C# (.NET 8 et .NET 10), API Revit 2026 et 2027 ; MCP sur HTTP local ; PowerShell 5.1.

**Spec :** `docs/spec/cahier-des-charges.pdf` (EF-1, EF-3, EF-5, EF-7, EF-9, EF-10, EF-11, EF-12, EF-14, EF-15, ES-2, ES-3, ES-4, ET-5). Plan du lot 7 : `plan.pdf` (sections 2 à 4). Décisions : D-034, D-037, D-040, D-042, D-046, D-047, D-048.

## Périmètre

| Dans ce plan (7A) | Hors de ce plan |
|---|---|
| Lecture du DXF du RDC et du R+1, contours de sols, doutes regroupés | Validation de la fiche par l'utilisateur (7B) |
| Format de la fiche validée, outil de validation, lecture côté add-in | Conversation Chatouf, appels payants, mesure des critères (7C) |
| `creer_lot` par lots, garde `ESSAI_LOT7`, trace par lot | Pli de dalle (humain, D-047 réserve 5) ; `ajuster_niveaux` (reporté, D-048) |
| Réserves dues : face peinte, rejeu, trois règles, D-042 | Jonctions et `086EC_Clef ModeConstructif` (humain, rappelés au rapport) |
| Types `AI_` et `promouvoir_types` | Contrôle sur Revit 2026 (D-036) |
| `lire_elements`, `comparer_reference.py`, scripts de poste et de vérification | Réécriture de `creer_voiles` et `creer_sols` : conservés tels quels pour les essais à l'unité |

## Contraintes globales

- Cœur `Chatouf.Revit.Core` : aucun type Revit, aucun `#if`. Tout appel Revit est dans `Chatouf.Revit.Addin`, sous `#if ECRITURE`. La compilation normale reste en lecture seule : aucun des noms `creer_lot`, `promouvoir_types`, `lire_elements` dans sa DLL.
- Écriture refusée si le document actif ne s'appelle pas `ESSAI_LOT4`, `ESSAI_LOT5` ou `ESSAI_LOT7` (ES-4). `lire_elements` lit n'importe quel document : il n'écrit rien.
- **La fiche n'est jamais désignée par un chemin.** L'argument `fiche` est un nom de fichier sans séparateur ni `..` ; l'add-in le résout dans `%LOCALAPPDATA%\ChatoufRevit\fiches` uniquement. Tout argument contenant un chemin est refusé (ES-2).
- **Aucune coordonnée venant du modèle.** `creer_lot` n'accepte aucun point, aucune longueur, aucun type : tout vient de la fiche (EF-1, EF-5).
- Empreinte : SHA-256 du contenu du fichier de fiche tel quel, en hexadécimal minuscule. L'add-in la recalcule à chaque appel et refuse tout écart, sans message qui révèle l'empreinte attendue.
- Aucun `Save` ni `SaveAs`. Aucune exécution de code libre, aucun chargement d'extension (ES-1). Écoute sur `127.0.0.1`, jeton exigé : inchangé.
- Python : bibliothèque standard seulement, sans réseau ni sous-processus. Sortie hors du dossier source. Liens refusés, comme au lot 1.
- Aucune nouvelle dépendance .NET. `TreatWarningsAsErrors` reste actif. Six compilations sans avertissement (2026 : net8 et net10 ; 2027 : net10 ; avec et sans `Ecriture`). Tests console avec une sortie hors dépôt (`verifier_lot7.ps1 -SortieTests <dossier hors dépôt>`).
- Messages en français. Toute erreur d'outil : `isError` et message clair, jamais de boîte de dialogue. Réponses bornées : jamais plus de 50 identifiants dans une liste, avec le total.
- Tolérance de position : **0,01 m**. Classements : `erreur`, `a_verifier`, `a_reprendre`, `conforme` (EF-12). Le classement vient du calcul, jamais du modèle (D-013).
- Codex ne commite rien, n'installe rien, ne lance ni Revit ni Chatouf, ne lit pas `.env`, ne touche ni à `00 - WIP\clone`, ni à `Feriak Cerveau`, ni au coffre BIM (texte réservé à Claude), ni à `poste_lot3.ps1`, `poste_lot4.ps1`, `poste_lot5.ps1`, `chatouf_essai.ps1`, `DiagnosticSols.cs`.
- Deux corrections au plus par tâche ; au-delà, retour vers l'utilisateur.

## Points de revue

Cas que le cahier des charges ne nomme pas et qui feraient mal à l'usage. Chacun a son test dans la tâche indiquée.

1. **Fiche modifiée d'un octet après validation** (espace, retour à la ligne, réindentation) : `creer_lot` refuse, le message dit « fiche modifiée ou empreinte inexacte », rien n'est créé. Tâche 3.
2. **Lot déjà créé, puis Revit fermé sans enregistrer** : `creer_lot` ne répond plus `cree, rejeu: true` ; il constate l'absence des éléments et répond `elements_absents` ; le lot peut être recréé après `annuler_lot`. Tâche 4.
3. **Un voile sur 90 refusé par Revit** (trop court, superposé, jonction impossible) : le reste du lot est créé, le refus est listé avec son identifiant de fiche et le motif Revit, l'état du lot est `cree_partiel`, et `controler_lot` classe l'élément manquant en `erreur`. Tâche 3.
4. **`voiles-reste` demandé avant tout contrôle de `voiles-essai`**, ou après un contrôle qui contient une `erreur` : refus clair (EF-11). Tâche 3.
5. **Contour de sol que la lecture ne sait pas fermer** (façade avec un doute, joint traversant) : la fiche porte un sol `a_confirmer` avec le polygone partiel et un doute, jamais un polygone inventé ; `valider` refuse de le mettre dans un lot tant qu'il n'est pas tranché. Tâches 1 et 2.
6. **Référence comparée à elle-même** : exactitude de 100 %, zéro inventé. **Référence comparée à un fichier vide** : 0 %, zéro inventé. **Mur de 20 m contre deux murs de 10 m colinéaires** : retrouvé. **Mur décalé de 1,1 cm** : non retrouvé. Tâche 6.
7. **`promouvoir_types` avec une `erreur` ouverte** : refus ; avec un écart accepté par l'utilisateur et un motif : accepté, et le motif est dans la trace (EF-15). Tâche 5.

---

## Structure des fichiers

| Fichier | Rôle |
|---|---|
| `src/lecture_plan/outil.py` (modifié) | Fiche v2 : niveaux, étage, sols, joints, groupes de doutes |
| `src/lecture_plan/sols.py` (créé) | Enveloppe au nu intérieur, découpe aux joints et à la zone à −0,65, trémies |
| `src/lecture_plan/validation.py` (créé) | Sous-commandes `valider` et `verifier-fiche` : décisions, types, lots, empreinte, lecture seule |
| `tests/test_lecture_plan.py` (modifié), `tests/test_sols.py`, `tests/test_validation.py` (créés) | Tests Python |
| `src/revit_addin/Chatouf.Revit.Core/FicheValidee.cs` (créé) | Lecture et contrôle de la fiche, empreinte, découpage en lots |
| `src/revit_addin/Chatouf.Revit.Core/ValidationLot.cs` (modifié) | Garde élargie à `ESSAI_LOT7` ; nom de fiche sans chemin |
| `src/revit_addin/Chatouf.Revit.Core/DepotLots.cs` (modifié) | `TraceLot` : `Fiche`, `Empreinte`, `Lot`, `Refuses`, `DernierControle`, `Promotion`, `VersionCoffre` |
| `src/revit_addin/Chatouf.Revit.Core/ControleLot.cs` (modifié) | Règles BIM-VOI-006, BIM-VOI-007, BIM-SOL-004 (nu intérieur), BIM-SOL-005 (sols disjoints) ; équivalence `AI_` |
| `src/revit_addin/Chatouf.Revit.Core/Comparaison.cs` (créé) | Modèle de sortie de `lire_elements` ; aucun calcul d'exactitude ici (il est en Python) |
| `src/revit_addin/Chatouf.Revit.Addin/CatalogueLot7.cs` (créé) | Définitions MCP de `creer_lot`, `promouvoir_types`, `lire_elements` |
| `src/revit_addin/Chatouf.Revit.Addin/TraiteurLot7.cs` (créé) | Création par lot, promotion, lecture des éléments |
| `src/revit_addin/Chatouf.Revit.Addin/TraiteurLot4.cs` (modifié) | Rejeu vérifié ; face peinte détectée à l'annulation ; `PreparerVoile` et `PreparerSol` partagés |
| `src/revit_addin/Chatouf.Revit.Addin/TraiteurLot5.cs` (modifié) | Contrôle étendu aux lots de fiche ; `DernierControle` écrit dans la trace |
| `src/revit_addin/Chatouf.Revit.Addin/TraiteurEssai.cs`, `ApplicationChatouf.cs` (modifiés) | Aiguillage vers le lot 7 |
| `tests/revit_addin/Chatouf.Revit.Tests/Lot7.cs` (créé) | Tests sans Revit, méthode `TesterLot7` appelée depuis `Program.cs` |
| `tests/comparer_reference.py` (créé), `tests/test_comparer_reference.py` (créé) | Calcul d'exactitude (plan, section 4) et ses tests |
| `tests/revit_addin/poste/poste_lot7.ps1`, `test_poste_lot7.ps1` (créés) | Scénarios d'essai et leur test |
| `tests/revit_addin/verifier_lot7.ps1` (créé) | Vérification complète : Python, six compilations, tests, scripts |
| `..\Coffre BIM\skills\*\SKILL.md`, `regles\BIM-SOL-004.md`, `BIM-SOL-005.md` (hors dépôt, Claude) | Descriptions revues pour D-042 ; règles passées en `place: outil` |

---

### Tâche 1 : lecture du DXF étendue (Python)

**Fichiers :** modifier `outil.py` ; créer `sols.py` ; tests dans `test_lecture_plan.py` et `test_sols.py`.

**Interfaces produites :**
- `python -m lecture_plan analyser <fichier.dxf> --sortie <dossier> --etage RDC|R+1 [--config <json>]`. `--etage` obligatoire. La fiche porte `etage`, `niveaux` (RDC : bas `RDC Archi - PH SS1` 48,80, haut `R+1 Archi - PH RDC` 51,50 ; R+1 : bas 51,50, haut `R+2` 54,20 ; valeurs de EF-8, écrites telles quelles, jamais lues dans le DXF), `version_fiche: 2`.
- `sols` : liste de `{id: "S0001", classement: "principal"|"zone_basse"|"a_confirmer", contour: [[x,y],…], tremies: [[[x,y],…]], surface_m2, motif, handles_sources}`. Calcul dans `sols.py` : faces intérieures des voiles classés `extérieur` (axe décalé d'une demi-épaisseur vers l'intérieur du bâtiment), fermeture des coins à 5 cm près, enveloppe polygonale ; découpe en sols disjoints le long des joints de dilatation (`joints`) ; au RDC, découpe de la zone à −0,65 le long de sa limite relevée dans le DXF (textes de cote `-0.65` et traits du calque structure voisins ; si la limite n'est pas trouvée d'un bord à l'autre : sol `a_confirmer` et doute). Trémies : boucles fermées du calque structure entièrement intérieures d'au moins 0,5 m² ; sinon rien, avec un doute « trémies non détectées ». Aucune épaisseur ni type dans la fiche.
- `joints` : chaque joint porte désormais `trace: [[x,y],[x,y]]` (droite du joint, déduite de la géométrie et du texte `JD`) et `voiles_coupes: ["V00xx", …]` (voiles qui traversent la droite, à couper en deux de part et d'autre, EF-3). Le découpage lui-même est fait à la validation (tâche 2), pas ici.
- `groupes_doutes` : doutes regroupés par `motif`, chaque groupe avec `nombre`, `ids`, `decision_possible` parmi `ignorer`, `confirmer_voile`, `a_trancher_un_par_un`. Les 177 doutes du RDC doivent tenir dans au plus 10 groupes.
- La liste de vérification CSV gagne une ligne par sol et par groupe de doutes (`type` = `sol`, `groupe`).

- [ ] **Étape 1 : écrire les tests qui échouent.** Un DXF synthétique de 4 voiles extérieurs en rectangle de 10 × 6 m, épaisseur 0,20 : un sol `principal` de contour intérieur 9,6 × 5,6 m à ± 1 mm. Le même avec un joint vertical au milieu : deux sols de 4,7 × 5,6 m et un voile traversant marqué `voiles_coupes`. Un rectangle ouvert d'un côté : sol `a_confirmer`, doute présent, aucun polygone fermé inventé. Une boucle intérieure de 1 × 1 m : une trémie ; de 0,3 × 0,3 m : aucune. `--etage` absent : refus. Les 177 doutes de la vraie fiche du lot 1 : au plus 10 groupes.
- [ ] **Étape 2 :** lancer `python -m unittest discover -s tests`, constater l'échec.
- [ ] **Étape 3 :** implémenter. Le résultat de la lecture des voiles ne change pas : la fiche du RDC doit toujours donner 96 voiles et 3 joints sur le vrai DXF (test de non-régression sur les comptages de `resume.txt`, sans dépendre de l'ordre).
- [ ] **Étape 4 :** lancer sur les vrais DXF (`2026.10.30_BON-A-RDC.dxf`, empreinte `0ff16f3c…`, et `2026.10.30_BON-A-R+1.dxf`, empreinte `ad68a737…`), sorties dans `sorties/lot7-fiches/rdc` et `sorties/lot7-fiches/r1`. Rapporter dans le verdict : nombre de sols par classement et surfaces, à rapprocher de la référence (RDC : 163, 451, 474 m² et 46 m² en zone basse ; R+1 : cinq grands sols de 6 à 475 m²). Les quinze petits sols du R+1 (environ 5,3 m², balcons probables) ne sont pas attendus de ce calcul : les compter comme non détectés, sans inventer.

### Tâche 2 : fiche validée (Python)

**Fichiers :** créer `validation.py` ; tests dans `test_validation.py`.

**Interfaces produites :**
- `python -m lecture_plan valider <fiche_brouillon.json> <decisions.csv> --nom <nom> [--sortie <dossier>]`. `decisions.csv` est la liste de vérification remplie par l'utilisateur (colonnes existantes plus `verdict` ∈ `oui`, `non`, `corrige`, et pour les groupes `ignorer`, `confirmer_voile`). Par défaut `--sortie` vaut `%LOCALAPPDATA%\ChatoufRevit\fiches` ; un dossier sous le dépôt est refusé.
- Produit `<nom>.json` (fiche validée) et `<nom>.sha256`. Le `.json` est mis en lecture seule. Un fichier existant du même nom n'est jamais remplacé.
- Fiche validée : `{version_fiche: 2, statut: "validee", nom, date, source: {fichier, sha256}, etage, niveaux: {bas, haut, dalle_superieure_m}, types: {voile_exterieur, voile_interieur, voile_joint, sol_principal, sol_zone_basse}, decalage_zone_basse_m: 0.30, voiles: [{id, classement: "exterieur"|"interieur"|"joint", debut, fin, epaisseur, lot}], sols: [{id, classement, contour, tremies, lot}], joints: [...], doutes_ouverts: [...], decisions: [...]}`. Les types viennent de `decisions.csv` (lignes `type;voile_exterieur;EC_VOILE_BA_20`, etc.), jamais d'un défaut. Au RDC : `sol_principal` = `EC_DALLE_BA_23`, `sol_zone_basse` = `EC_DALLE_BA_23` à +0,30, `dalle_superieure_m` = 0,20 (D-046) ; au R+1 : `EC_DALLE_BA_20`. Le fichier contient les décisions mais pas les coordonnées des doutes écartés. Exemple synthétique : `{"id":"V0001","classement":"exterieur","debut":[0.0,0.0],"fin":[10.0,0.0],"epaisseur":0.2,"lot":"voiles-essai"}`.
- Règles de validation : un voile `à confirmer` sans verdict `oui` n'entre dans aucun lot ; un sol `a_confirmer` non tranché non plus ; un voile de `voiles_coupes` est coupé en deux à la droite du joint (EF-3) ; le lot `voiles-essai` contient cinq voiles désignés dans `decisions.csv` (`essai;V0001`…), à défaut les cinq plus longs voiles extérieurs ; `voiles-reste` = tous les autres voiles non joints ; `joints` = voiles `joint` ; `sols-rdc` ou `sols-r1` selon l'étage. Un voile de moins de 0,30 m ou un contour de moins de 3 sommets est refusé avec son identifiant.
- `python -m lecture_plan verifier-fiche <chemin>.json` : recalcule l'empreinte, vérifie le format, affiche les comptages par lot. Sert à 7B et sert de référence de format à l'add-in.

- [ ] **Étape 1 : tests qui échouent.** Fiche synthétique de la tâche 1 : validation complète, comptages par lot, types pris dans le CSV ; CSV sans ligne `type` : refus ; voile `à confirmer` sans verdict : absent des lots et listé dans `doutes_ouverts` ; coupe au joint : deux voiles dont les extrémités sont sur la droite du joint à ± 1 mm ; même nom déjà présent : refus ; sortie sous le dépôt : refus ; empreinte du `.sha256` égale au SHA-256 du `.json` ; fichier en lecture seule après écriture.
- [ ] **Étape 2 :** lancer les tests, constater l'échec.
- [ ] **Étape 3 :** implémenter.
- [ ] **Étape 4 :** tests Python verts, y compris les 64 du lot 1.

### Tâche 3 : outil `creer_lot` (cœur et add-in)

**Fichiers :** créer `FicheValidee.cs`, `CatalogueLot7.cs`, `TraiteurLot7.cs` ; modifier `ValidationLot.cs`, `DepotLots.cs`, `TraiteurLot4.cs` (partage de `PreparerVoile` et `PreparerSol`), `TraiteurEssai.cs`, `ApplicationChatouf.cs` ; tests dans `Lot7.cs`.

**Interfaces produites :**
- `ValidationLot.Document` accepte `ESSAI_LOT7`. `ValidationLot.NomFiche(string)` : lettres, chiffres, `-`, `_`, 1 à 64 caractères, sans extension ; sinon refus.
- `FicheValidee.Lire(string dossierFiches, string nom, string empreinteAttendue)` : lit `<nom>.json`, calcule le SHA-256, refuse si différent de `empreinteAttendue` (message « fiche modifiée ou empreinte inexacte »), refuse `statut` ≠ `validee` ou `version_fiche` ≠ 2, renvoie `FicheValidee(Nom, Empreinte, Etage, Niveaux, Types, Voiles, Sols)`. `FicheValidee.Lot(string lot)` renvoie les `VoileLot[]` ou `SolLot[]` du lot, en appliquant : extérieur et joint → niveau haut, décalage 0 ; intérieur → décalage haut = −`dalle_superieure_m` ; sols `zone_basse` → décalage +`decalage_zone_basse_m` ; tous structurels. `SolLot` gagne un champ `Decalage` (0 par défaut, compatible avec les appels du lot 4).
- Outil MCP `creer_lot {fiche, empreinte, lot}` avec `lot` ∈ `voiles-essai`, `voiles-reste`, `joints`, `sols-rdc`, `sols-r1`. Identifiant de trace : `<fiche>-<lot>`. Refus si la trace existe à l'état `cree` ou `cree_partiel` et que ses éléments existent (sinon voir tâche 4). **EF-11 :** `voiles-reste`, `joints`, `sols-*` refusés tant que la trace `<fiche>-voiles-essai` n'est pas à l'état `cree` avec un `DernierControle` sans `erreur` (écrit par `controler_lot`, tâche 4).
- Création : un `TransactionGroup` par lot, une sous-transaction par élément ; un élément refusé par Revit est repris dans `refuses: [{id_fiche, motif}]`, le groupe est assimilé ; état `cree` si aucun refus, `cree_partiel` sinon. Trace : `Fiche`, `Empreinte`, `Lot`, `Elements` (relevé de création avec `id_fiche` dans `Valeurs`), `Refuses`, `Demande` (la liste des éléments telle qu'issue de la fiche, pour `controler_lot`), `VersionCoffre` (lue dans `..\Coffre BIM\README.md` si présent, sinon « inconnue », ET-5). Types : le type nommé dans la fiche doit exister dans le document (EF-7) ; voir tâche 5 pour `AI_`.
- Réponse bornée : comptages, liste des refus (50 au plus), état, identifiant de trace, durée en secondes.

- [ ] **Étape 1 : tests qui échouent** (cœur seul, sans Revit) : fiche synthétique écrite dans un dossier temporaire ; empreinte juste : lue ; un octet changé : refus ; nom avec `\`, `/`, `..`, `.json` : refus ; `Lot("voiles-essai")` : 5 voiles, décalages selon classement ; `Lot("sols-rdc")` : zone basse à +0,30 ; lot inconnu : refus ; garde de fichier avec `ESSAI_LOT7`, refus de `ESSAI_LOT70` ; sérialisation d'une `TraceLot` avec `Refuses` et relecture d'une trace ancienne sans ces champs.
- [ ] **Étape 2 :** lancer les tests, constater l'échec.
- [ ] **Étape 3 :** implémenter cœur puis add-in. Le code Revit de création réutilise `PreparerVoile` et `PreparerSol` de `TraiteurLot4` (rendus `internal static`), sans les dupliquer.
- [ ] **Étape 4 :** les 130 tests existants et les nouveaux passent ; six compilations sans avertissement ; `tools/list` de la compilation normale ne nomme aucun nouvel outil (test console existant étendu).

### Tâche 4 : réserves dues avant le lot 7

**Fichiers :** modifier `TraiteurLot4.cs`, `TraiteurLot5.cs`, `ControleLot.cs`, `DepotLots.cs`, `CatalogueLot5.cs` ; tests dans `Lot7.cs` et `Lot5.cs`.

**Interfaces produites :**
- **Rejeu vérifié** (lot 4, point 10) : avant de répondre `rejeu: true`, `creer_voiles`, `creer_sols` et `creer_lot` vérifient chaque élément de la trace par `UniqueId` ; si un manque, réponse `etat: "elements_absents"`, liste des absents, aucune création ; la trace passe à `elements_absents`. `annuler_lot` sur cet état supprime les éléments restants et archive la trace, ce qui autorise une nouvelle création.
- **Face peinte** (D-034) : `annuler_lot` et `controler_lot` relèvent, pour chaque élément, `Document.IsPainted(id, face)` sur les faces du solide ; une face peinte vaut un écart `peinture` ; `annuler_lot` refuse alors comme pour toute modification (EF-14).
- **Trois règles** (D-040, réserve 3), calculées seulement quand la trace vient d'une fiche (champ `Fiche` présent), sinon absentes du résultat : `BIM-VOI-006` voile extérieur ou joint : haut = niveau supérieur, décalage 0 à ± 0,01 ; `BIM-VOI-007` voile intérieur : décalage haut = −`dalle_superieure_m` à ± 0,01 ; `BIM-SOL-004` sol au nu intérieur : contour relevé égal au contour de la fiche à ± 0,01 par sommet, sans sommet en plus ni en moins ; `BIM-SOL-005` sols disjoints : aucun sol du lot ne couvre deux sols de la fiche. Identifiants à ajouter dans `ControleLot.Regles` ; Claude met le coffre à jour en parallèle (règles passées en `place: outil`).
- **`DernierControle`** : `controler_lot` écrit dans la trace `{date, bilan, nb_erreur, nb_a_verifier, nb_a_reprendre}`.
- **D-042** : la description MCP de `controler_lot` et de `creer_vue_controle` commence par « Charger d'abord le skill bim-voiles ou bim-sols du coffre BIM si ce n'est pas fait. » ; Claude revoit en parallèle les descriptions des trois skills (hors Codex). La mesure du déclenchement n'est pas refaite en 7A.

- [ ] **Étape 1 : tests qui échouent** (cœur) : règles 006, 007, 004, 005 sur des relevés synthétiques, chacune en conforme, en erreur, et au bruit numérique (± 0,0100000001) ; absence des quatre règles quand la trace n'a pas de `Fiche` ; `ComparaisonLot.Ecarts` signale `peinture` quand le relevé porte `peint: true` ; état `elements_absents` sérialisé et relu ; description de `controler_lot` commençant par la consigne de chargement.
- [ ] **Étape 2 :** constater l'échec.
- [ ] **Étape 3 :** implémenter. La partie Revit (`IsPainted`, relecture par `UniqueId`) reste dans l'add-in ; les décisions dans le cœur.
- [ ] **Étape 4 :** tests verts, six compilations.

### Tâche 5 : types `AI_` et `promouvoir_types`

**Fichiers :** modifier `TraiteurLot7.cs`, `CatalogueLot7.cs`, `FicheValidee.cs`, `DepotLots.cs`, `ControleLot.cs` ; tests dans `Lot7.cs`.

**Interfaces produites :**
- `creer_lot` crée les éléments dans le type `AI_<type de la fiche>` ; si ce type n'existe pas, il est dupliqué du type `EC_` du gabarit dans la même transaction (`ElementType.Duplicate`), refus si le type `EC_` manque (EF-7). La trace note `types_ai: ["AI_EC_VOILE_BA_20", …]`.
- Outil `promouvoir_types {fiche, empreinte, motif_ecarts_acceptes?}` : relance le contrôle de tous les lots de la fiche ; refuse s'il reste une `erreur` sans `motif_ecarts_acceptes` ; sinon change le type de chaque élément des lots vers le type `EC_` correspondant, supprime les types `AI_` devenus inutilisés, écrit `Promotion {date, motif}` dans chaque trace. Un élément dont le type a été changé à la main (ni `AI_` ni `EC_` attendu) est signalé et laissé tel quel (EF-14).
- `controler_lot` et la comparaison (tâche 6) : `EC_X` et `AI_EC_X` équivalents (D-048).

- [ ] **Étape 1 : tests qui échouent** (cœur) : correspondance `AI_` ↔ `EC_` ; refus de promotion avec `erreur` et sans motif ; acceptation avec motif ; élément au type inattendu signalé ; `ControleLot` juge conforme un `AI_EC_VOILE_BA_20` demandé en `EC_VOILE_BA_20`.
- [ ] **Étape 2 :** constater l'échec.
- [ ] **Étape 3 :** implémenter.
- [ ] **Étape 4 :** tests verts, six compilations.

### Tâche 6 : `lire_elements` et `comparer_reference.py`

**Fichiers :** créer `Comparaison.cs`, `tests/comparer_reference.py`, `tests/test_comparer_reference.py` ; modifier `TraiteurLot7.cs`, `CatalogueLot7.cs` ; tests dans `Lot7.cs`.

**Interfaces produites :**
- Outil `lire_elements {categorie?: "murs"|"sols"|"tous", limite?: 1..2000, apres?: id}` (lecture seule, aucune garde de nom) : pour chaque mur droit : `id, type, niveau_bas, decalage_bas_m, niveau_haut, decalage_haut_m, hauteur_m, epaisseur_m, debut{x_m,y_m}, fin{x_m,y_m}, structurel` ; pour chaque sol : `id, type, niveau, decalage_m, epaisseur_m, surface_m2, boucles: [[{x_m,y_m}…]]` ; murs courbes et sols inclinés : `illisible: true` avec le motif. Coordonnées dans le repère interne du projet, en mètres, arrondies au dixième de millimètre. Réponse paginée : `suivant: <id>` au-delà de `limite`. Le total est toujours donné.
- `python tests/comparer_reference.py <reference.json> <essai.json> [--fiche <fiche validée>] --sortie <rapport.json>` : applique la section 4 du plan. Mur retrouvé : même épaisseur à ± 0,01, mêmes niveaux, décalages à ± 0,01, un ou plusieurs murs de l'essai colinéaires (distance latérale ≤ 0,01, angle ≤ 0,2°) couvrant ≥ 99 % de l'axe, extrémités de la couverture à ± 0,01 des extrémités du mur de référence. Sol retrouvé : même type, niveau et décalage, surface à 1 %, distance maximale entre contours ≤ 0,01. Types : `AI_EC_X` ≡ `EC_X` ; voiles de joint : une bande de 18 cm de la référence est retrouvée par un ou deux murs couvrant la même emprise à ± 0,01. Sortie : `exactitude` (retrouvés / total de la référence après exclusions : 104, D-049), `exclus`, `retrouves`, `manquants` (avec l'écart le plus proche), `inventes` (éléments de l'essai sans correspondant ; si `--fiche`, ceux qui ne sont pas non plus dans la fiche), `ecarts_regles` (type, niveau, décalage).

- [ ] **Étape 1 : tests qui échouent** (Python) : les quatre cas du point de revue 6, plus : mur retourné (extrémités inversées) retrouvé ; mur de référence couvert à 98 % : manquant ; sol identique à 0,5 % de surface près : retrouvé ; sol décalé de 2 cm : manquant ; `AI_` équivalent ; joint à deux murs. (Cœur) : sérialisation de `Comparaison.Mur` et `Comparaison.Sol`, pagination à `limite`.
- [ ] **Étape 2 :** constater l'échec.
- [ ] **Étape 3 :** implémenter. Le calcul d'exactitude n'existe qu'en Python, une seule fois.
- [ ] **Étape 4 :** tests verts, six compilations.

### Tâche 7 : scripts d'essai et de vérification

**Fichiers :** créer `poste_lot7.ps1`, `test_poste_lot7.ps1`, `verifier_lot7.ps1` ; modifier `src/revit_addin/README.md` (section lot 7).

**Interfaces produites :**
- `poste_lot7.ps1 -Action Installer|Desinstaller|Scenario|Reinitialiser|Fiches -AnneeRevit 2027 -Variante net10 [-Scenario S1..S6] [-Sortie <dossier>]`, sur le modèle de `poste_lot5.ps1` (sauvegarde `avant-lot7`, jeton existant, aucune écriture hors de `%LOCALAPPDATA%\ChatoufRevit` et de `-Sortie`). `-Action Fiches` copie les fiches de `sorties/lot7-fiches/validees` vers `%LOCALAPPDATA%\ChatoufRevit\fiches` en lecture seule, sans remplacer.
- Scénarios, document `ESSAI_LOT7.rvt` ouvert dans Revit 2027 : **S1** fiche d'essai synthétique de 5 voiles et 1 sol (construite par le script dans un dossier temporaire, validée par `valider`) : `creer_lot voiles-essai`, `controler_lot`, `creer_lot sols-rdc` refusé avant contrôle puis accepté, `lire_elements`, `promouvoir_types`, `annuler_lot` des deux lots ; **S2** empreinte fausse : refus, rien créé ; **S3** fiche réelle du RDC validée par Claude avec des décisions de travail (pas celles de 7B) : `voiles-essai`, contrôle, `voiles-reste`, `joints`, `sols-rdc`, durée de chaque appel relevée, refus listés ; **S4** sur `REFERENCE_RDC.rvt` ouvert en lecture seule : `lire_elements` complet, export `reference.json`, `comparer_reference.py reference.json reference.json` = 100 % ; **S5** `comparer_reference.py reference.json essai_s3.json` : première mesure d'exactitude, indicative seulement (fiche non validée par l'utilisateur) ; **S6** fermeture de Revit sans enregistrer puis `creer_lot voiles-essai` : `elements_absents`.
- `verifier_lot7.ps1 -SortieTests <dossier hors dépôt>` : tests Python, six compilations, tests console, `test_poste_lot7.ps1`, `verifier_coffre.ps1` ; code de sortie non nul au premier échec.

- [ ] **Étape 1 :** `test_poste_lot7.ps1` avec FauxRevit (comme `test_poste_lot5.ps1`) : chaque scénario produit ses fichiers, aucune écriture hors des dossiers permis, `Fiches` ne remplace jamais une fiche existante.
- [ ] **Étape 2 :** implémenter les scripts ; README mis à jour (lot 7, nouveaux outils, format de la fiche, emplacement des fiches, commandes).
- [ ] **Étape 3 :** `verifier_lot7.ps1` réussi sur ce PC.

### Tâche 8 : essai par script sur Revit 2027 et verdict (Claude et l'utilisateur)

- [ ] **Étape 1 (Claude) :** revue finale Codex de 7A (`adversarial-review`), corrections dans la limite de deux, paquet local dans `sorties/lot7-local-2027/`.
- [ ] **Étape 2 (utilisateur) :** accord pour désinstaller la compilation du lot 5 et installer celle de 7A dans `Addins\2027` ; création de `ESSAI_LOT7.rvt` par copie de `DEPART_RDC.rvt` (empreinte `6b0117b5…` vérifiée par Claude avant copie).
- [ ] **Étape 3 (Claude) :** S1, S2, S6. Seuil : tout conforme au plan, sinon retour vers l'utilisateur.
- [ ] **Étape 4 (Claude) :** S3 sur la fiche réelle. Relevé : durée par lot, nombre de refus Revit et motifs. Tout refus inattendu est une question pour l'utilisateur avant 7B.
- [ ] **Étape 5 (utilisateur) :** regarder la maquette de S3 et dire si les voiles et les sols ressemblent au plan ; signaler ce qui choque.
- [ ] **Étape 6 (Claude) :** S4 et S5 ; la mesure S5 est indicative. Dépouillement dans `essai-7a.md`, verdict, mise à jour de `STATUS.md` et de `docs/decisions.md`. Commit seulement sur demande. Revit fermé sans enregistrer à la fin de chaque séance.

---

## Questions tranchées avant le lancement de 7A (D-049, 2026-11-13)

1. **Quinze petits sols du R+1** : retirés du dénominateur de l'exactitude, qui passe de 119 à **104** (95 murs, 4 sols du RDC, 5 sols du R+1). `comparer_reference.py` exclut les sols du R+1 de moins de 10 m² et liste les exclus dans son rapport. Réserve au rapport du lot 7.
2. **Trémies du RDC** : aucune dans la référence. Détection conservée dans la tâche 1, pas un critère.
3. **Voiles du R+1** : hors périmètre ; la fiche du R+1 ne sert qu'à sa dalle.

## Relecture du plan

- **Couverture du cahier des charges :** EF-1, EF-5, ES-2 (fiche lue par l'add-in, jamais recopiée) : tâches 2 et 3. EF-3 (joints, deux objets) : tâches 1 et 2. EF-7 et EF-15 (`AI_`, promotion sous contrôle) : tâche 5. EF-9, EF-10 (haut des voiles, nu intérieur, sols disjoints) : tâches 1 et 4. EF-11 (petit essai, reste refusé) : tâche 3. EF-14 (annulation refusée si modifié, peinture comprise) : tâche 4. ET-5 (trace : fiche, empreinte, version du coffre, règles) : tâches 3 et 4. Section 4 du plan (exactitude) : tâche 6. **Non couvert ici :** ES-3 (« Toujours autoriser ») : lecture du code de Chatouf par Claude, hors Codex, avant 7C ; pli de dalle ; `ajuster_niveaux`.
- **Plus gros risque de 7A :** la tâche 1, contours de sols sur un vrai plan avec 177 doutes. Si l'étape 4 de la tâche 1 ne donne pas les trois grands sols du RDC à 1 % près, on s'arrête et on revient vers l'utilisateur avec le repli du plan (voiles par Chatouf, sols à la main).
- **Limite assumée :** la comparaison mesure contre la référence du lot 6, dont la géométrie n'a pas été contrôlée contre le plan (D-047, réserve 2). Un désaccord est arbitré sur le DXF.
