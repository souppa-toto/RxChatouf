# Verdict — Lot 7A, tâche 3 : `creer_lot` pour les voiles

# Passage 1 — 2026-11-14

**À CORRIGER.**

| Contrôle | Résultat |
|---|---|
| Six compilations (`verifier_lot5.ps1`) | Réussies, 0 avertissement |
| Contrôles console | **130 sur 132** : échecs `lot4 : garde exacte casse et extension` et `lot5 : garde de fichier` |
| Tests du lot 7 | 2 contrôles groupés réussis (garde, EF-11, empreinte, statut, version, noms, décalages par classe dont cage à 0, décalage bas, lots `sols-x` et inconnu, lot vide, voile d'un autre lot, trace enrichie et trace ancienne) |
| Respect du brief | Fichiers autorisés seulement ; `PreparerVoile` partagé ; décalage bas posé et vérifié ; `DernierControle` écrit par `controler_lot` ; `creer_lot` dans la compilation d'essai seulement |
| Valeurs du bâtiment A | Aucune trouvée |

## Cause des deux échecs

Erreur de cadrage de Claude : le brief remplace la garde exacte par le motif `ESSAI_*` mais n'autorisait pas la modification de `Lot4.cs` et `Lot5.cs`, dont deux tests imposent l'ancienne garde. Codex l'a signalé sans sortir de son périmètre.

## Remarques sans blocage

- `controler_lot` accepte maintenant une trace `cree_partiel` : cohérent avec la création par lot.
- Version du coffre lue comme la première ligne de `..\Coffre BIM\README.md` contenant « version », relative au dossier de l'add-in : approximation, à revoir à l'installation.
- Lecture d'une vraie fiche validée par le C# non essayée hors Revit : format des points (`[x, y]`) et clés conformes à `verifier_format` à la lecture du code ; à confirmer à l'essai.

---

# Passage 2 — après la correction 1 (2026-11-14)

**ACCEPTÉ.** Seuls `Lot4.cs` et `Lot5.cs` modifiés, tests adaptés à la garde par motif comme demandé. `verifier_lot5.ps1` : code 0, six compilations sans avertissement, **132 contrôles console sur 132**, script de poste réussi (les lignes « ÉCHEC : scénario » sont des refus attendus, confirmés par les lignes « OK » qui suivent). **135 tests Python sur 135.** Réserves inchangées (passage 1). Revue finale Codex lancée.

---

# Passage 3 — après la correction 2 (dernière), 2026-11-14

**ACCEPTÉ.** Les quatre points de `correction-2-t3.md` sont appliqués : décalage bas comparé (`DEM-DECALAGE`), voiles demandés sans élément comptés en erreur `DEM-PRESENCE` avec le motif du refus (`ControleLot.Manquants`), `IdFiche` sorti de `Valeurs` (champ facultatif de `ReleveElement`), éléments des lots `cree_partiel` reconnus (`ControleLot.ElementsConnus`, même comparaison de chemin qu'avant). Test existant du lot 5 renforcé (deux décalages exigés conformes), pas affaibli. `verifier_lot5.ps1` : code 0, six compilations sans avertissement, **136 contrôles console sur 136**, script de poste réussi. Tests Python réussis. Revue limitée lancée.
