# Revue finale — Lot 1

Revue `adversarial-review` de Codex, en lecture seule, le 2026-11-04. Codex n'a pas pu lancer Python et n'a modifié aucun fichier (heures de modification contrôlées). **Verdict : `needs-attention`, « ne pas livrer ».**

Claude a reproduit chaque constat et mesuré son effet sur le plan réel. Le rappel et les mesures réelles portent sur la version acceptée avec réserves du 2026-11-04.

| Gravité (Codex) | Constat | Reproduction synthétique par Claude | Effet mesuré sur le RDC réel |
|---|---|---|---|
| Élevée | Une face dupliquée permet un second voile (`outil.py:498-505`) | **Confirmé.** Faces à −0,16, 0 et 0,20 m : 1 voile de 16 cm. Même plan avec la face à 0 en double : 2 voiles, de 16 et 20 cm. | Aucune paire de voiles voisins d'épaisseurs différentes. Une paire côte à côte de 20 cm sur 2,7 m (`V0085`, `V0086`), à regarder : cause non établie. |
| Élevée | La fusion peut déplacer un axe (`outil.py:603-609`) | **Confirmé.** Deux portions de 50 m avec 0,1° au raccord : 1 voile de 100 m, confiance `forte`, écart de 43,6 mm au raccord. | Écart maximal entre les faces et l'axe de 0,4 mm sur les 147 voiles (3 560 points contrôlés). Dépend de la géométrie du plan : rien ne l'empêche sur un autre plan. |
| Moyenne | Un échec d'écriture laisse des rapports de générations différentes (`outil.py:755`) | **Confirmé.** CSV en lecture seule et plan modifié : code 2, sans trace d'exception, mais `fiche_brouillon.json` et `verification.dxf` remplacés, CSV ancien conservé. | Non applicable à la mesure. Risque réel si la liste reste ouverte dans Excel pendant une nouvelle analyse. |

## Conclusion de Claude

- Ces défauts n'altèrent pas de façon mesurable le résultat actuel du RDC.
- Les deux premiers violent toutefois des règles du lot ou du cahier des charges : le choix du vis-à-vis le plus proche et la tolérance de position. Ils pourraient produire un voile en trop ou décalé sur un autre plan, sans doute et avec une confiance `forte` pour le second.
- **Livraison suspendue :** la limite de deux corrections est atteinte. Une troisième demande l'accord de l'utilisateur.

Scripts de reproduction : dans le scratchpad de la session, non conservés dans le dépôt. Les trois cas devront devenir des tests de non-régression si la correction est autorisée.

## Revue après la correction 3

Revue `adversarial-review` de Codex, relancée à la demande de l'utilisateur, le 2026-11-04 à 19:51, en lecture seule. Codex n'a pas pu lancer Python et n'a modifié aucun fichier. **Verdict : `needs-attention`, « ne pas livrer ».** Elle considère les trois premiers constats comme couverts par le code et les tests ; Claude les a rejoués avec succès après la correction 3 (`verdict.md`, passage 4).

| Gravité (Codex) | Constat | Contrôle par Claude | Effet sur le RDC réel |
|---|---|---|---|
| Élevée | Une copie partielle raccourcit un voile sans doute (`outil.py:603-604`) | **Confirmé.** Faces de 1 m plus une copie de 0,8 m : voile de 0,8 m au lieu de 1 m, confiance `forte`, aucun doute. Sur 10 m avec une copie de 9,8 m : 9,8 m. Avec une copie de 5 m : 10 m, sans perte. La perte observée reste sous `recouvrement_minimal`, soit moins de 30 cm par reliquat. | Non isolé. Borne : 2,9 m de faces non couvertes sans doute, en zones de 0,6 m au plus, dont la cause n'est pas établie. |
| Moyenne | Deux publications simultanées peuvent mélanger les générations (`outil.py:951-958`) | **Non reproduit.** Déduit de la lecture par Codex. | Aucun dans l'usage actuel : un seul utilisateur, lancement manuel. |

**Conclusion de Claude :** le premier constat contredit l'invariance aux copies demandée par la correction 3 et la règle de préférer un doute à une perte silencieuse. Le second ne touche pas l'usage actuel. Livraison suspendue : la correction exceptionnelle de D-021 est consommée, et la suite demande l'accord de l'utilisateur.

## Revue limitée aux corrections 4 et 4b

Revue `adversarial-review` de Codex, limitée au changement, le 2026-11-04 à 20:44, en lecture seule. Codex n'a pas pu lancer Python et n'a modifié aucun fichier. **Verdict : `needs-attention`**, deux constats de gravité moyenne.

| Constat | Contrôle par Claude | Effet sur le RDC réel |
|---|---|---|
| Une copie partielle fait passer la confiance de `faible` à `forte` (`outil.py:757-758`) | **Confirmé.** A de 10 m, B de 10 m décalée de 5 m : voile de 5 m `faible`. Avec une copie de B limitée au recouvrement : même géométrie, `forte`. | Non isolé. Borne : 41 voiles `forte` ont plus de deux sources, soit 244,3 m. Géométrie inchangée. |
| Une perte répartie entre copies échappe au seuil de 1 cm (`outil.py:907-908`) | **Confirmé en partie.** Sur le cas synthétique de Codex : pas de doute de reliquat pour la perte d'environ 1,5 cm. Les deux voiles sont toutefois `faible`, et d'autres doutes signalent la zone. | Non mesuré. Perte de quelques centimètres, sur une géométrie construite pour ce cas. |

**Conclusion de Claude :** ni l'un ni l'autre ne change la géométrie retenue sur le RDC. La gravité des constats baisse d'une revue à l'autre. Conséquence pratique : la confiance `forte` ne doit pas servir à dispenser un voile de vérification. Décision de l'utilisateur attendue.
