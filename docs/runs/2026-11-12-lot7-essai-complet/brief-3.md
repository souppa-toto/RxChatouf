# Brief Codex — Lot 7A, tâche 3 : `creer_lot` pour les voiles (C#)

Tu es Codex, exécuté dans le cadre du workflow : Claude a écrit ce brief et vérifiera. Aucun skill à charger. **Ne lance pas Python.** Claude exécutera les six compilations, les tests console et les tests Python.

## Objectif

Exécuter la **tâche 3** : `docs/runs/2026-11-12-lot7-essai-complet/plan-implementation-7a.md` (version 1, section « Tâche 3 ») **modifiée par** `plan-implementation-7a-v2.md` (section « Tâche 3 ») et par les précisions ci-dessous, qui priment. Décisions : D-051 à D-060 dans `docs/decisions.md`. Règle de généralité : aucune valeur du bâtiment A (noms de niveaux, de types, cotes, identifiants de voiles) dans le code, les défauts, les tests ou le README.

La fiche lue est celle produite par la tâche 2 : `src/lecture_plan/validation.py`, fonction `verifier_format` (clés exactes, `version_fiche: 2`, `statut: "validee"`). Le `.json` est publié dans `%LOCALAPPDATA%\ChatoufRevit\fiches\<nom>.json` avec `<nom>.sha256`.

## Fichiers

- Créer : `Chatouf.Revit.Core/FicheValidee.cs`, `Chatouf.Revit.Addin/CatalogueLot7.cs`, `Chatouf.Revit.Addin/TraiteurLot7.cs`, `tests/revit_addin/Chatouf.Revit.Tests/Lot7.cs`.
- Modifier : `ValidationLot.cs`, `DepotLots.cs`, `Reglages.cs`, `Outils.cs` (Core) ; `TraiteurLot4.cs`, `TraiteurLot5.cs`, `TraiteurEssai.cs`, `ApplicationChatouf.cs` (Addin) ; `Program.cs` des tests ; `src/revit_addin/README.md`.
- Rien d'autre. Ne rien commiter.

## Précisions (priment sur le plan)

1. **Lots de cette tâche :** `voiles-essai`, `voiles-reste`, `joints`, `cages`. Un lot `sols-*` est refusé (« lot de sols : disponible à la tâche 4 ») ; un lot inconnu est refusé. Un lot sans voile répond `etat: "vide"`, sans trace ni transaction.
2. **Passage fiche → `VoileLot` :** niveau bas = `niveaux.bas`, niveau haut = `niveaux.haut`, type = `type` du voile, structurel. Décalage haut : `exterieur`, `joint` et **`cage`** → 0 (D-060) ; `interieur` → −`dalle_superieure_m`. **Décalage bas** = `decalage_bas_m` du voile (zone basse, D-055) : ajouter `DecalageBas` à `VoileLot` (0 par défaut, appels du lot 4 inchangés) ; `PreparerVoile` pose le paramètre de décalage bas et calcule la hauteur en conséquence.
3. **Fiche :** `FicheValidee.Lire(dossier, nom, empreinte)` vérifie le nom (lettres, chiffres, `-`, `_`, 1 à 64), le SHA-256 du fichier (refus « fiche modifiée ou empreinte inexacte »), `version_fiche == 2`, `statut == "validee"`, les clés utilisées, et que chaque voile du lot demandé figure dans `voiles` avec un `lot` identique. Dossier des fiches : réglage `dossier_fiches`, défaut `%LOCALAPPDATA%\ChatoufRevit\fiches`.
4. **Garde de document :** réglage `documents_ecriture` (liste de motifs, `*` seul joker, sans casse, comparé au titre sans extension), défaut `["ESSAI_*"]`. Elle **remplace** les noms en dur de `ValidationLot.Document` pour tous les outils d'écriture (lots 4, 5 et 7). Liste vide : toute écriture refusée.
5. **Avant toute transaction :** niveaux cherchés par nom, types cherchés par nom (EF-7) ; un absent → refus clair qui le nomme, rien n'est créé. Ensuite un `TransactionGroup` par lot, une sous-transaction par voile ; un voile refusé par Revit va dans `refuses: [{id_fiche, motif}]` ; état `cree` ou `cree_partiel`. Réutiliser `PreparerVoile` (rendu `internal static`), sans duplication.
6. **Trace** `<fiche>-<lot>` : refus si elle existe déjà (le rejeu vérifié vient en tâche 5). `TraceLot` gagne des champs facultatifs `Fiche`, `Empreinte`, `Lot`, `Refuses`, `VersionCoffre` (lue dans `..\Coffre BIM\README.md` si présent, sinon « inconnue ») et `DernierControle` ; une trace ancienne sans ces champs se relit.
7. **EF-11 :** `voiles-reste`, `joints`, `cages` refusés tant que la trace `<fiche>-voiles-essai` n'est pas `cree` avec un `DernierControle` dont `nb_erreur == 0`. Écrire cette règle comme fonction pure du Core, testable sans Revit.
8. **`DernierControle` (avancé de la tâche 5, D-060) :** `controler_lot` écrit dans la trace contrôlée `{date, bilan, nb_erreur, nb_a_verifier, nb_a_reprendre}`, tirés de son propre résultat ; sa réponse ne change pas.
9. **Outil MCP** `creer_lot {fiche, empreinte, lot}` : exposé seulement dans la compilation d'essai, comme les outils des lots 4 et 5 ; `tools/list` de la compilation normale ne nomme aucun nouvel outil. Réponse bornée : comptages, refus (50 au plus), état, identifiant de trace, durée en secondes.

## Tests (d'abord, sans Revit, valeurs synthétiques)

Fiche synthétique écrite dans un dossier temporaire : empreinte juste lue ; un octet changé refusé ; `statut` brouillon et `version_fiche` 1 refusés ; noms avec `\`, `/`, `..`, `.json` refusés ; décalages haut par classe (dont `cage` à 0) et décalage bas repris de la fiche ; voile d'un autre lot refusé ; `sols-x`, lot inconnu refusés ; lot vide ; garde : défaut accepte `ESSAI_A` et refuse `PROJET_A`, liste réglée, liste vide ; EF-11 : sans trace, sans `DernierControle`, avec `nb_erreur > 0` refusés, cas correct accepté, `voiles-essai` toujours permis ; `TraceLot` avec les nouveaux champs sérialisée puis relue, trace ancienne relue.

## Critères d'acceptation

1. Les 130 contrôles console existants et les nouveaux passent ; les 135 tests Python restent inchangés et réussis.
2. Six compilations sans avertissement (`tests/revit_addin/verifier_lot5.ps1` ou équivalent étendu).
3. Aucune valeur du bâtiment A ; aucune création sans fiche validée et empreinte juste.

Ne lis pas et n'affiche pas `.env`. Termine par un résumé, les modifications, les résultats de tests et les problèmes rencontrés.
