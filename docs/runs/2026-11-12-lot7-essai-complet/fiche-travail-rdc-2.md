# Fiche de travail du RDC, version 2 (lecteur corrigé, `e7dda9b`), 2026-11-20

Préparée par Claude. **Ce sont des décisions de travail de Claude, pas celles de l'utilisateur.** Fait suite à `fiche-travail-rdc.md`.

## Brouillon et décisions

- **Brouillon :** `sorties/lot7-fiches/rdc-travail-2/`.
  - Il est identique, octet pour octet, à la lecture vérifiée dans `verdict-t10.md` (correction 4).
  - 74 voiles ; 3 repères de joint (`J0001` à `J0003`).
- **Décisions :** `sorties/lot7-fiches/rdc-travail-2/decisions-travail.csv`, produites par le script du scratchpad `decisions_travail.py`.
  - Le script reproduit **à l'identique** les décisions du 2026-11-15 quand on l'applique à l'ancienne fiche (contrôlé).
  - Règle de classement : un voile « à confirmer » est extérieur si, d'un côté, trois rayons perpendiculaires sortent sans croiser d'autre voile ; sinon il est intérieur.
  - Les groupes de doutes reprennent la proposition de la liste. Niveaux, dalle, sols et types sont les mêmes que pour `RDC-travail-1`.
- **Validation d'essai :** `RDC-travail-2`, dans le scratchpad, pas encore publiée.
  - 74 voiles : 33 extérieurs, 41 intérieurs ; `voiles-essai` 5, `voiles-reste` 69.

## Sols (calcul `ContoursSols`, même DLL Core que l'add-in)

| État | Sols | Extrémités libres |
|---|---|---|
| Fiche du 15 (`RDC-travail-1`) | 0 | 25 |
| Fiche 2 (règle des rayons) | 0 | 15 |
| Fiche 2 avec V0004 → extérieur et V0007 → intérieur | 1 (48,1 m²) | 9 |

- **V0004** (16,54 m, « à confirmer ») : c'est le voile continu qui couvre les deux retours de 3,50 m. La règle des rayons le classe intérieur. Le passer en extérieur referme 4 extrémités.
- **V0007** (3,06 m, isolé) : la règle des rayons le classe extérieur, mais ses deux bouts sont libres et ne touchent rien. Il vaut mieux le classer intérieur.

## Les 9 extrémités restantes : aucune ne se règle par la fiche
Une décision de fiche ne peut pas créer de voile (README du lecteur).

1. **Trois redents silencieux.** Il manque le voile de retour, et le lecteur n'émet aucun doute :
   - V0027 / V0032, décalage de 0,50 m vers (27,3 ; 37,3) ;
   - V0040 / V0041, 1,55 m vers (38,7 ; 52,0) ;
   - V0045 / V0049, 1,55 m vers (44,0 ; 40,6).

   Cela fait 6 extrémités.
2. **Angle V0059 / V0065** vers (62,2 ; 65,3) : écart de 0,32 m dans l'axe. C'est au-delà du prolongement mutuel, limité à l'épaisseur (D-065). Cela fait 2 extrémités.
3. **V0033** vers (28,2 ; 51,6) : il s'arrête sur V0026 (intérieur, 17 m). Classer V0026 extérieur ne referme rien : on passe de 9 à 10 extrémités libres. Cela fait 1 extrémité.

## Décisions de l'utilisateur (2026-11-20) et publication

- **V0004 → extérieur et V0007 → intérieur :** acceptés par l'utilisateur et inscrits dans `decisions-travail.csv`.
- **Les 9 extrémités restantes :** solution 2, choisie par l'utilisateur.
  - La fiche est publiée telle quelle. S3 crée les voiles ; les sols non fermés sortent en constats `SOL-OUVERT`.
  - L'utilisateur dessine ces sols dans Revit. Claude analysera ensuite ce que le calcul a manqué, pour le corriger.
- **Publication :** `RDC-travail-2` validée directement dans `%LOCALAPPDATA%\ChatoufRevit\fiches`.
  - SHA-256 `7b88bb43…` ; `verifier-fiche` code 0.
  - Contenu identique à la validation d'essai, sauf la date.
  - 74 voiles (33 extérieurs, 41 intérieurs ; 69 `EC_VOILE_BA_20`, 5 `EC_VOILE_BA_16`) ; `voiles-essai` 5, `voiles-reste` 69 ; 3 doutes ouverts.
  - Calcul des sols : 1 sol (48,1 m²), 9 extrémités libres.
- **Paquet :** `sorties/lot7-local-2027/comparer_reference.py` remplacé par la version corrigée (identique à `tests/`). L'add-in installé le 2026-11-19 à 20:15 contient déjà les corrections 1 à 5 commitées dans `e7dda9b`.
