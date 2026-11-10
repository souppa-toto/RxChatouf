# Revue finale Codex — Lot 4

## Tentative du 2026-11-08 : non réalisée

La commande `adversarial-review --wait --scope working-tree --model gpt-6-astra` s'est arrêtée au début de son travail, sans constat :

> You've hit your usage limit. [...] try again at 11:44 PM.

Aucune revue n'a eu lieu. Le quota Codex est épuisé jusqu'à l'heure indiquée.

## Revue du 2026-11-09 à 06:48

Verdict : **`needs-attention`**. Compilations et tests non relancés par la revue.

**1. [élevé] L'annulation ne détecte pas certaines modifications manuelles** (`RelevesLot4.cs:19-24`). Si seul le paramètre Commentaires change, aucun champ relevé ne bouge : `ComparaisonLot` ne voit aucun écart et `annuler_lot` supprime l'élément avec les données ajoutées. Contraire à EF-14. Recommandation : inclure les paramètres d'occurrence éditables et les propriétés géométriques omises ; essai où seul Commentaires change.

**2. [moyen] Nombre de sommets non borné avant la validation quadratique** (`ValidationLot.cs:114-124`). Une requête de 712 397 octets, sous la limite HTTP de 1 Mio, impose 511 952 000 comparaisons sur le fil Revit, que l'expiration n'interrompt pas. Un client authentifié peut figer l'interface. Recommandation : limite du nombre de sommets et de trémies avant toute boucle, reflétée dans le schéma ; test de refus immédiat.

## Revue après la correction 2 (2026-11-09)

Verdict : **`needs-attention`**. Les deux constats précédents ne sont plus signalés. Un nouveau constat :

**[élevé] L'annulation peut supprimer un élément peint manuellement** (`RelevesLot4.cs:25-28`). Peindre une face ne change ni les paramètres d'occurrence ni l'axe : le relevé n'y voit aucun écart, et `annuler_lot` peut supprimer l'élément. Conclusion de la revue issue du code et de la référence de l'API, non reproduite dans Revit. Recommandation : refuser l'annulation si un élément a des faces peintes, ou comparer leurs affectations.

Avis de Claude : le relevé ne lit effectivement pas la peinture. La limite de deux corrections est atteinte ; décision de l'utilisateur attendue.

## Revue après la correction 3 (2026-11-09)

Périmètre limité à `correction-3.md` (D-035). Verdict : **`approve`**, aucun constat. La revue a relu le code sans relancer les compilations ni les tests ; l'analyseur PowerShell était bloqué dans son environnement. Réserve D-034 exclue du périmètre, donc toujours ouverte. Claude a relancé compilations et tests de son côté (`verdict.md`, passage 4). L'annulation d'un sol reste à essayer dans Revit.

## Revue de la correction 4 (2026-11-10) : `needs-attention`, corrigée

Revue Codex limitée à la correction 4, en lecture seule (compilations et tests non relancés par le relecteur).

- **[élevé] Sauvegarde commune aux deux années** (`poste_lot4.ps1`) : après une installation 2027, un `Desinstaller` sans `-AnneeRevit` aurait vidé `Addins\2026` et laissé l'essai 2027 en place. Constat établi par lecture, jugé exact par Claude.
- **Suite :** correction 4b (`correction-4b.md`) : `annee.txt` dans la sauvegarde, refus avant toute suppression si l'année diffère, sauvegarde ancienne traitée comme 2026, tests croisés ajoutés. Contrôlée par Claude (relecture du code, `test_poste_lot4.ps1` réussi). **La revue n'a pas été relancée après la correction 4b.**
