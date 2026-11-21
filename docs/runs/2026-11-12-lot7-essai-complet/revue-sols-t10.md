# Revue Codex : correction des sols, tâche 10

Journal : `codex-revue-sols-t10.log`. Verdict : **needs-attention**. Les deux constats sont moyens et ne touchent que le cas avec zones :
1. `NettoyerContour` est appelé avant le filtrage par aire et par largeur. Une découpe de zone de 4 mm lève une `ArgumentException` et fait échouer tout le calcul, alors qu'elle était auparavant écartée avec `SOL-ECARTE`.
2. Chaque partition nettoie séparément sa frontière commune avec la voisine. Un ressaut de 3 mm entre deux zones peut ouvrir une fente non signalée (perte de 0,0086 m²).

Lecture de Claude : constats pertinents. La fiche réelle n'a pas de zone, mais la partie à −0,65 en demandera une. Correction 2 : `correction-2-sols-t10.md`.
