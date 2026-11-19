# Verdict — correction 1 des constats de la revue des tâches 5 à 9 (D-066, 2026-11-18)

Correction faite par Codex (`correction-1-t5-9.md`, effort `high`, journal `codex-correction1-t5-9.log`). Vérification faite par Claude.

**Verdict : ACCEPTÉ**, sous réserve de la revue limitée (`revue-t5-9b.log`).

| # | Constat | Correction relue | Test du contre-exemple |
|---|---|---|---|
| 1 | Promotion après retouche | `TypesAi.DeciderElement` (avec `ComparaisonLot.Ecarts`) avant `ChangeTypeId` ; un élément retouché est signalé (`motifs_signales`) et son relevé est conservé | C# : commentaire, marque, position refusés ; élément intact promu |
| 2 | Recréation après annulation non enregistrée | `DepotLots.Archives` et `ComparaisonLot.Recreation`, appelés dans `creer_*` (lot 4) et `creer_lot` (lot 7) | C# : archives multiples, lot homonyme ; refus si un élément est présent ; acceptation sans élément ou pour un autre document |
| 3 | Types supprimés par nom | Identifiants notés avant `ChangeTypeId`, puis `TypesAi.TypesSansOccurrences` | C# : homonyme d'une autre catégorie non recherché, identifiants dédoublonnés |
| 4 | Illisibles hors du dénominateur | Illisibles comptées dans `total`, liste `illisibles`, note dans le rapport | Python : 1/104 |
| 5 | Copies superposées | `sans_superpositions` dans les deux formes ; liste `doublons` ; copie comptée inventée, même dans la fiche | Python : copies exactes, moitiés contiguës, copie couverte par deux moitiés |
| 6 | Relance de S3 | Réponse de rejeu gérée par `ContainsKey` | PowerShell : S3 lancé deux fois, cinq rejeux sans recréation |
| 7 | Jonctions parentes | Tous les parents existants jusqu'à la racine du lecteur | PowerShell : vraie jonction refusée, destination intacte |

**Tests lancés par Claude :** `tests/revit_addin/verifier_lot7.ps1`, code 0.
- 159 tests Python (155 avant la correction).
- Six compilations, 0 avertissement.
- 244 contrôles C# sur 244 (236 avant la correction).
- Scripts des lots 5 et 7 réussis.
- Coffre : 12 règles outil, aucun écart.

Les lignes « ÉCHEC : » du journal viennent des contrôles de refus attendus, déjà présents avant la correction.

**Hors brief, gardé :** Codex a mis à jour `STATUS.md` et complété D-066.

**Réserves :**
- Les chemins Revit ne sont pas exécutés : collecte des `ElementId`, appel de `Recreation` dans `creer_*`, relecture avant promotion.
- Une archive illisible bloque désormais `creer_lot` (`IOException`). C'est un refus sûr, mais il n'est pas testé.
- `ContoursSols.cs` n'a pas été modifié.

## Passages 2 et 3 (2026-11-19)

- **Correction 2** (`correction-2-t5-9.md`, `2b`) : doublons indépendants de l'ordre (tri stable et second passage). Un test a été adapté avec l'accord de Claude (mur complet retenu, moitiés en doublon). ACCEPTÉ : 161 tests Python, `verifier_lot7.ps1` code 0.
- **Correction 3** (D-067, `correction-3-t5-9.md`, `3b`) : murs qui débordent exclus de la correspondance et des doublons. Contre-exemple rejoué par Claude : r1 retrouvée avec [11], B inventé, dans les deux ordres ; B seul ne retrouve pas r1 (comportement inchangé). **ACCEPTÉ** : 164 tests Python, six compilations sans avertissement, 244/244 contrôles C#, scripts des lots 5 et 7, coffre (12 règles outil).
- **Revue limitée finale : `approve`** (`revue-t5-9f.log`).
- **Réserves maintenues :** chemins Revit non exécutés ; archive illisible qui bloque `creer_lot` (non testé) ; un mur long seul ne retrouve pas plusieurs références (limite antérieure, hors périmètre).
