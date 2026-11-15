# Verdict — tâche 6 (types `AI_` et `promouvoir_types`), 2026-11-15

# Passage 1 — écrit et relu par Claude (D-064)

Codex indisponible jusqu'au 2026-11-18 à 20:15 ; l'utilisateur a demandé que Claude continue (D-064). Cadrage : `brief-6.md`. Tests écrits d'abord (échec de compilation constaté), puis le Core, puis la partie Revit.

| Fichier | Changement |
|---|---|
| `Core/TypesAi.cs` (créé) | Nom `AI_<type de la fiche>` (refus de `AI_…` et du vide), équivalence, classement (`a_promouvoir`, `deja_promu`, `inattendu`), décision (erreur sans motif : refus ; motif 1 à 500 caractères), trace promue (relevés repris par `UniqueId`, `IdFiche` conservé) |
| `Core/DepotLots.cs` | `TraceLot.TypesAi`, `TraceLot.Promotion`, `PromotionLot {date, motif, signales}` |
| `Core/ControleLot.cs` | `DEM-TYPE` : `X` et `AI_X` conformes |
| `Core/Outils.cs` | `promouvoir_types` aiguillé vers le lot 7 |
| `Addin/TraiteurLot7.cs` | `creer_lot` : type `AI_` vérifié (nature, couches, épaisseur) ou dupliqué dans le groupe du lot, éléments créés dans `AI_` ; `promouvoir_types` : contrôle relancé et enregistré, refus sans motif, `ChangeTypeId`, suppression des types `AI_` sans occurrence, relevés et promotion écrits après validation ; message d'erreur générique neutre |
| `Addin/TraiteurLot4.cs` | `Trouver` et `Demarrer` passés `internal` (hors liste du brief, nécessaire) |
| `Addin/CatalogueLot7.cs` | Définition de `promouvoir_types` (écriture, destructif) |
| `tests/.../Lot7Types.cs` (créé), `Lot7.cs` | 7 tests |
| `tests/revit_addin/verifier_lot5.ps1` | `creer_lot` et `promouvoir_types` ajoutés au contrôle d'isolation des DLL (`creer_lot` y manquait depuis la tâche 3) |
| `src/revit_addin/README.md` | Section « Types de travail `AI_` et `promouvoir_types` » |

**Résultats :** `verifier_lot5.ps1` : six compilations sans avertissement, isolation des DLL sur 8 noms, **230 contrôles console sur 230**, script de poste réussi. Tests Python : 135 sur 135. `verifier_coffre.ps1` : aucun écart, 12 règles outil.

**ACCEPTÉ sous réserve de la revue Codex du 2026-11-18** (D-064).

## Réserves

1. Pas de revue indépendante : écrit et relu par Claude seul.
2. `ElementType.Duplicate`, `ChangeTypeId`, la suppression des types et la relecture après promotion ne sont pas testés hors Revit (tâche 10).
3. La suppression d'un type `AI_` est annulée si Revit supprime autre chose avec lui : choix prudent, à observer dans Revit.
4. Le type de travail est `AI_` suivi du nom de la fiche quel qu'il soit (pas seulement `EC_`), pour un Chatouf générique : écart de forme au plan (« dupliqué du type `EC_` »), sans effet sur le gabarit actuel.
