# Correction 5 de la tâche 10 — raccords Revit avant les sols, annulation tardive lisible (autorisée par l'utilisateur)

**Ton rôle :** tu es l'exécutant. Claude orchestre déjà `/codex-workflow` et vérifiera ton travail ; ne lance pas ce workflow toi-même, ne lance pas de revue, ne délègue pas. Fais seulement la modification décrite ici.

## Constat
Ta correction 4 est acceptée, mais la revue limitée (`docs/runs/2026-11-12-lot7-essai-complet/revue-t10d.log`) relève deux problèmes, vérifiés par Claude :
1. **[élevé]** `TraiteurLot7.RelireVoiles` (garde EF-11 avant `creer_lot` des sols) compare chaque voile à son relevé de création par `ComparaisonLot.EcartsGeometrie` (tolérance millimétrique sur les boucles). Un voile raccordé par Revit après coup (extrémité prolongée ou raccourcie dans l'axe, cas accepté par `ControleLot.PositionVoile`) y est encore « modifié » : S3 passerait le contrôle puis serait refusé à la création des sols.
2. **[moyen]** Une annulation réussie archive la trace (`DepotLots.Archiver`) ; `rapport_lot` ne lit que les traces actives. Après `EcritureEnCours` sur `annuler_lot`, `poste_lot7.ps1` attend 15 min puis échoue.

## Correction demandée
1. **Raccords dans `EcartsGeometrie`.** Pour un voile (relevé à une boucle de deux points), une extrémité qui diffère du relevé d'origine n'est pas un écart si elle respecte la **même règle bornée** que `PositionVoile`, appliquée entre l'extrémité d'origine et l'extrémité actuelle : au moins un mur raccordé à cette extrémité dans le relevé **actuel**, écart dans l'axe d'origine (perpendiculaire < 1 cm), longueur ≤ demi-épaisseur du plus épais mur raccordé + 1 cm. Factorise la règle dans une seule fonction pure de Core utilisée par les deux (pas de duplication). Tous les autres écarts (type, catégorie, niveaux, décalages, valeurs géométriques, sols, autres déplacements) restent inchangés. Ne compare pas le champ `raccords` lui-même comme un écart. Vérifie que `RelireVoiles` utilise bien ensuite l'axe **actuel** du voile pour les segments des sols (c'est déjà le cas : ne change rien si oui).
2. **Annulation lisible.** `rapport_lot` : si aucune trace active n'existe pour `id_lot`, renvoie la plus récente trace archivée de ce lot, en indiquant `archivee: true` et sa date d'archivage (ou la date de l'annulation si la trace la porte ; trouve ce qui existe, n'invente pas de format). Le comportement pour une trace active est inchangé. Dans `poste_lot7.ps1`, pour `annuler_lot`, n'accepte une trace archivée en état `annule` que si sa date est postérieure ou égale au début de l'attente ; sinon continue d'attendre.
3. **Tests.**
   - Core : voile prolongé de 0,10 m dans l'axe avec mur raccordé de 0,20 m → aucun écart ; même déplacement sans mur raccordé → écart ; déplacement perpendiculaire → écart ; 0,15 m → écart ; type ou niveau changé avec raccord valide → écart toujours signalé.
   - Dépôt/`rapport_lot` : trace active → inchangé ; seulement archivée → renvoyée avec `archivee` et date ; plusieurs archives → la plus récente.
   - `test_poste_lot7.ps1` (FauxRevit) : `annuler_lot` tardif puis trace archivée récente → scénario poursuivi sans second `annuler_lot` ; archive antérieure au début de l'attente → non acceptée.
4. Mets à jour `src/revit_addin/README.md`.

## Contraintes
- Ne touche à rien d'autre (ni Python, ni `STATUS.md`, ni `docs/`). Ne change pas l'attente maximale de `FileRevit`.
- Aucune valeur propre au projet dans le code.
- Aucun commit, aucune installation, n'ouvre pas Revit.
- Compile et lance les tests C# et `test_poste_lot7.ps1` si tu le peux (SDK .NET dans `%LOCALAPPDATA%\Microsoft\dotnet`). Python est refusé dans ton bac à sable : Claude lancera `tests/revit_addin/verifier_lot7.ps1`.

Ne lis pas et n'affiche pas `.env`. Termine par un résumé, les modifications, les résultats de tests et les problèmes rencontrés.
