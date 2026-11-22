# Verdict : la ligne du joint coupe le sol (D-072), 2026-11-21

**Exécutant : Fable** (D-071, à la place de Codex). Brief `joint-ligne-t10.md`, correction 1 `correction-1-joint-ligne-t10.md`. **Pas de revue indépendante** : revue Codex due après le 2026-11-25 20:37.

## Modifications (Fable)
- `validation.py`, `sols.py` : voiles `joint` alignés bout à bout réunis (parallèles à 2°, écart en travers ≤ plus grande épaisseur + `TOLERANCE_JOINT_ALIGNE` = 1 cm, écart dans l'axe ≤ `ECART_MAX_JOINT_ALIGNE` = 3,0 m) ; bout de tracé raccordé à l'about d'un voile terminal à une demi-épaisseur près, sans le couper (champ facultatif `voiles_raccordes`, contrôlé par `verifier-fiche`).
- `ContoursSols.cs` : paramètre `jointsFiche` (`JointSol`) ; la ligne du joint sépare les sols sur tout son tracé, ouvertures comprises ; les voiles du joint à moins d'une demi-épaisseur + 1 cm de la ligne y sont ramenés. `FicheValidee.JointsPourSol()`, appel dans `TraiteurLot7`.
- Tests Python et C#, README.

## Vérifications (Claude)
- Première passe : `verifier_lot7.ps1` code 0 (202 Python, 306/306 C#), mais sur la fiche réelle V0042 et V0046 restaient deux joints : décalage en travers de 0,2001 m pour une épaisseur de 0,19997 m (faces alignées) → correction 1.
- Après correction 1 : `verifier_lot7.ps1` code 0 (**203 Python, 307/307 C#**), `git diff --check` propre.
- Essai de fiche (scratchpad, non publié) : décisions de `RDC-travail-3` avec V0011, V0042, V0046 en `joint`. `valider` et `verifier-fiche` réussissent ; JC0001 = V0011 (coupe V0009 et V0030) ; JC0002 = V0042 + V0046 (coupe V0038, raccordé à V0041 et V0049) ; **0 doute ouvert** (les repères JD sont couverts).
- Calcul des sols (DLL Core, `FicheValidee.Lire`, `CagesPourSol`, `JointsPourSol`) : **4 sols, 0 extrémité libre, 0 signalement** : 48,08 / 166,33 / 451,91 / 485,15 m². Référence RDC : 45,98 / 163,46 / 451,18 / 474,09 m².
  - 166,33 contre 163,46 (+1,8 %) : la référence a un double mur au joint (≈ 0,20 m × 14,4 m = 2,9 m²).
  - 451,91 contre 451,18 (+0,2 %).
  - 485,15 contre 474,09 (+2,3 %) : écart partiellement expliqué (double mur du joint, ≈ 3 m² ; cage arrêtée côté logements dans le sol de l'utilisateur, ≈ 3 m²) ; le reste (≈ 5 m²) n'est pas établi.

## Verdict
**ACCEPTÉ par Claude**, sous réserve de la revue Codex. Rien n'est commité, publié ni installé.

## Limites notées par Fable
- Au coin de redent, la fusion des sommets incline légèrement la bande (≈ 5 cm sur la longueur dans le test).
- Avec des voiles décalés en travers, le bord du sol suit la bande centrée sur la ligne, à une demi-épaisseur près du nu réel.
