# Correction 1 — lot 7A, tâche 1

Lis d'abord `docs/runs/2026-11-12-lot7-essai-complet/verdict-1.md` : il contient les résultats que Claude a obtenus en exécutant ton code. Python reste inaccessible chez toi : n'essaie pas de le lancer, Claude exécutera.

L'utilisateur a choisi **une seule correction avec une autre méthode pour les sols**. Si elle échoue aussi sur le vrai RDC, on passera au repli (sols à la main). Le DXF du R+1 sera réexporté en mètres par l'utilisateur : **ne change rien au traitement des unités**.

## 1. Défauts simples

- `tests/test_sols.py` ligne 169 : parenthèse non fermée.
- **Motifs des doutes : chaînes fixes.** Un doute de sol ne met plus de coordonnées dans `motif` ; elles vont dans `position` (et `portion` si besoin), comme les doutes du lot 1. Les motifs de doutes de sols et de joints sont exactement : « Enveloppe non fermée : sol à tracer à la main », « Enveloppe fermée avec des voiles à confirmer », « Arête du sol non recalée sur une face de voile », « Limite de la zone à −0,65 non trouvée d'un bord à l'autre », « Aucune trémie détectée : à confirmer sur la fiche », « Tracé du joint non déduit ». Le `motif` d'un **sol** peut rester descriptif ; le regroupement se fait sur le motif du **doute**. Attendu sur le vrai RDC : au plus 15 groupes.

## 2. Nouvelle méthode des sols (remplace l'enveloppe par voiles extérieurs)

Constat sur le vrai RDC : l'enveloppe ne ferme jamais, parce que seuls 31 voiles sur 96 sont classés `extérieur` et que les façades sont interrompues par les baies (fenêtres, portes : trous de 0,5 à 3 m dans le calque structure). La nouvelle méthode ne dépend plus du classement extérieur/intérieur pour trouver l'emprise.

Méthode imposée, en deux temps : **topologie par grille, précision par les faces des voiles.**

1. **Emprise des murs.** Pour chaque voile retenu (toutes classes), son empreinte est le rectangle axe ± demi-épaisseur.
2. **Grille de 5 cm** sur la boîte englobante des voiles, marge de 2 m. Marquer les cellules dont le centre est dans une empreinte. Fermeture morphologique de rayon `rayon_fermeture_baies` (nouvelle clé de configuration, défaut 1,60 m) : dilatation puis érosion, noyau en disque. Cela ferme les baies de façade jusqu'à environ 3,2 m sans souder deux murs parallèles plus éloignés.
3. **Extérieur** = composante connexe (4-voisinage) des cellules libres, après fermeture, qui touche le bord de la grille. **Bâtiment plein** = toutes les cellules qui ne sont pas l'extérieur.
4. **Contour du sol au nu intérieur des façades.** Le sol est le bâtiment plein moins l'empreinte (avant fermeture) des murs qui touchent l'extérieur (les murs de façade). Les murs intérieurs sont **dans** le sol : la dalle passe dessous. Une composante connexe de ce masque = un sol.
5. **Vectorisation.** Extraire le contour de chaque composante (suivi de bord), simplifier (Douglas-Peucker, tolérance 7,5 cm), puis **recaler chaque arête sur la face de voile la plus proche** : face parallèle à 2° près, à moins de 10 cm ; l'arête prend la droite exacte de la face, et chaque sommet devient l'intersection des deux droites recalées voisines. Une arête qui traverse une baie fermée prend la droite des faces voisines alignées. Une arête sans face recalable reste issue de la grille : le sol devient `a_confirmer` avec le doute « Arête du sol non recalée sur une face de voile ».
6. **Découpe aux joints**, puis **zone basse** : comme avant, mais sur ces sols.
7. Ensuite les règles déjà écrites : trémies, surfaces, sens trigonométrique, fusion des sommets.
8. **Classement** : `principal` si toutes les arêtes sont recalées ; `zone_basse` pour le morceau de la zone à −0,65 ; `a_confirmer` sinon. Une composante de moins de 2 m² est ignorée et comptée dans `resume` (`sols_ignores_petits`) : plus aucun sol à 0 m² ou à 2 sommets.

Performance : une grille de 5 cm sur 80 × 50 m fait environ 1,6 million de cellules. Utilise `bytearray` et des boucles simples ; la fermeture par disque peut se faire par une transformée de distance (chanfrein 3-4, deux passes) plutôt que par noyau explicite. L'analyse du vrai RDC doit rester sous 60 s.

## 3. Joints

Sur le vrai RDC, aucun voile de 18 cm n'est lu : un joint apparaît comme **deux voiles parallèles de 20 cm séparés de quelques centimètres** près du texte `JD`. Déduis `trace` ainsi : parmi les voiles dont l'axe passe à moins de 3 m du texte, cherche une paire parallèle (2°) dont les faces en regard sont distantes de 0,5 à 8 cm ; la trace est la ligne médiane de cet espace, prolongée d'un bord à l'autre du bâtiment plein. Sinon, l'ancienne règle. Sinon `trace: null` et le doute fixe « Tracé du joint non déduit ». La fermeture morphologique ne doit pas souder l'espace du joint dans le masque des sols : la découpe par la trace sépare les sols quoi qu'il arrive. Attendu sur le vrai RDC : 3 traces sur 3, découpant le bâtiment en trois sols principaux.

## 4. Tests à ajouter ou adapter

- Rectangle 10 × 6 m dont une façade a une baie de 2 m (deux voiles alignés séparés de 2 m) : un sol `principal` de 9,6 × 5,6 m, sommets à ± 1 mm après recalage.
- Même rectangle avec une baie de 4 m : doute fixe « Enveloppe non fermée : sol à tracer à la main », aucun sol `principal`.
- Rectangle avec un mur intérieur traversant : **un seul** sol.
- Joint en double mur : deux voiles parallèles de 0,20 m séparés de 3 cm au milieu, texte `JD` à côté : `trace` au milieu de l'espace, deux sols principaux.
- Plan en L : un sol à 6 sommets, surface exacte.
- Les tests existants restent verts ; adapte seulement ceux qui supposaient l'ancienne méthode, et dis lesquels dans ton résumé.

## Critères d'acceptation (Claude les mesurera)

1. Tous les tests passent.
2. Vrai RDC : 96 voiles et 3 joints inchangés ; 3 traces de joints ; au plus 15 groupes de doutes ; **trois sols `principal` d'environ 163, 451 et 474 m², et une `zone_basse` d'environ 46 m², chacun à 1 % près**, ou, sinon, le résultat exact obtenu sans rien forcer.
3. Analyse du vrai RDC en moins de 60 s.
4. Mêmes contraintes que le brief : bibliothèque standard, déterminisme octet pour octet, aucun fichier hors des cinq, rien hors du dépôt, aucune coordonnée réelle dans le code, les tests ou le README.

Dans ton résumé final, liste les points du code dont tu n'es pas sûr sans exécution. N'écris plus aucun fichier après ce résumé.

Ne lis pas et n'affiche pas `.env`. Termine par un résumé, les modifications, les résultats de tests et les problèmes rencontrés.
