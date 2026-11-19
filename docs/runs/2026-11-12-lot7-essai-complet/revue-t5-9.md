# Revue Codex limitée — tâches 5, 6, 7, 9 et D-065 (2026-11-18)

Revue `adversarial-review` (gpt-6-astra), diff `b1fc6a0^..0f6a35b`, cadrage `brief-revue-t5-9.md`. Journal : `revue-t5-9.log`. Code non modifié par Codex.

**Verdict : `needs-attention`. Livraison des tâches 5, 6, 7 et 9 suspendue.** Aucun constat sur D-065 (`ContoursSols.cs`).

Une première revue sans objet (zone de travail, journaux seuls, `approve`) a été lancée par erreur à 20:40 en appelant `--help`. Elle ne compte pas.

| # | Gravité | Constat | Où | Contrôle par Claude |
|---|---|---|---|---|
| 1 | Haut | La promotion reprend tout le relevé courant comme référence : une retouche manuelle faite avant (commentaire, marque, déplacement) n'est plus détectée et l'annulation supprime l'élément retouché (contourne EF-14). | `TypesAi.TracePromue`, lignes 57-58 | Confirmé à la lecture. `Promouvoir` (`TraiteurLot7.cs`, lignes 151-235) ne compare pas aux relevés avant de les remplacer, et le contrôle BIM ne couvre pas les paramètres libres. |
| 2 | Haut | Une trace annulée est archivée tout de suite : si on ferme sans enregistrer (ou si on fait Ctrl+Z), les éléments reviennent mais aucune trace active ne les décrit, et `creer_lot` les recrée en double. | `DepotLots.Archiver`, lignes 73-80 | Confirmé à la lecture. Les archives ne sont jamais consultées avant une création. Même nature que la réserve « fermeture sans enregistrement » du lot 4. |
| 3 | Moyen | Les types à nettoyer sont cherchés par leur nom parmi les types de voile et de sol réunis : un type de sol `AI_X` sans occurrence peut être supprimé à cause d'un lot de voiles `AI_X`. | `TraiteurLot7.cs`, lignes 216-224 | Confirmé. Revit autorise un même nom dans deux catégories. Peu probable avec nos préfixes, mais bien réel. |
| 4 | Moyen | Les références illisibles sortent du dénominateur : avec 103 illisibles sur 104, l'exactitude annoncée est 1/1. | `comparer_reference.py`, lignes 247-249 | Confirmé. Les illisibles figurent dans le rapport (ligne 294), mais pas dans le taux, et S4 l'accepte. |
| 5 | Moyen | Deux copies superposées d'un mur sont toutes deux comptées comme correspondance : 100 %, aucun mur inventé, doublon masqué. | `comparer_reference.py`, lignes 128-131 | Confirmé à la lecture. |
| 6 | Moyen | La relance de S3 après un lot déjà créé (réponse de rejeu sans `refuses`) plante sur `$null['id_fiche']`. | `poste_lot7.ps1`, lignes 229-232 | **Reproduit** (StrictMode et `Stop`, comme le script) : « Indexation impossible dans un tableau Null ». |
| 7 | Moyen | `Verifier-Cible` contrôle la cible et ses descendants, mais pas ses parents : si `Addins\2027` est une jonction vers un autre dossier, l'installation ou la désinstallation y écrit. | `poste_lot7.ps1`, lignes 62-69 | Confirmé à la lecture. Risque faible sur ce PC (`Addins\2027` est un vrai dossier), mais la garde est incomplète. |

**Effet sur la tâche 10 (essai sur Revit 2027) :**
- Les constats 1, 2 et 6 peuvent se produire pendant l'essai : annulation après promotion, fermeture sans enregistrer, relance de S3.
- Les constats 4 et 5 faussent la mesure d'exactitude, qui est le chiffre clé de l'essai.
- Les constats 3 et 7 sont des risques rares.

**Tests :** Codex n'a exécuté ni les suites complètes ni Revit (`git diff --check` réussi). Claude n'a pas relancé les suites : aucun code n'a changé depuis `verdict-9.md`.

## Suite du 2026-11-19

- **Revue limitée de la correction 1** (`revue-t5-9d.log`, au premier plan ; les essais `9b` et `9c` ont été coupés, l'un par la limite d'usage de Codex, l'autre faute de mémoire) : `needs-attention`, un seul constat. Les doublons dépendaient de l'ordre des murs (A=(0,5) et B=(0,10) : aucun doublon dans l'ordre A puis B). Reproduit par Claude. Les six autres corrections ne donnent lieu à aucun constat.
- **Correction 2** (`correction-2-t5-9.md`, puis `2b` en réponse à une question de Codex sur un test contradictoire) : tri stable et second passage. `verifier_lot7.ps1` code 0, 161 tests Python.
- **Revue limitée de la correction 2** (`revue-t5-9e.log`) : `needs-attention`, un constat moyen. Un mur colinéaire qui déborde de la référence (B=(0,20) pour une référence (0,10)) est classé doublon, alors que c'est le mur exact A qui est redondant. Si B figure dans la fiche, il passe d'« inscrit dans la fiche » à « inventé ».
- **Contrôle par Claude :** reproduit. Un défaut plus ancien apparaît aussi : avant toute correction (HEAD), un mur colinéaire qui déborde empêche déjà de retrouver la référence (A seul : 100 % ; A et B : 0 %). L'exactitude n'est donc pas dégradée par la correction ; seuls le classement de B et sa place dans la fiche changent.
- **Limite de deux corrections atteinte : arrêt, décision demandée à l'utilisateur.**
- **Correction 3 autorisée par l'utilisateur (D-067)** : `correction-3-t5-9.md`, plus `3b` pour préciser le rôle de Codex, que `AGENTS.md` avait arrêté. Les murs qui débordent sont exclus de la correspondance et des doublons. `verifier_lot7.ps1` code 0 : 164 tests Python, 244/244 contrôles C#, six compilations, coffre.
- **Revue limitée de la correction 3** (`revue-t5-9f.log`) : **`approve`, aucun constat.** Livraison des tâches 5, 6, 7 et 9 débloquée.
