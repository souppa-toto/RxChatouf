# Correction 4 — Lot 1 (autorisée par l'utilisateur, D-022)

Tu ne peux pas lancer Python : Claude lancera tout. Relis soigneusement le code. Ne copie aucune donnée réelle. Termine tout travail, y compris celui des sous-agents, avant de répondre.

Si ce fil est nouveau pour toi, lis d'abord `docs/runs/2026-11-03-lot1-lecture-dxf/correction-3.md` et la section « Revue après la correction 3 » de `revue.md`, puis `src/lecture_plan/outil.py`.

**Périmètre strict :** un seul défaut. Ne refactorise rien d'autre et ne change aucun autre comportement.

## Défaut, reproduit par Claude

Fichier DXF synthétique, tous segments sur le calque de structure :

| Faces | Résultat actuel | Résultat attendu |
|---|---|---|
| A (0,0)→(1,0) et B (0,0,20)→(1,0,20) | voile de 1 m | inchangé |
| A, B et C (0,0,20)→(0,8,0,20), copie partielle de B | voile de 0,8 m, confiance `forte`, aucun doute | voile de 1 m |
| A (0,0)→(10,0), B (0,0,20)→(10,0,20), C (0,0,20)→(9,8,0,20) | voile de 9,8 m, aucun doute | voile de 10 m |

Cause : la paire A–C est choisie la première et occupe sa portion. Le reliquat de A–B passe alors sous `recouvrement_minimal` et il est perdu sans signal.

## À corriger dans `src/lecture_plan/outil.py`

1. **Paires physiques.** Avant d'appliquer `recouvrement_minimal` à un reliquat, consolide les candidats qui représentent la même paire de faces physiques, au sens de `tolerance_superposition`. Le minimum s'applique à la longueur consolidée, et jamais à un reliquat créé par une copie de la même face. Une copie partielle ne change donc ni l'axe, ni la longueur, ni la confiance, ni les longueurs du résumé. Les handles de toutes les copies recouvrant le voile restent dans `handles_sources` et `sources`.
2. **Reliquat réellement perdu.** Si une portion libre d'une paire admise reste inférieure à `recouvrement_minimal` pour une autre raison, aucun voile n'est créé pour elle, comme aujourd'hui. Si cette perte est sur un voile retenu ou le prolonge, passe ce voile en confiance `faible` avec le motif, et crée un doute `à vérifier` dont le motif exact est : « Reliquat de voile inférieur au recouvrement minimal : portion non retenue. ». Ce motif n'est pas filtré par la règle des doutes courts.
3. **Pas de longueur inventée.** Un voile ne couvre jamais une portion dépourvue de faces en vis-à-vis. Ne franchis aucune ouverture de plus de 1 cm.

## Documentation seulement

Ajoute au README : « Ne pas lancer deux analyses simultanées vers le même dossier de sortie : aucun verrou ne les protège. » N'ajoute aucun verrou.

## Tests à ajouter (synthétiques)

- Faces A et B de 1 m, plus copie de 0,8 m : axe de 1 m, couverture de 2 m, trois handles, mêmes longueur et confiance qu'avec A et B seules.
- Faces de 10 m, plus copie de 9,8 m : voile de 10 m.
- Copie partielle placée en fin de face, et ordre d'écriture des entités inversé : même géométrie.
- Faces de 1 m séparées en deux portions de 0,8 m et 0,1 m avec une ouverture de 10 cm sur une seule face : voile de 0,8 m en confiance `faible`, doute de reliquat, pas de franchissement de l'ouverture. Si cette géométrie ne produit pas le cas prévu, choisis une géométrie équivalente et explique-le dans ton résumé.
- Sans copie ni reliquat : aucun doute de reliquat.

N'affaiblis aucun test existant. Ne lis pas et n'affiche pas `.env`. Ne commite rien. Termine par un résumé, les modifications, les résultats de tests et les problèmes rencontrés.

## Compte rendu Codex — 2026-11-04

**État : code et tests préparés, vérification d'exécution à faire par Claude.**

- `src/lecture_plan/outil.py` : les candidats représentant la même paire physique sont regroupés avant le seuil. Les relations sont comparées directement au représentant, sans fermeture transitive ; les prolongements collinéaires d'une face commune sont vérifiés géométriquement. L'union exacte des intervalles conserve les trous. Les sources sont choisies par qualité, puis par longueur à qualité égale ; les fragments issus des copies utilisent la longueur consolidée pour le seuil et le recouvrement de confiance. La collecte des handles/sources et le dédoublonnage géométrique du résumé restent en place.
- Les portions libres trop courtes sont conservées pour diagnostic, y compris lorsqu'une source mesure moins que `longueur_minimale_segment`. Elles ne créent aucun voile. Les portions encore libres après la sélection et liées à une paire retenue ou son prolongement compatible abaissent sa confiance et produisent le motif exact demandé, localisé sur l'axe perdu et accompagné des sources. Ce motif ne traverse pas le filtre des doutes courts. Les seuils historiques des diagnostics de concurrence restent distincts de cette consolidation.
- `src/lecture_plan/README.md` : avertissement exact sur les analyses simultanées, sans ajout de verrou, et explication de la consolidation/reliquat.
- `tests/test_lecture_plan.py` : sept méthodes ajoutées, sans modification des assertions existantes. Cas 1 m/0,8 m et 10 m/9,8 m, copie au début/à la fin et ordre inversé ; copies chevauchantes ; seuil de 0,9 m atteint seulement par l'union ; chaîne de copies ; ouverture de 10 cm ; reliquat après rejet local ; absence de reliquat. Les assertions portent sur les axes, longueurs, couverture, confiance, provenance et doutes.

Le cas demandé avec ouverture est repris exactement : une face continue de 1 m et l'autre présente sur [0 ; 0,8] puis [0,9 ; 1]. Le test attend uniquement l'axe [0 ; 0,8], en confiance faible, et le doute sur [0,9 ; 1]. Aucune géométrie de remplacement n'a été nécessaire à la rédaction ; ce résultat reste à confirmer par exécution.

**Vérifications réalisées :** relecture du code modifié, de ses interactions avec la sélection, la confiance, les sources, les doutes et la fusion ; relecture des tests. Le fichier contient 56 méthodes de test, contre 49 avant cette correction. Les contrôles Git d'espaces n'ont signalé aucune erreur d'espacement, seulement des avertissements de conversion LF/CRLF.

**Non exécuté :** Python, compilation, suite de tests, analyse DXF et revue indépendante. Aucune réussite de test n'est revendiquée. Claude doit lancer depuis la racine :

```powershell
$env:PYTHONPATH='src'
python -m unittest discover -s tests -v
```

**Limites et problèmes :** validation dynamique indisponible par consigne ; `rg` absent, recherches faites avec PowerShell. Les fichiers du lot étaient déjà non suivis et le dépôt comportait des modifications antérieures ; aucun nettoyage ni commit. Aucun fichier de données réelles copié, aucun accès à `.env`, aucun sous-agent lancé et aucun travail laissé en arrière-plan.
