# Verdict de Claude — diagnostic des sols (D-031)

**ACCEPTÉ**, sous réserve de l'essai sur le poste.

Codex a écrit le code, mais n'a pas pu compiler en .NET 8 ni lancer les tests dans son environnement. Les contrôles ci-dessous ont été lancés par Claude.

| Critère | Résultat |
|---|---|
| 1. Compilation net8 et net10, avec et sans `-p:Diagnostic=true` | 4 compilations, 0 avertissement, 0 erreur, aucune DLL Revit en sortie |
| 2. Compilation normale sans diagnostic | `DiagnosticSols` et `diagnostic_sols` absents des DLL normales, présents dans les DLL diagnostic (net8 et net10) |
| 3. Tests console | 59 sur 59 |
| 4. Lecture seule, périmètre | Aucun appel interdit dans le nouveau fichier ; diff limité au `.csproj`, à un bloc `#if DIAGNOSTIC` dans `LecteurContexte.cs` et à `DiagnosticSols.cs` |

Relecture du code : conforme au brief (blocs indépendants, limite de 500, conversions en mètres, accesseurs par index en plus de `GetLayers()`).

**Non vérifié :** rien n'a tourné dans Revit, ce PC n'en a pas. Le comportement réel de `GetLayers()`, des collecteurs et des accesseurs ne se verra que sur le poste.

**Risque accepté :** une exception sur le nom d'un élément ferait perdre `recherche_noms` et `couches` à ce passage, le message d'erreur restant visible. `methodes` et `documents` ne seraient pas touchés.
