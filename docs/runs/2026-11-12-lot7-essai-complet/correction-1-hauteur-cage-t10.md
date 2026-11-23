# Correction 1 — voiles de cage (D-074) : la trémie doit couvrir toute la cage

Exécutant : Fable (D-071). Mêmes interdits que `hauteur-cage-t10.md` (pas de `STATUS.md`, `docs/decisions.md`, commit, installation, `sorties/`, `%LOCALAPPDATA%\ChatoufRevit`). Ne pas annuler les modifications non commitées existantes.

## Constat de Claude (essai hors Revit sur la fiche réelle, scratchpad)

Fiche d'essai validée avec la nouvelle règle : cage manuelle CM0001 bordée par une façade et trois voiles intérieurs, dont deux coupés (`…a` en `cage`, `…b` en `interieur`), plus **trois cloisons dans la cage**, devenues `cage`. La validation est juste (coupes à l'endroit attendu, `verifier-fiche` code 0).

Mais `ContoursSols.Calculer` (DLL Core reconstruite avec tes modifications, `FicheValidee.CagesPourSol()` et `JointsPourSol()`) donne un sol **plus grand** qu'avant (488,97 m² contre 485,15 m² avec l'ancien bord de cage) : son contour contourne les **cloisons** de la cage au lieu de son bord. Les cloisons `cage` sont dans le réseau des cages ; elles découpent l'anneau en compartiments, et la trémie ne retire que **le compartiment qui contient le point repère** de la cage de la fiche. Le reste de la cage reste dans le sol, et les cloisons apparaissent dans `VoilesBord` du sol.

## À faire

- La trémie (ou la découpe du contour quand la cage touche la façade) d'une cage de la fiche doit retirer **toute la cage** : l'union des faces du réseau des cages situées dans le contour de la cage de la fiche (`CageSol.Contour`), ou une construction équivalente. Les cloisons intérieures à la cage ne doivent jamais border un sol ni figurer dans `VoilesBord`.
- Le bord du sol autour de la cage reste au nu des voiles de bord (D-063, D-069, D-070), comme avant D-074.
- Sans cloison dans la cage, et sans cage de fiche : résultat inchangé.

## Tests attendus (C#, `Lot7Sols.cs`)

1. Rectangle de façades, cage contre la façade bordée par des voiles coupés (`cage` + `interieur`), avec **deux cloisons `cage` dans la cage** qui la divisent en trois compartiments, repère dans un compartiment latéral : même sol, à 1e-9 près, que sans les cloisons ; cloisons absentes de `VoilesBord` ; aucune extrémité libre, aucun signalement.
2. Même cas avec la cage au milieu du sol (trémie, sans contact avec la façade) : la trémie est le contour complet de la cage.
3. Tous les tests existants passent.

Lance `verifier_lot7.ps1 -SortieTests <dossier temporaire hors dépôt>` (code 0 attendu). Termine par un résumé, les modifications, les résultats de tests et les problèmes.
