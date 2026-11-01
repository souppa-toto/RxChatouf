# STATUS

Dernière mise à jour : 2026-11-01

## Où en est le projet

**Phase 1 (socle) : créée. Phase 2 (orchestration) : configurée, jamais exécutée.** Le sujet du projet n'est pas encore défini.

## Vérifié

- `.env` est ignoré par git et absent du commit initial.
- Codex est installé et connecté, et son plugin se déclare prêt (`setup --json`).
- `gpt-6-astra` figure dans la liste locale des modèles.

## NON TESTÉ

- Exécution d'une tâche par Codex avec `gpt-6-astra`, puis revue `adversarial-review`.
- Commande `/codex-workflow` de bout en bout.
- Clé OpenRouter et accès à `perplexity/*`.
- Exclusion du `CLAUDE.md` parent : à contrôler avec `/memory` dans une nouvelle session.
- Application des règles de refus de `.claude/settings.json`.

## En attente de l'utilisateur

1. **Autoriser ou non les deux tests réels** (décision 6 du rapport), qui consomment du quota ChatGPT et un peu de crédit OpenRouter.
2. Donner le signal pour la phase 3 (recherche), puis la phase 4 (cahier des charges).

## Prochaine action

Ouvrir une nouvelle session, contrôler `/memory` et `/status`, puis lancer les tests si l'utilisateur les autorise. Noter ici les résultats.
