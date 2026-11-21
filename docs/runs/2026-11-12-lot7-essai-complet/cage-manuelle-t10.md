# Cage déclarée à la main et voiles en partie cage (lot 7A, tâche 10)

Tu es l'exécutant. Ne lance pas `/codex-workflow`, ne fais pas de revue toi-même. **Ne modifie ni `STATUS.md` ni `docs/decisions.md`** : Claude les tient à jour. Les modifications de `ContoursSols.cs`, `Lot7Sols.cs` et `README.md` présentes dans l'arbre de travail (D-069) sont acceptées : garde-les.

## Constat de Claude (fiche réelle `RDC-travail-2`, hors Revit)

L'utilisateur confirme qu'une encoche du RDC est une **cage**. C'est une pièce fermée, faite de la façade V0041 (`exterieur`) et des voiles V0048, V0050 et V0053 (`interieur`). Elle contient deux petits voiles intérieurs, V0051 et V0052. La fiche ne peut pas la déclarer, pour deux raisons :

1. `validation.py` ne confirme que les cages du brouillon (`rows[('cage',id)]` avec verdict `oui`). Or le lecteur n'a proposé aucune cage sur ce plan (`fiche_brouillon.json` : `cages` vide).
2. V0048 (10,25 m) et V0050 (9,86 m) bordent la cage sur une partie seulement, puis continuent en cloisons. Les rendre entièrement `cage` est faux : l'extrémité libre de V0048 est alors signalée. S'ils restent `interieur`, `ContoursSols` les exclut du réseau des cages (`reseauCages`). La cage n'est donc pas fermée et elle sort en `SOL-CAGE`.

Essai forcé (V0048, V0050 et V0053 en `cage`, avec un contour de fiche) : la découpe sort correctement au nu intérieur de la cage (D-063), et le grand sol passe de 1 125,67 à 1 109,91 m². L'utilisateur garde D-063 : la trémie est au nu intérieur des voiles de cage.

## À faire

**A. Déclaration manuelle dans les décisions (`src/lecture_plan/validation.py`)**
- Une ligne du CSV de décisions déclare une cage absente du brouillon. Elle donne un identifiant nouveau (`CM0001`, …), un point à l'intérieur de la cage, la liste des voiles de bord et le verdict `oui`. Choisis les colonnes dans l'en-tête actuel, sans en ajouter si possible. Documente le format.
- La validation construit l'entrée `cages` de la fiche au **format actuel** (`id`, `voiles`, `portions_bord`, `contour`). Le contour est l'anneau fermé formé par les axes des voiles listés autour du point. Les axes sont prolongés jusqu'à leur rencontre, dans la limite de 1,75 × l'épaisseur, comme pour les sols (D-069). Les portions sont les morceaux d'axe entre les sommets de l'anneau, rattachés aux voiles après coupe (comme `cages_finales`).
- Refus explicite (`exiger`) dans ces cas :
  - un voile inconnu ou exclu ;
  - un point hors de l'anneau ;
  - des voiles qui ne forment pas un anneau fermé unique ;
  - un identifiant déjà pris par une cage du brouillon ;
  - une aire nulle.
- **La classe des voiles ne change pas.** Le verdict de chaque voile reste celui de sa ligne. Un voile en partie cage garde sa classe (`interieur` ou `exterieur`).
- Les cages du brouillon gardent leur comportement actuel.

**B. Calcul des sols (`ContoursSols.cs`, `FicheValidee.cs`)**
- `CageSol` porte en plus la liste des voiles de bord de la fiche (`voiles`). `FicheValidee.CagesPourSol` la lit.
- Le réseau des cages comprend en plus les voiles `interieur` listés comme bord d'une cage de la fiche. Les autres voiles intérieurs restent exclus, par exemple les voiles à l'intérieur de la cage.
- Le contrôle « la face a un bord de cage » accepte aussi un voile listé dans la cage repérée.
- La trémie reste au nu intérieur des voiles de cage et de la façade (D-063). Une cage contre la façade découpe le contour du sol, comme aujourd'hui.
- Aucun changement pour les cages dont tous les voiles sont `cage`.

**C. Lecteur (lecture seule)**
- Explique dans ton compte rendu pourquoi `anneaux_cages` n'a pas proposé cet anneau : la cage fait environ 5,5 × 3,4 m et contient deux voiles intérieurs. Ne modifie pas le lecteur.

## Contraintes

- Aucune valeur propre au projet dans le code ni dans les tests : pas d'identifiants ni de coordonnées de la fiche réelle.
- `verifier-fiche` (`validation.py`, contrôle de la fiche validée) et `FicheValidee.cs` doivent accepter la fiche produite.
- Mets à jour `src/lecture_plan/README.md` (format du CSV de décisions) et `src/revit_addin/README.md` (cages), en deux ou trois phrases chacun.
- Aucun commit, aucune installation, n'ouvre pas Revit. Python est refusé dans ton bac à sable : écris les tests Python, Claude les lancera avec `tests/revit_addin/verifier_lot7.ps1`. Compile et lance les tests C# si tu le peux (SDK .NET dans `%LOCALAPPDATA%\Microsoft\dotnet`).

## Tests attendus

Python (tests existants de la validation de fiche) :
1. Une cage manuelle de quatre voiles, dont deux mixtes (cage sur une partie, cloison au-delà) et une façade `exterieur`. Attendu : une entrée `cages` avec ses portions et son contour, et des classes de voiles inchangées.
2. Des refus : voile inconnu, point hors de l'anneau, anneau ouvert au-delà de la limite de prolongement, identifiant en double.
3. La fiche produite passe le contrôle de fiche validée.

C# (`Lot7Sols.cs`) :
4. La cage du test 1, adossée à la façade, avec deux voiles intérieurs à l'intérieur. Attendu : un sol, découpé au nu intérieur de la cage, aire exacte. Aucune extrémité libre, aucun `SOL-CAGE`.
5. Le même cas sans voile listé dans `CageSol` : comportement actuel (`SOL-CAGE`).
6. Tous les tests existants passent.

Ne lis pas et n'affiche pas `.env`. Termine par un résumé, les modifications, les résultats de tests et les problèmes rencontrés.
