# CLAUDE.md — Règles permanentes

> Socle générique, à compléter après validation du cahier des charges. Les détails vivent dans `docs/`.

## Début de session

1. Lire `STATUS.md` et reprendre où le travail s'est arrêté.
2. Consulter `docs/decisions.md` : ne pas re-débattre une décision actée.
3. Ouvrir les autres documents seulement si la tâche le demande.

## État du projet

Cahier des charges validé (D-019) : `docs/spec/cahier-des-charges.pdf`. **Aucun développement fonctionnel sans l'autorisation explicite du lot concerné.** La copie de Chatouf et toute installation demandent aussi une autorisation distincte.

## Règles

- **Analyser avant d'agir** : examiner l'existant avant toute modification.
- **Planifier avant d'exécuter** : présenter les opérations importantes.
- **Validation humaine** : obtenir l'accord de l'utilisateur pour les décisions structurantes et les modifications sensibles.
- **Traçabilité** : noter les décisions, leurs raisons et leurs conséquences dans `docs/decisions.md`.
- **Continuité** : tenir `STATUS.md` à jour en fin de session.
- **Transparence** : distinguer ce qui est vérifié, non testé ou seulement proposé.
- **Sobriété** : chaque composant répond à un besoin identifié.
- **Langue** : réponses et documentation en français.

## Sécurité

- Ne jamais afficher, copier ou journaliser le contenu de `.env`.
- Ne jamais commiter de secret.
- Ne jamais modifier le coffre-fort `C:\Users\sabin\Desktop\Toufik AI\Cerveau\Feriak Cerveau`.
- Annoncer le coût estimé avant tout appel payant.

## Travailler avec Codex

Pour une tâche de développement, utiliser `/codex-workflow`. Claude orchestre et vérifie, Codex exécute. Ne jamais simuler une intervention de Codex.

## Documents

| Sujet | Fichier |
|---|---|
| Consigne de départ et schéma | `docs/reference/` |
| Décisions | `docs/decisions.md` |
| Recherches | `docs/research/` |
| Cahier des charges | `docs/spec/` |
| Traces des exécutions Codex | `docs/runs/` |
