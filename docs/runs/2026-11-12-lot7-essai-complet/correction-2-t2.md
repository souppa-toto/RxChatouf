# Correction 2 — tâche 2 du lot 7A (dernière correction admise)

Lis `docs/runs/2026-11-12-lot7-essai-complet/verdict-2.md` (passage 2) et la décision **D-057** dans `docs/decisions.md`. Python reste inaccessible chez toi : ne le lance pas. Mêmes fichiers autorisés qu'à la correction 1.

## Ce que dit l'utilisateur (D-057)

Le trait du joint **n'est pas dessiné** : seul le texte `JD` l'indique. Là où il y a des murs le long du joint, ils sont modélisés comme voiles de joint, de part et d'autre du JD, à la hauteur des voiles extérieurs. L'hypothèse « deux voiles de 20 cm séparés de 0,5 à 8 cm » était fausse : **retire-la entièrement**.

## Nouvelle règle de lecture des joints (`sols.py`, `enrichir_joints`)

1. **Voiles de joint proposés** : les voiles retenus d'au moins 1 m dont l'axe passe à au plus `distance_joint` (configuration, défaut 1,50 m) du texte `JD`. Parmi eux, garde la direction dominante (celle du plus long) et les voiles parallèles à elle à 2° près ; ce sont les `voiles_joint`. Sans voile : `voiles_joint` vide, `trace: null`, doute fixe « Tracé du joint non déduit ».
2. **Fusion des repères** : deux repères `JD` dont les `voiles_joint` ont un voile commun forment **un seul joint** ; il garde le plus petit identifiant et la liste de ses `reperes` (positions et handles).
3. **Trace locale** : l'axe du plus long voile de joint, prolongé à chaque bout jusqu'au premier voile retenu non parallèle traversé, borné à 30 m (doute fixe « Tracé du joint non borné » si la borne est atteinte).
4. **`voiles_coupes`** : les voiles non parallèles traversés par cette trace locale, hors `voiles_joint`.
5. La garde de fusion des baies près d'un repère `JD` reste en place.

## Validation (`validation.py`)

- Les `voiles_joint` prennent la classe `joint` par défaut (verdict contraire sur la ligne du voile, ou ligne `joint` à `non` : classe proposée d'origine).
- Rappel dans le README : classe `joint` = hauteur des voiles extérieurs (dessus de dalle à dessus de dalle) ; la hauteur est appliquée à la tâche 3, pas ici.

## Tests

- Texte `JD` à 1 m d'un voile de 15 m : ce voile seul en `voiles_joint`, trace sur son axe, prolongée jusqu'aux deux façades qu'il rejoint.
- Deux voiles parallèles de part et d'autre du `JD` : les deux en `voiles_joint`.
- Deux textes `JD` aux deux bouts du même voile : un seul joint, deux repères.
- Texte `JD` sans voile à moins de 1,50 m : doute « Tracé du joint non déduit ».
- Façade perpendiculaire traversée par la trace : coupée ; façade d'une autre aile hors de la trace bornée : non coupée.
- Supprime ou adapte les tests de la paire séparée de quelques centimètres ; dis lesquels.

## Critères (mesurés par Claude)

Tous les tests passent. Sur le vrai RDC : V0011 dans les `voiles_joint` ; les repères J0001 et J0002 réunis en un joint si leurs voiles le justifient ; lot `joints` non vide après validation ; voiles et longueur inchangés (71 voiles, 458 m).

Dans ton résumé final, liste les points dont tu n'es pas sûr sans exécution. N'écris plus aucun fichier après ce résumé.

Ne lis pas et n'affiche pas `.env`. Termine par un résumé, les modifications, les résultats de tests et les problèmes rencontrés.
