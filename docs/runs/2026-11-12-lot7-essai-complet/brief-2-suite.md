# Suite du brief — tâche 2 du lot 7A

Réponse à ta question : **oui, refuse une trace seule.** Règle simplifiée, qui prime sur le brief :

- **Une zone ne vient que d'une polyligne fermée du calque `LIMITE_NIVEAU`** dans le DXF de vérification rendu par l'utilisateur (`--verification`), avec son texte de décalage à l'intérieur (D-056).
- Les `limites_niveau` proposées par le brouillon ne sont qu'une aide au tracé : elles figurent déjà sur ce calque dans le DXF de vérification, et l'utilisateur les complète en polyligne fermée. `valider` ne les transforme jamais en zone.
- **Supprime le type de ligne CSV `limite`** : une ligne `limite` dans `decisions.csv` est refusée avec un message qui renvoie au tracé sur `LIMITE_NIVEAU`. Mets le README à jour en conséquence.
- Dans la fiche validée, `zones[].source` vaut toujours `"trace"`.

Reprends maintenant tout le brief `brief-2.md` avec cette règle : tests d'abord, puis le code, le README, sans exécuter Python.

Ne lis pas et n'affiche pas `.env`. Termine par un résumé, les modifications, les résultats de tests et les problèmes rencontrés.
