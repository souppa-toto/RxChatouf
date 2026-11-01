---
description: Fait exécuter une tâche par Codex selon le workflow cadrage, exécution, vérification, revue, livraison
argument-hint: "<tâche à réaliser>"
---

Tâche : $ARGUMENTS

Claude orchestre et Codex exécute. Ne considère jamais un résultat de Codex comme correct sans le vérifier. Si Codex est indisponible, signale-le et propose une solution, sans simuler son intervention.

## Préparation

Localise le script du plugin, sans chemin de version en dur :

```bash
COMPANION=$(ls -d ~/.claude/plugins/cache/openai-codex/codex/*/scripts/codex-companion.mjs | sort -V | tail -1)
```

Vérifie que la zone de travail git est propre, sinon demande quoi faire. Crée `docs/runs/AAAA-MM-JJ-<sujet>/`.

## 1. Cadrage (Claude)

Écris `brief.md` dans ce dossier, de façon concise : objectif, fichiers concernés, contraintes, critères d'acceptation, tests attendus. Ajoute toujours : « Ne lis pas et n'affiche pas `.env`. Termine par un résumé, les modifications, les résultats de tests et les problèmes rencontrés. »

## 2. Exécution (Codex)

```bash
node "$COMPANION" task --write --model gpt-6-astra --effort medium --prompt-file "<dossier>/brief.md"
```

Utilise `--effort high` seulement si la tâche est complexe ou si `medium` a échoué. Ne modifie aucun fichier tant que Codex travaille.

## 3. Vérification (Claude)

Relis `git status` et `git diff`, contrôle le respect du brief et lance les tests prévus. Écris le verdict dans `verdict.md` : **ACCEPTÉ** ou **À CORRIGER**.

## 4. Correction (2 tentatives au maximum)

Écris des instructions précises dans `correction-1.md` ou `correction-2.md`, puis :

```bash
node "$COMPANION" task --write --resume-last --model gpt-6-astra --effort medium --prompt-file "<dossier>/correction-N.md"
```

Reprends l'étape 3. Après deux corrections sans succès, arrête-toi et présente les difficultés à l'utilisateur.

## 5. Revue finale (Codex, lecture seule)

Après ACCEPTÉ, sans rien commiter :

```bash
node "$COMPANION" adversarial-review --wait --scope working-tree --model gpt-6-astra "Check the changes against the acceptance criteria in <dossier>/brief.md. Report quality issues, residual errors, technical and security risks, and regressions."
```

Enregistre le résultat dans `revue.md`. Si une anomalie bloquante apparaît, suspends la livraison et présente le problème à l'utilisateur.

## 6. Livraison (Claude)

Présente un résumé court : travaux réalisés, fichiers créés ou modifiés, résultats des tests, verdict de la revue, limites ou problèmes non résolus, prochaines étapes.
