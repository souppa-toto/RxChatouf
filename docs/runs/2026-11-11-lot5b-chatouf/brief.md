# Brief Codex — Lot 5B : script de lancement de Chatouf pour l'essai

## Objectif

Écrire un script PowerShell qui lance le **Chatouf installé** sur ce PC avec un dossier de données séparé, pour un essai des skills du coffre BIM et des outils Revit, **sans modifier Chatouf** (ni son code, ni ses données habituelles, ni `~/.forge/mcp.json`). Cadre : `docs/runs/2026-11-11-lot5b-chatouf/plan.pdf` (source `plan.html`), décision D-041 dans `docs/decisions.md`.

Aucun appel à un modèle n'est fait par ce script ni par toi. Ne lance pas Chatouf, ne lance pas Revit, n'installe rien, ne commite rien.

## Ce que tu dois d'abord vérifier, en lecture seule

Le code source de Chatouf est dans `C:\Users\sabin\Desktop\Toufik AI\Projet VSCODE\00 - WIP\clone\forge` (**lecture seule, n'y écris rien, n'y lance rien, ne lis pas son `.env`**). L'application installée est dans `%LOCALAPPDATA%\Programs\Chatouf` (lecture seule). Établis, avec fichier et ligne, et rapporte dans ton compte rendu :

1. Comment l'application installée choisit son dossier de données : `FORGE_DATA_DIR` (`src/main/index.ts`), et ce qui reste lu ailleurs malgré cette variable (fichier `.env` des clés, `~/.forge/mcp.json`, configuration `resources/config`).
2. Si une seconde instance de Chatouf, lancée pendant qu'une première tourne, rejoint la première (verrou d'instance unique). Si oui, le script doit refuser de lancer tant qu'un processus `Chatouf` existe.
3. Le format et l'emplacement du réglage `skills_extra_dirs` (`src/engine/appSettings.ts`, `src/engine/settings.ts`) : peut-on le préparer par un fichier dans le dossier de données, sans passer par l'écran Skills ? Si le format est simple et stable, le script le prépare ; sinon il affiche la consigne manuelle exacte (écran, champ, chemin à saisir).
4. Comment le jeton d'un serveur MCP est résolu (`bearer_token_env_var`, `src/engine/mcp/config.ts`) : variable d'environnement du processus, fichier `.env`, ou les deux.
5. Si le dossier de travail d'un fil doit être un dépôt Git, et si `<dossier>\.forge\mcp.json` doit être commité pour être vu par le fil (arbres de travail).
6. Les modes d'approbation (`default_tools_approval_mode`) : confirme que `writes` laisse passer `lire_contexte`, `rapport_lot` et `controler_lot` (annotés lecture seule) et demande l'accord pour `creer_voiles`, `creer_sols`, `annuler_lot` et `creer_vue_controle`.

Si l'un de ces points contredit le plan, dis-le clairement au lieu de contourner.

## Script à écrire

`tests/revit_addin/poste/chatouf_essai.ps1` (Windows PowerShell 5.1, UTF-8 avec BOM), avec `tests/revit_addin/poste/test_chatouf_essai.ps1`.

Paramètres : `-Action Preparer|Lancer|Etat`, `-Racine <dossier>` (défaut : `sorties\lot5b-chatouf` à la racine du dépôt), `-Coffre <dossier>` (défaut : `..\Coffre BIM` par rapport à la racine du dépôt), `-Chatouf <exe>` (défaut : `%LOCALAPPDATA%\Programs\Chatouf\Chatouf.exe`), `-DossierJeton` (défaut : `%LOCALAPPDATA%\ChatoufRevit`).

- **`Preparer`** : crée `<Racine>\donnees` (dossier de données) et `<Racine>\espace` (dossier de travail). Dans `espace`, écrit `.forge\mcp.json` :

```json
{
  "mcpServers": {
    "chatouf-revit": {
      "url": "http://127.0.0.1:47821/mcp",
      "bearer_token_env_var": "CHATOUF_REVIT_JETON",
      "default_tools_approval_mode": "writes"
    }
  }
}
```

  Initialise un dépôt Git dans `espace` et fait un premier commit si le point 5 l'exige. Prépare `skills_extra_dirs` avec `<Coffre>\skills` si le point 3 le permet. Ne remplace jamais un fichier existant sans le dire ; relancer `Preparer` ne détruit rien.
- **`Lancer`** : refuse si un processus `Chatouf` existe (point 2), si `Chatouf.exe`, le coffre ou `jeton.txt` est absent, ou si `Preparer` n'a pas été fait. Lit le jeton **sans jamais l'afficher ni l'écrire ailleurs**, définit `FORGE_DATA_DIR` et `CHATOUF_REVIT_JETON` pour le seul processus lancé, démarre Chatouf, puis affiche les consignes : ouvrir le dossier `espace`, ne jamais cliquer sur « Toujours autoriser », vérifier que vos fils habituels sont absents.
- **`Etat`** : affiche, sans rien modifier : processus Chatouf en cours, présence du dossier de données, du `mcp.json`, du coffre et de ses trois skills (`bim-commun`, `bim-voiles`, `bim-sols`), du jeton (présent ou absent, jamais sa valeur).

Aucune variable d'environnement n'est définie de façon durable (ni `setx`, ni registre). Le script n'écrit que sous `<Racine>`.

## Tests

`test_chatouf_essai.ps1`, dans des dossiers factices sous le dossier temporaire du système : analyse syntaxique 5.1 et BOM ; `Preparer` crée les fichiers attendus et un `mcp.json` valide en mode `writes` ; second `Preparer` sans perte ; `Lancer` refuse sans jeton, sans coffre, sans `Preparer`, et quand un processus Chatouf est simulé ; le jeton factice n'apparaît dans aucune sortie ; `Etat` ne modifie rien. Le lancement réel de Chatouf est remplacé par un exécutable factice qui écrit les variables reçues dans un fichier du dossier temporaire.

## Contraintes

- N'écris que `chatouf_essai.ps1` et `test_chatouf_essai.ps1`. Aucun dossier temporaire sous `tests/revit_addin/` ni dans `sorties/`.
- Ne modifie ni `STATUS.md`, ni `docs/`, ni le coffre, ni rien dans `00 - WIP\clone`, ni dans `%APPDATA%\forge`, ni `~/.forge`.
- Ne lis et n'affiche aucun fichier `.env`, ni `jeton.txt`. Ne lis ni ne modifie `C:\Users\sabin\Desktop\Toufik AI\Cerveau\Feriak Cerveau`.
- Pas de sous-agent : tout doit être écrit avant ta fin de tâche.

Termine par un résumé, les réponses aux six points avec fichier et ligne, les modifications, les résultats de tests et les problèmes rencontrés.
