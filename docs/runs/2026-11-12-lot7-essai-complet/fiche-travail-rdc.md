# Fiche de travail du RDC et paquet de poste (préparation de la tâche 10), 2026-11-15

Préparé par Claude. **Décisions de travail de Claude, pas celles de l'utilisateur** (7B).

## Brouillon et décisions

- Brouillon régénéré avec le code actuel : `sorties/lot7-fiches/rdc-travail/` (DXF `2026.10.30_BON-A-RDC.dxf`, configuration `config-batiment-a.json`) : 71 voiles (22 extérieurs, 49 à confirmer ; 62 de 0,20 m, 5 de 0,16 m, 4 à ± 1 mm), 3 repères `JD`, aucune cage proposée, aucune limite de niveau.
- Décisions (`sorties/lot7-fiches/rdc-travail/decisions-travail.csv`, script du scratchpad) : niveaux `RDC Archi - PH SS1` / `R+1 Archi - PH RDC`, dalle supérieure 0,20 m, `sols-rdc` (`EC_DALLE_BA_23`) et `sols-r1` (`EC_DALLE_BA_20`), types par épaisseur (`EC_VOILE_BA_20`, `EC_VOILE_BA_16`), groupes de doutes selon la proposition de la liste, voiles sans verdict gardés. Voile « à confirmer » : **extérieur** si, d'un côté, trois rayons perpendiculaires sortent sans croiser d'autre voile (5 voiles), sinon intérieur (44). **Aucun joint désigné** (D-058 : désignation réservée à l'utilisateur ; les propositions visent des façades). Aucune zone à +0,30 (D-056 : limite à tracer par l'utilisateur sur `LIMITE_NIVEAU`).
- `valider` (essai dans le scratchpad, fiche `RDC-travail-1`) : réussi ; 71 voiles (27 extérieurs, 44 intérieurs), `voiles-essai` 5, `voiles-reste` 66, joints 0, cages 0. `verifier-fiche` : réussi. **Non publiée dans le dossier de l'add-in** : en attente de la décision ci-dessous.

## Constat : aucun sol calculable avec cette fiche

`ContoursSols.Calculer` (même code que l'add-in) sur les 27 voiles extérieurs : **0 sol, 47 extrémités libres** sur 54. Deux causes :

1. **Angles ouverts** : aux coins, les deux voiles s'arrêtent avant l'angle (écart de 0,1 à 0,25 m) ; le calcul ne prolonge une extrémité que jusqu'au segment de l'autre voile, que ni l'un ni l'autre n'atteint. Un prolongement mutuel jusqu'au point de rencontre (≤ 0,25 m) refermerait 12 angles, soit 24 extrémités.
2. **Trous de 1 à 5,5 m** (30 extrémités) : baies de façade non réunies (au-delà de 3,5 m) ou façades restées classées intérieures ; à trancher en 7B ou par la lecture.

**Correction des angles (D-065, 2026-11-16)** : prolongement mutuel ajouté à `ContoursSols` (test « angles ouverts refermés par prolongement mutuel », 237 contrôles console, `verifier_lot7.ps1` code 0) : **47 → 25 extrémités libres**, toujours 0 sol. Les 25 restantes relèvent de la cause 2.

Conséquence : en l'état, le scénario S3 créerait les voiles, mais les lots de sols ne donneraient que des constats `SOL-OUVERT`. Le repli prévu par le plan (`plan.pdf`, section 5) est que l'utilisateur dessine les sols.

## Paquet de poste

`sorties/lot7-local-2027/` : `poste_lot7.ps1`, `comparer_reference.py`, `addin/net10/ChatoufRevit.addin`, `addin/net10/ChatoufRevit/` (compilation d'essai Revit 2027 du 2026-11-15, plus récente que le code, cinq outils du lot 7 présents), dossier `fiches/` vide. Correction du script : `-Action Fiches` lit par défaut le dossier `fiches` du paquet (`valider` refuse toute sortie dans le dépôt).
