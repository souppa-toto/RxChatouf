# Verdict — Lot 7A, tâche 4 : sols calculés à partir des voiles posés

# Passage 1 — 2026-11-14 à 21:05

**ACCEPTÉ, sous réserve de la revue.** Codex (effort `high`) a été coupé par sa limite d'usage à 20:57, après sa dernière modification de fichiers et avant son résumé (`codex-tache4.log`) ; disponible à nouveau à 23:53. Le code laissé couvre tout le brief ; vérifié par Claude :

| Contrôle | Résultat |
|---|---|
| `verifier_lot5.ps1` | Code 0, six compilations sans avertissement, **154 contrôles console sur 154** (18 nouveaux), script de poste réussi |
| Cœur `ContoursSols.cs` (274 lignes) | Graphe des axes extérieurs et de joint, faces, nu intérieur, trémies de cage, zones, extrémités libres |
| Tests synthétiques (`Lot7Sols.cs`) | Tous les cas du plan, avec surfaces et nus vérifiés à 1 mm : rectangle, L, U, double joint (aucun sol dans l'espace du joint), cage intérieure et contre façade, cage ouverte sans trémie, zone traversante à décalage absolu, intérieur ignoré, extrémité de 5 cm prolongée, partie ouverte de 2 m signalée avec la face fermée conservée (D-061), épaisseurs différentes, seuil d'aire, ancien `SolLot`, décalage contrôlé, EF-11 des sols |
| Add-in | Lot `sols-…` de `creer_lot` : garde EF-11 sur les quatre lots de voiles (`cages` exigé s'il n'est pas vide), segments relus dans la maquette, zones limitées au niveau bas ; `controler_lot` : sols manquants et `SOL-OUVERT` en `a_verifier` |
| Valeurs du bâtiment A | Aucune trouvée |

## Réserves

1. Résumé de Codex absent (coupure) : aucun problème déclaré par lui, faute de résumé.
2. Création des sols dans Revit (décalage, trémies, relecture des voiles par `UniqueId`) non essayée : essai de la tâche 10.
3. Revue finale Codex à faire après 23:53.

---

# Passage 2 — correction 1 faite par Claude (D-063), 2026-11-14

**ACCEPTÉ, sans seconde lecture indépendante.** Correction écrite par Claude, sur autorisation exceptionnelle de l'utilisateur (Codex indisponible), des cinq constats de `revue-t4.md` :

| # | Correction | Test |
|---|---|---|
| 1 | `ComparaisonLot.EcartsGeometrie` : avant les sols, seuls identité, type, niveaux, décalages et axe sont comparés ; paramètres libres (`param_*`), épinglage et groupe ignorés. `Ecarts` inchangé pour l'annulation. | `paramètre libre ignoré, géométrie comparée` |
| 2 | Parties écartées signalées (`SOL-ECARTE`, `a_verifier`) : morceaux découpés trop petits ou trop étroits, faces de moins de 1 m² ; l'espace d'un joint (largeur < 0,50 m) reste écarté sans signal. Réponse, trace (`Signalements`) et `controler_lot`. | `partie écartée signalée, jamais en silence` |
| 3 | Sols préparés avant toute transaction : type ou niveau absent refuse le lot sans laisser de trace. | Compilation ; pas de test sans Revit |
| 4 | Trémies repérées par le contour des cages de la fiche dans le réseau commun voiles de cage + extérieurs + joint (D-063) ; repère au centre de gravité ; cage sans voile de cage autour du repère : `SOL-CAGE` à vérifier. | `cage fermée par une façade (D-063)` |
| 5 | Ressaut à angle droit entre deux bords colinéaires d'épaisseurs différentes. | `ressaut entre deux épaisseurs colinéaires` |

`verifier_lot5.ps1` : code 0, six compilations sans avertissement, **158 contrôles console sur 158** (4 nouveaux, exécution confirmée dans le journal), script de poste réussi. Python inchangé.

## Réserves

1. **Pas de revue indépendante** de cette correction : Claude a écrit et vérifié. Une revue Codex limitée reste conseillée quand Codex sera disponible.
2. Création des sols dans Revit non essayée (tâche 10) ; repère de cage non essayé sur une vraie fiche (le RDC n'a aucune cage confirmée).

# Passage 3 — revue Codex limitée et correction 2 (Codex), 2026-11-15

Revue limitée de la correction du passage 2 (`revue-t4-codex.md`) : `needs-attention`, un constat haut confirmé par Claude (une cage ouverte pouvait retenir comme trémie la face d'une autre cage, et vider presque toute la dalle). Correction choisie par l'utilisateur avant la tâche 5.

- `correction-2-t4.md` (Codex, `--fresh`) : `ContoursSols.CorrespondACage` : une face n'est retenue que si ses sommets sont dans le contour de **sa** cage de la fiche (tolérance : plus grande épaisseur des bords + 0,05 m) et si son aire ne dépasse pas celle du contour élargie de cette tolérance ; sinon `SOL-CAGE`. Cas sans fiche inchangé. Deux tests ajoutés.
- Le test « cage ouverte voisine » échouait : il attendait une trémie pour B, alors qu'une cage fermée contre la façade entaille le contour (D-063). Rejeu hors dépôt par Claude : code correct (88,16 m², `SOL-CAGE` pour A seul). `correction-2b-t4.md` (Codex, `--resume-last`) : attentes du test corrigées, code inchangé.

**ACCEPTÉ.** `verifier_lot5.ps1` : six compilations sans avertissement, **160 contrôles console sur 160**, script de poste réussi (les lignes « ÉCHEC : scénario » sont les refus attendus). Python inchangé. Pas de nouvelle revue indépendante après cette correction ciblée ; réserve 2 du passage 2 inchangée.
