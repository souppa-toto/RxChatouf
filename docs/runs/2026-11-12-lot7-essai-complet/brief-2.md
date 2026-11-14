# Brief Codex — Lot 7A, tâche 2 : fiche validée (Python)

Tu es Codex, exécuté dans le cadre du workflow : Claude a écrit ce brief et vérifiera. Aucun skill à charger. **Python est inaccessible chez toi : ne le lance pas.** Claude exécutera les tests et l'essai sur la vraie fiche.

## Objectif

Exécuter la **tâche 2** : `docs/runs/2026-11-12-lot7-essai-complet/plan-implementation-7a.md` (version 1, section « Tâche 2 ») **modifiée par** `plan-implementation-7a-v2.md` (section « Tâche 2 »), et les précisions ci-dessous, qui priment. Décisions : D-051 à D-056 dans `docs/decisions.md`. Règles de généralité de la version 2 : aucune valeur du bâtiment A dans le code, les défauts, les tests ou le README.

Tu pars du lecteur de la tâche 1 (`src/lecture_plan/outil.py`, `sols.py`), commité. Lis la fiche brouillon qu'il produit (`version_fiche: 2` : `voiles` avec `classement`, `baies`, `borde_cage` ; `joints` avec `trace`, `voiles_coupes` ; `cages` avec `portions_bord`, `indices` ; `limites_niveau` ; `groupes_doutes`) et sa liste de vérification CSV.

## Fichiers

Créer `src/lecture_plan/validation.py`, `tests/test_validation.py`. Modifier `src/lecture_plan/outil.py` (sous-commandes seulement) et `src/lecture_plan/README.md`. Rien d'autre. Ne rien commiter.

## Commandes

```text
python -m lecture_plan valider <fiche_brouillon.json> <decisions.csv> --nom <nom> [--verification <verification.dxf>] [--sortie <dossier>]
python -m lecture_plan verifier-fiche <fiche_validee.json>
```

`--sortie` vaut par défaut `%LOCALAPPDATA%\ChatoufRevit\fiches` ; un dossier sous le dépôt est refusé. Produit `<nom>.json` et `<nom>.sha256` ; le `.json` est mis en lecture seule ; un nom existant n'est jamais remplacé. `--nom` : lettres, chiffres, `-`, `_`, 1 à 64 caractères.

## `decisions.csv` (la liste de vérification remplie, plus des lignes ajoutées)

Séparateur `;`, en-tête de la liste conservé. Lignes reconnues par la colonne `type` :

| `type` | Colonnes utiles | Effet |
|---|---|---|
| `voile` | `id`, `verdict` | `non` : exclu. `oui` : gardé avec sa classe proposée. `exterieur`, `interieur`, `joint`, `cage` : gardé avec cette classe. Vide : voir `voiles_sans_verdict` |
| `cage` | `id`, `verdict` | `oui` confirme la cage ; vide ou `non` : cage écartée |
| `joint`, `doute`, `groupe` | `id`, `verdict` | Décision enregistrée ; un groupe sans décision est listé dans `doutes_ouverts`, sans bloquer |
| `limite` | `id` = identifiant d'une limite proposée, `x1` = décalage en m | Confirme une limite proposée par le brouillon |
| `niveau` | `id` = `bas` ou `haut`, `x1` = nom du niveau | Obligatoire, les deux |
| `dalle` | `id` = `superieure`, `x1` = épaisseur en m | Obligatoire s'il y a un voile intérieur |
| `type` | `id` = `voile_exterieur`, `voile_interieur`, `voile_joint`, `voile_cage` ; `x1` = nom du type Revit | Obligatoire pour chaque classe présente |
| `sol` | `id` = nom du lot (`sols-…`), `x1` = nom du niveau, `y1` = type, `x2` = décalage en m | Au moins un |
| `classe_defaut` | `id` = `a_confirmer`, `x1` = `interieur` ou `exterieur` | Facultatif : classe donnée aux voiles `à confirmer` gardés par `oui` |
| `voiles_sans_verdict` | `id` = `oui` ou `non` | Facultatif, défaut `non` : un voile sans verdict est gardé ou exclu |
| `essai` | `id` = identifiant de voile | Facultatif : les voiles du lot d'essai (au plus 5) |

Un voile `à confirmer` gardé sans classe explicite ni `classe_defaut` est refusé avec son identifiant (aucune classe inventée).

## Limites tracées par l'utilisateur (D-056)

Avec `--verification`, lire le DXF de vérification rendu par l'utilisateur : **chaque polyligne fermée du calque `LIMITE_NIVEAU`** entoure une zone décalée ; le texte (TEXT ou MTEXT) de ce calque situé à l'intérieur donne le décalage par rapport au niveau bas, signé, en mètres (`+0.30`, `+0,30`). Polyligne ouverte, sans texte ou avec deux textes : refus avec son identifiant d'entité. Utilise le lecteur DXF existant (`lire_dxf`) plutôt qu'un nouveau. Les `limites_niveau` proposées par le brouillon ne sont reprises que si une ligne `limite` du CSV les confirme avec leur décalage. Sans `--verification` ni limite confirmée : pas de zone.

## Fiche validée

`{version_fiche: 2, statut: "validee", nom, date (ISO, UTC), source: {fichier, sha256}, fiche_brouillon_sha256, etage, niveaux: {bas, haut}, dalle_superieure_m, types: {...}, voiles: [{id, classement, debut, fin, epaisseur, decalage_bas_m, lot}], cages: [{id, voiles, portions_bord, contour}], zones: [{id, contour, decalage_m, source: "trace" | "proposition"}], sols: [{lot, niveau, type, decalage_m}], lots: {nom: [ids]}, doutes_ouverts: [...], decisions: [...]}`.

- **Joints (EF-3)** : un voile de `voiles_coupes` est coupé en deux à la trace du joint ; les deux morceaux gardent la classe du voile, identifiants `V0012a`, `V0012b`. Les voiles du joint lui-même (la paire de part et d'autre) prennent la classe `joint` s'ils sont confirmés comme tels.
- **Zones** : un voile dont le milieu d'axe est dans une zone prend `decalage_bas_m` = décalage de la zone ; sinon 0.
- **Lots** : `voiles-essai` (lignes `essai`, sinon les cinq plus longs voiles `exterieur`), `voiles-reste` (autres `exterieur` et `interieur`), `joints`, `cages` (voiles `cage`), et chaque lot `sols-…` (vide en voiles : décrit dans `sols`).
- Voile de moins de 0,30 m après coupe : refusé avec son identifiant.
- Aucune altitude dans la fiche. Aucun contour de sol.

`verifier-fiche` : recalcule l'empreinte et la compare au `.sha256`, vérifie le format, affiche les comptages par lot ; code 2 si quoi que ce soit diffère.

## Tests (d'abord)

Fiche brouillon et DXF synthétiques (noms fictifs : `Niveau A`, `Niveau B`, `TYPE_MUR_20`…). Cas : validation complète et comptages par lot ; ligne `niveau` manquante : refus ; `à confirmer` gardé sans classe : refus ; `classe_defaut` appliquée ; `voiles_sans_verdict;oui` ; coupe au joint (deux morceaux, extrémités sur la trace à ± 1 mm) ; zone tracée fermée avec `+0,30` : voiles dedans à +0,30 ; polyligne ouverte : refus ; zone sans texte : refus ; cage confirmée et écartée ; nom déjà présent : refus ; sortie sous le dépôt : refus ; `.sha256` égal au SHA-256 du `.json` ; `.json` en lecture seule ; `verifier-fiche` code 0 puis code 2 après modification d'un octet ; déterminisme hors champ `date`.

## Critères d'acceptation (mesurés par Claude)

1. Tous les tests passent, y compris ceux de la tâche 1.
2. Sur la vraie fiche du RDC avec un `decisions.csv` de travail écrit par Claude : fiche validée produite, `verifier-fiche` code 0, comptages par lot cohérents.
3. Aucune valeur du bâtiment A ; bibliothèque standard ; rien hors des fichiers listés.

Dans ton résumé final, liste les points dont tu n'es pas sûr sans exécution. N'écris plus aucun fichier après ce résumé.

Ne lis pas et n'affiche pas `.env`. Termine par un résumé, les modifications, les résultats de tests et les problèmes rencontrés.
