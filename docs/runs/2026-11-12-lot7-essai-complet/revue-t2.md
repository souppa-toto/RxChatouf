# Revue finale Codex — tâche 2 (2026-11-14)

# Codex Adversarial Review

Target: working tree diff
Verdict: needs-attention

Ne pas livrer : des décisions périmées peuvent être appliquées aux mauvais voiles et des zones tracées peuvent disparaître silencieusement. Revue statique ; tests non exécutés.

Findings:
- [high] Un ancien CSV peut valider les mauvais voiles (src/lecture_plan/validation.py:139-141)
  Le rattachement vérifie seulement l'existence de l'identifiant. Or fusionner_baies renumérote les voiles à chaque analyse. Après modification du plan ou de la configuration, un ancien CSV peut donc appliquer « joint », « interieur » ou « non » à un autre voile portant le même identifiant. Les coordonnées et épaisseurs présentes dans le CSV sont ignorées. Le SHA-256 du brouillon enregistré ensuite ne détecte pas cette discordance : des coupes ou exclusions non approuvées peuvent être publiées comme validées.
  Recommendation: Lier la liste de décisions à l'empreinte du brouillon dont elle provient et refuser une discordance. Ajouter un test utilisant deux brouillons ayant les mêmes identifiants mais des géométries différentes.
- [medium] Les zones contenues dans un bloc peuvent être ignorées sans refus (src/lecture_plan/validation.py:213-217)
  Un INSERT sur le calque 0 contenant une polyligne fermée et sa cote sur LIMITE_NIVEAU est éliminé par le filtre de calque avant le refus des INSERT. _entites_verification parcourt uniquement ENTITIES, donc les entités de sa définition BLOCKS ne sont jamais examinées. Bien que lire_dxf développe ces blocs, son résultat géométrique est inutilisé ici. La validation peut ainsi réussir avec zones=[] et des décalages à zéro malgré une zone dessinée.
  Recommendation: Détecter les entités LIMITE_NIVEAU dans les blocs développés et refuser explicitement leur insertion si elle n'est pas prise en charge. Tester un INSERT sur un autre calque contenant une zone et sa cote, y compris avec imbrication.

Next steps:
- Corriger ces deux validations, ajouter les tests ciblés, puis exécuter la suite et l'essai sur la fiche réelle.

## Lecture de Claude

Les deux constats sont exacts et réalistes : une liste de décisions remplie sur une ancienne analyse appliquerait ses verdicts à d'autres voiles, sans alerte ; une zone dessinée dans un bloc AutoCAD serait ignorée sans refus. Livraison suspendue ; la tâche est déjà à trois corrections (D-058), une quatrième demande l'accord de l'utilisateur.

---

# Revue limitée — après la correction 4 (D-059), 2026-11-14 à 18:52

**Verdict : `approve`, aucun constat.** Portée : liaison de la liste de décisions à l'empreinte du brouillon, refus des zones dessinées dans un bloc. Codex a vérifié par lecture du diff, du code et des tests ciblés, sans exécuter les tests ; les 135 tests Python ont été relancés par Claude le même jour, tous réussis. Journal : `revue-t2b.log`. Tentatives précédentes interrompues (limite d'usage de Codex, puis arrêt de la tâche d'attente faute de mémoire).
