# Correction 1 — ligne de joint (D-072)

Vérification de Claude : `verifier_lot7.ps1` code 0 (202 Python, 306/306 C#). Mais sur la fiche réelle, les deux voiles de joint alignés ne sont pas réunis et la validation refuse (« voile de moins de 0,30 m après coupe » : deux tracés parallèles coupent le même voile intérieur à 0,20 m d'intervalle).

**Cause mesurée :** les deux voiles (épaisseur 0,19997 et 0,20000 m) sont décalés en travers de **0,2001 à 0,2002 m**, soit exactement une épaisseur : leurs faces sont alignées, cas courant d'un voile qui se décale de son épaisseur. `alignes_joint` exige un écart ≤ plus grande épaisseur + EPS : refus pour 0,2 mm. De même, dans `ContoursSols.Projeter`, la ligne médiane du groupe est alors à une demi-épaisseur pile de chaque voile (≈ 0,1000 contre 0,09999 + 1e-8) : le voile n'est pas ramené.

**À faire :**
1. `validation.py` : constante nommée `TOLERANCE_JOINT_ALIGNE = 0.01` (m, documentée) ; deux voiles sont alignés si l'écart en travers est ≤ plus grande épaisseur + cette tolérance.
2. `ContoursSols.cs`, `Projeter` : un voile du joint est ramené si ses deux bouts sont à ≤ demi-épaisseur de la ligne + 0,01 m (constante nommée, même valeur, commentée). Vérifie qu'aucune autre comparaison de la chaîne (tracé, `raccord_joint`, contrôle `verifier_joints`, extrémités libres) n'échoue sur ce cas limite.
3. Tests :
   - Python : deux voiles alignés décalés en travers d'une épaisseur + 0,3 mm, séparés par une ouverture traversée par un voile intérieur → **un seul joint**, voile intérieur coupé **une fois**, fiche acceptée par `verifier-fiche` ; un décalage d'une épaisseur + 2 cm donne deux joints.
   - C# : même géométrie (décalage d'une épaisseur + 0,3 mm, ouverture) → deux sols, aires exactes, aucune extrémité libre, aucun signalement.
4. `verifier_lot7.ps1` code 0. Mets à jour le README si la règle y est décrite.

Mêmes contraintes que le brief `joint-ligne-t10.md`. Termine par un compte rendu court (modifications, nombres de tests).
