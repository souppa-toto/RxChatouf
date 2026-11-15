# Tâche 8 — coffre BIM (Claude, sans Codex), 2026-11-14

Faite par Claude, comme prévu par le plan (tâche 8 de `plan-implementation-7a-v2.md`). Coffre : `00 - WIP\Coffre BIM`, dépôt local.

| Fichier | Changement |
|---|---|
| `skills/bim-sols/SKILL.md` | Méthode « sols après les voiles » : refus tant que les lots de voiles ne sont pas contrôlés sans erreur ; contour jamais dessiné par le modèle, calculé par l'outil au nu intérieur des voiles extérieurs et de joint ; trémies depuis les cages confirmées, façade comprise (D-063) ; zone à un autre niveau ; aucun sol entre les voiles d'un joint ; lecture des constats `SOL-OUVERT`, `SOL-ECARTE`, `SOL-CAGE`. Mention propre au RDC retirée. Description : `creer_lot` ajouté. |
| `skills/bim-voiles/SKILL.md` | Classes `exterieur`, `joint`, `cage`, `interieur` ; cage et joint jusqu'au niveau supérieur (D-060) ; joint : deux voiles de part et d'autre du repère `JD` (D-057, D-058) ; baies sans coupure ; décalage bas de zone (D-055) ; ordre des lots et EF-11. Description : `creer_lot` ajouté. |

`verifier_coffre.ps1` : aucun écart, 8 règles outil.

## Reste à faire

- À la livraison de la tâche 5 : passer `BIM-VOI-006`, `BIM-VOI-007`, `BIM-SOL-005`, `BIM-SOL-007` en `place: outil` dans le coffre (synchronisé avec le code, sinon `verifier_coffre.ps1` échoue) et mettre à jour leurs parties « Application ».
- Commit local du coffre : sur demande de l'utilisateur.
- Descriptions modifiées : la mesure de déclenchement (lot 5B) n'est pas refaite en 7A (plan v1, D-042).
