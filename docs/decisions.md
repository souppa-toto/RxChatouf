# Décisions

## D-001 — Arborescence du socle (2026-11-01)

- **Décision :** adopter l'arborescence du rapport d'initialisation.
- **Raison :** validée par l'utilisateur, **à titre temporaire**.
- **Conséquence :** à compléter ou corriger après le lancement du projet.

## D-002 — Exclusion du `CLAUDE.md` parent (2026-11-01)

- **Décision :** exclure `00 - WIP/CLAUDE.md` via `claudeMdExcludes` dans `.claude/settings.local.json`.
- **Raison :** ce fichier décrit un autre projet (AI Content Factory). Validé par l'utilisateur.
- **Conséquence :** réglage local à cette machine, à recréer sur un autre poste.

## D-003 — Intégration Claude ↔ Codex (2026-11-01)

- **Décision :** appeler directement `codex-companion.mjs`, le script du plugin Codex. Passer les briefs par `--prompt-file`, avec `--effort medium` par défaut. Faire la revue finale avec `adversarial-review`. Laisser le « review gate » désactivé.
- **Raison :** choix délégué à Claude par l'utilisateur, avec priorité à l'économie et à la performance.
  - L'appel direct évite le relais Sonnet du sous-agent `codex-rescue`.
  - `/codex:review` n'accepte aucune consigne, alors que `adversarial-review` prend en compte les critères d'acceptation et force la lecture seule.
  - Le « review gate » consommerait du quota à chaque arrêt de Claude.
- **Alternatives écartées :** serveur MCP ou script maison (complexité inutile), `/codex:review` (critères non contrôlables).
- **Conséquence :** écart assumé avec le schéma, qui indique `/codex:review`. La commande `review` du plugin n'a pas d'option `--effort` : l'effort de la revue reste celui de `~/.codex/config.toml` (`high`).

## D-004 — Modèle Codex (2026-11-01)

- **Décision :** utiliser `gpt-6-astra` pour toutes les interventions de Codex, à la place du défaut `gpt-6.1-sol`.
- **Raison :** conforme au schéma. Validé par l'utilisateur.
- **Conséquence :** le modèle est passé par `--model` dans `/codex-workflow` ; `~/.codex/config.toml` reste inchangé. Exécution **NON TESTÉE** à ce jour.

## D-005 — Protection de `.env` et du coffre-fort (2026-11-01)

- **Décision :** règles de refus dans `.claude/settings.json`, consigne de sécurité dans `CLAUDE.md` et dans chaque brief Codex.
- **Raison :** `lancement.md` interdit d'exposer les secrets et de modifier le coffre-fort.
- **Limite :** selon la documentation de Claude Code, ces règles ne bloquent pas un script qui ouvre lui-même un fichier. Elles ne s'appliquent pas non plus à Codex, qui peut techniquement lire `.env` dans le projet : seule la consigne du brief l'en dissuade. Seul un sandbox au niveau du système apporterait un blocage complet.
