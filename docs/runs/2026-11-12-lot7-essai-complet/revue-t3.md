# Revue finale Codex — tâche 3 (2026-11-14)

**Verdict : `needs-attention`, livraison suspendue.** Journal : `revue-t3.log`. Revue statique, tests non exécutés par Codex.

| Gravité | Constat | Vérification de Claude |
|---|---|---|
| Haut | Le décalage bas demandé n'est pas contrôlé : `ControleLot.Voile` compare seulement le décalage haut ; un voile ramené à la main de +0,15 à 0 passe sans erreur et débloque EF-11 | **Confirmé** : `ControleLot.cs` ligne 84, seul `decalage_haut_m` est comparé à la demande |
| Moyen | Un lot entièrement refusé par Revit est déclaré conforme : le contrôle parcourt seulement les éléments créés, ignore `Refuses` | **Confirmé** à la lecture : `Controler` itère sur `trace.Elements` |
| Moyen | `id_fiche` rangé dans `Valeurs` du relevé : toute comparaison ultérieure signale « id_fiche différent », le rapport et l'annulation voient un écart permanent | **Confirmé** : `ComparaisonLot.Ecarts` compare toutes les clés de `Valeurs` |

---

# Revue limitée — après la correction 2 (2026-11-14)

**Verdict : `approve`, aucun constat.** Portée : les quatre points de `correction-2-t3.md`. Revue statique ; vérification de Claude au passage 3 de `verdict-3.md`. Journal : `revue-t3b.log`.
