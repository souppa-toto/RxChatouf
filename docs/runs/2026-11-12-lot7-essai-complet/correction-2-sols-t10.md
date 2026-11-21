# Correction 2 des sols (tâche 10) : nettoyer avant la découpe, pas après

Tu es l'exécutant. Ne lance pas `/codex-workflow`, ne fais pas de revue toi-même. Ne modifie ni `STATUS.md` ni `docs/decisions.md`.

La revue (`revue-sols-t10.md`) relève deux régressions de la correction 1, toutes deux dues au nettoyage **par partition** (`ContoursSols.cs`, lignes 94 à 97 et 133 à 136) :
1. une découpe de zone minuscule lève une exception avant d'être écartée par les seuils, et tout le calcul échoue ;
2. deux partitions adjacentes simplifient différemment leur frontière commune et ouvrent une fente.

## À faire

- **Déplace le nettoyage à la source** : nettoie le sol de base (`face` issue de `Decaler`, dans `bases`), avant la découpe par les zones et les trémies. Fusionne les sommets à moins de 5 mm et retire les sommets alignés (moins de 1 mm), puis **reconstruis ses `Bords`** à partir du contour nettoyé : un trait par côté, avec la réunion des `Ids` et l'épaisseur des traits fusionnés. Les partitions sont ensuite construites avec ces bords nettoyés et les contours de zones et de trémies **non modifiés**. Chaque frontière commune n'existe donc qu'une fois.
- **Retire le nettoyage par partition** (contour et trémies). Le filtrage par aire et par largeur et le signalement `SOL-ECARTE` redeviennent ceux d'avant la correction 1 : une partition minuscule est écartée avec signalement, sans exception, et le reste du sol est renvoyé.
- Fais de même pour les contours de trémies, au niveau de la face de trémie (`Tremies`, avant `Decaler` ou juste après), s'ils peuvent porter le même défaut.
- `Surface` reste cohérente avec le contour renvoyé.

## Tests à ajouter ou adapter dans `Lot7Sols.cs`

- Les deux contre-exemples de la revue : rectangle d'axes de 8 × 6 m, épaisseur 0,24 m.
  - (a) Zone triangulaire (-1 ; -1), (1,244 ; -1), (-1 ; 1,244) : pas d'exception, un `SOL-ECARTE`, et le sol principal est renvoyé.
  - (b) Limite de zone passant par (4 ; 0), (4 ; 3), (4,003 ; 3), (4,003 ; 6), sans les intersections exactes : surface totale des deux sols égale à celle du rectangle au nu intérieur, à 1e-6 m² près ; aucun chevauchement.
- Les tests de la correction 1 (façade 0,2004/0,2000 coupée en T, rectangle simple) passent toujours.
- Tous les tests existants passent.

Aucun commit, aucune installation, n'ouvre pas Revit. Ne lis pas et n'affiche pas `.env`. Termine par un résumé, les modifications, les résultats de tests et les problèmes rencontrés.
