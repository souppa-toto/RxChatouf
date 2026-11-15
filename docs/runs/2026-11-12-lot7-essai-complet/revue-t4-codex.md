# Revue Codex limitée — correction de la tâche 4 (2026-11-15)

Revue `adversarial-review` (gpt-6-astra), diff `9d21698..c7d52c1`, limitée aux cinq corrections du passage 2 de `verdict-4.md` (D-063). Journal : `revue-t4-codex.log`.

**Verdict : `needs-attention`.**

| # | Gravité | Constat | Où |
|---|---|---|---|
| 1 | Haut | Une cage ouverte peut retenir comme trémie une face délimitée par une **autre** cage : la face contenant le repère est acceptée dès qu'un de ses bords appartient à n'importe quelle cage. Contre-exemple de Codex : enveloppe 12 × 8 m, cage B fermée contre la façade, cage A intérieure ouverte d'1 m ; le repère de A tombe dans la grande face voisine de B, acceptée grâce aux bords de B : 1,38 m² de dalle au lieu de 88,16 m², sans `SOL-CAGE` pour A. | `ContoursSols.Tremies`, lignes 123-130 |

**Contrôle par Claude :** constat confirmé à la lecture du code (condition `face.Bords.Any(b=>b.Ids.Any(idsCages.Contains))`, sans lien entre la face et la cage de la fiche, sans borne d'aire). Non reproduit par un test : à ajouter dans la correction. Les quatre autres corrections ne donnent lieu à aucun constat.

**Effet sur le RDC :** aucun aujourd'hui (aucune cage confirmée), mais risque réel sur tout bâtiment avec cages.
