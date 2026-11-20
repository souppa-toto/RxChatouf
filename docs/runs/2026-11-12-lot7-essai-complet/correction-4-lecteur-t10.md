# Lecteur DXF (tâche 10) — correction 4 : retour couvert à une demi-épaisseur près (autorisée par l'utilisateur)

**Ton rôle :** exécutant ; Claude orchestre et vérifie. Pas de workflow, de revue ni de délégation.

## Constat (vérifié par Claude après ta correction 3)
- Tests : 189 OK. R+1 identique. Plus aucune superposition.
- Au RDC, en revanche, les deux retours de 3,50 m ne sont **pas** considérés comme couverts par le voile continu V0005. Ce voile mesure 16,54 m, a pour sources `17E0 1896 1897 18D6 18D8` et est classé « à confirmer ».
- La raison : l'axe d'un retour va d'un axe de façade à l'autre, alors que le voile continu s'arrête au **nu** de la façade. Le retour dépasse donc le voile de **0,10 m**, soit une demi-épaisseur de façade, à un bout.
- Le lecteur émet alors deux doutes « recouvrement partiel avec un voile existant », à (11,567 ; 61,727) et (22,244 ; 69,558).
- Les quatre façades voisines ne sont plus prolongées jusqu'à l'axe : elles perdent 0,10 m (sources `18D9 2EE`, `1B97 256 2B7`, `18DB 27B`, `1B91 256 2B7`).
- Diagnostic des sols en mode strict : 13 → 17 extrémités libres.

## Correction demandée
1. Considère un retour comme **entièrement couvert** par un voile existant colinéaire quand ce voile le recouvre partout, sauf à chaque bout sur au plus la demi-épaisseur de la façade raccordée à ce bout, plus la tolérance de contact.
2. Dans ce cas :
   - aucun voile de retour n'est ajouté et aucun doute n'est émis ;
   - les façades sont **prolongées comme si le retour était accepté**, jusqu'à l'intersection de leur axe avec l'axe du voile existant, comme le fait déjà le cas accepté ;
   - le voile existant reste intact : ne le découpe pas et ne le prolonge pas.
3. Le recouvrement vraiment partiel (au-delà de cette marge) garde le comportement de la correction 3 : doute, aucun voile, aucun prolongement.
4. Rien d'autre ne change. Tous les tests actuels restent verts sans modification. Le R+1 doit rester identique. Au RDC, par rapport à l'état de la correction 3, les seuls changements attendus sont :
   - les deux doutes disparaissent ;
   - les quatre façades retrouvent leurs extrémités de l'état précédent, à l'intersection des axes ;
   - aucun voile superposé.
5. Test à ajouter : un voile continu colinéaire qui s'arrête au nu des façades (marge d'une demi-épaisseur). Le résultat attendu : aucun doute, les façades prolongées jusqu'à son axe, aucune superposition, un réseau fermé. Le contre-exemple de la revue (P0/P1) reste un doute s'il dépasse la marge. Sinon, ajuste son test et explique pourquoi.
6. Mets à jour le README.

## Contraintes
- Python est refusé dans ton bac à sable : Claude exécute les tests et `analyser`.
- Ne touche qu'à `src/lecture_plan/outil.py`, `src/lecture_plan/README.md` et `tests/test_lecture_plan.py`.
- Aucune valeur propre au projet. Aucun commit.

Ne lis pas et n'affiche pas `.env`. Termine par un résumé, les modifications, les tests ajoutés et les problèmes rencontrés.
