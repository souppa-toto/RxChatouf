# Verdict — tâche 9 (scripts d'essai et de vérification), 2026-11-15

# Passage 1 — écrit et relu par Claude (D-064)

Source : tâche 7 de `plan-implementation-7a.md` (numérotée 9 dans le plan v2 : « le scénario sur la fiche réelle enchaîne voiles, joints, cages, puis le sol du RDC et la dalle du R+1 »).

| Fichier | Contenu |
|---|---|
| `tests/revit_addin/poste/poste_lot7.ps1` (créé, UTF-8 avec BOM) | `Installer`, `Desinstaller`, `Reinitialiser`, `Fiches`, `Scenario` S1 à S6, sur le modèle de `poste_lot5.ps1` (sauvegarde `avant-lot7`, jeton masqué, aucune écriture hors de `%LOCALAPPDATA%\ChatoufRevit` et de `-Sortie`) |
| `tests/revit_addin/poste/test_poste_lot7.ps1` (créé) | Fonctions réelles du script, dossiers factices, faux Revit : fiches (lecture seule, identique ignorée, différente refusée, nom refusé), fiche synthétique au format de l'add-in, DLL d'essai reconnue, installation et restauration, refus sans exactement un Revit, scénarios S1 à S6 avec le vrai `comparer_reference.py`, aucune écriture hors des dossiers permis |
| `tests/revit_addin/verifier_lot7.ps1` (créé) | Tests Python, `verifier_lot5.ps1`, `test_poste_lot7.ps1`, `verifier_coffre.ps1` ; arrêt au premier échec |
| `src/revit_addin/README.md` | Section « Scripts du lot 7 » |

**Résultat :** `verifier_lot7.ps1` code 0 : 155 tests Python, six compilations, 236 contrôles C#, script du lot 5, script du lot 7, coffre (12 règles outil).

**ACCEPTÉ sous réserve de la revue Codex du 2026-11-18** (D-064).

## Écarts au plan et réserves

1. **Fiche de S1 écrite directement** au format lu par l'add-in (`version_fiche` 2, `statut` validee, clés exactes des voiles), sans `analyser` ni `valider` : ces outils demandent un DXF et des décisions. Le chemin `valider` reste couvert par les tests Python et par S3 (fiche réelle).
2. S1 place sa fiche à 500 m de l'origine (réglable) pour ne pas croiser le bâtiment ; à vérifier que cet emplacement ne gêne pas la vue dans `ESSAI_LOT7.rvt`.
3. Rien n'a été essayé dans Revit : les réponses du faux Revit sont plausibles, pas relevées. Le paquet `sorties/lot7-local-2027/` reste à assembler pour la tâche 10.
4. S3 dépend de la fiche réelle du RDC validée avec des décisions de travail (à préparer par Claude avant la tâche 10) et de la dalle du R+1 (DXF du R+1 à réexporter en mètres).
5. Pas de revue indépendante : écrit et relu par Claude seul.
