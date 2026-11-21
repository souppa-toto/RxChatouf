# Correction des sols, tâche 10 du lot 7A : voiles mixtes et limite de prolongement

Tu es l'exécutant. Claude orchestre et vérifie. Ne lance pas `/codex-workflow`, ne fais pas de revue toi-même.

## Contexte

Sur la fiche réelle du RDC, `ContoursSols.Calculer` ne trouve qu'un sol de 48 m². L'utilisateur a dessiné à la main dans Revit le sol attendu : une boucle de 1 107 m² au nu intérieur, sans ajouter de voile. Analyse de Claude (`essai-t10.md`, section « Sol dessiné par l'utilisateur ») :

1. **Voiles mixtes.** Une même ligne du DXF peut être d'abord un **retour de façade** (redent de 0,5 à 1,55 m), puis continuer comme **cloison intérieure** (longueur totale de 7 à 7,5 m). La fiche la classe `interieur` et `Calculer` l'écarte (ligne 30). Le réseau extérieur reste ouvert. De même, une encoche de façade (loggia ou entrée en creux) est bordée de voiles classés `interieur`.
2. **Prolongement trop court.** Un voile extérieur s'arrête à 0,30 m de l'axe du voile qu'il doit rejoindre en T. Ailleurs, un angle est ouvert de 0,32 m sur l'un des deux voiles. `Prolonger` limite le prolongement à l'épaisseur du voile (0,20 m, D-065).

Les jonctions en T sont déjà coupées par `Construire` : ne réécris pas ce qui marche.

## Objectif

Fichier principal : `src/revit_addin/Chatouf.Revit.Core/ContoursSols.cs`. Tests : `tests/revit_addin/Chatouf.Revit.Tests/Lot7Sols.cs` (et `Program.cs` si l'enregistrement des tests l'exige).

**A. Voiles intérieurs dans le réseau des sols.**
- Le graphe des sols (`enveloppe`) contient les voiles `exterieur`, `joint` **et** `interieur`. Les cages ne changent pas : réseau et trémies comme aujourd'hui.
- On calcule les faces bornées. Deux faces bornées qui partagent une arête dont **tous** les voiles sont `interieur` sont **fusionnées** en une seule face de sol. Une arête qui porte au moins un voile `exterieur` ou `joint` sépare deux sols, comme aujourd'hui.
- Le contour d'une face fusionnée est son bord extérieur. Il est décalé au nu intérieur selon l'épaisseur de **chaque arête de bord, quel que soit son classement**. Un retour classé `interieur` qui borde le sol donne donc son nu.
- Une cloison intérieure qui ne sépare rien (extrémité dans une pièce, porte) ne coupe pas le sol et ne crée ni trou ni signalement.
- Le seuil d'aire, la largeur de 0,50 m (espace de joint), les zones et les trémies s'appliquent **après** la fusion, au sol fusionné.
- `VoilesBord` liste les voiles réellement sur le contour du sol (et des trémies), pas les cloisons intérieures.
- **Extrémités libres** : on ne signale que les extrémités des voiles `exterieur`, `joint` et `cage` qui ne touchent rien dans le graphe complet, voiles intérieurs compris. Une extrémité libre d'un voile `interieur` n'est jamais signalée.

**B. Limite de prolongement.**
- Ajoute à `ReglagesContoursSols` un réglage `FacteurProlongement`, par défaut **1,75**. Le prolongement d'un voile vers un autre voile, ou d'un angle ouvert (règle mutuelle de D-065), est permis jusqu'à `FacteurProlongement × épaisseur du voile prolongé` au lieu de l'épaisseur. Pour l'autre voile de l'angle, même règle avec son épaisseur. Valide le réglage : nombre fini et ≥ 1, sinon `ArgumentException`.
- Au-delà de la limite, rien n'est inventé : l'extrémité reste libre.
- Les voiles intérieurs peuvent servir de cible. Ils peuvent aussi être prolongés : une fermeture parasite par une cloison n'a pas d'effet, puisque les faces séparées par des voiles intérieurs sont fusionnées.

## Contraintes

- Aucune valeur propre au projet dans le code : pas d'identifiants, pas de coordonnées de la fiche.
- Ne modifie pas `TraiteurLot7.cs`, sauf s'il faut y passer le nouveau réglage. Il transmet déjà tous les segments avec leur classement.
- Garde un graphe planaire et le comportement des cages, zones, joints et seuils.
- Mets à jour `src/revit_addin/README.md`, section « Sols calculés depuis les voiles posés », en deux ou trois phrases.
- Aucun commit, aucune installation, n'ouvre pas Revit.
- Compile et lance les tests C# si tu le peux (SDK .NET dans `%LOCALAPPDATA%\Microsoft\dotnet`). Python est refusé dans ton bac à sable : Claude lancera `tests/revit_addin/verifier_lot7.ps1`.

## Critères d'acceptation et tests attendus (cas synthétiques dans `Lot7Sols.cs`)

1. **Retour mixte.** Façade rectangulaire avec un redent de 0,50 m. Le retour est le début d'un voile `interieur` de 6 m qui continue vers l'intérieur. Attendu : un seul sol, aire exacte au nu intérieur, aucune extrémité libre.
2. **Encoche.** Façade avec une encoche rectangulaire ouverte vers l'extérieur, bordée de trois voiles `interieur`. Attendu : l'encoche est hors du sol, aire exacte.
3. **Cloisons.** Un rectangle extérieur coupé en deux par une cloison `interieur` qui va d'une façade à l'autre, plus une cloison qui s'arrête au milieu d'une pièce. Attendu : **un** sol (le rectangle entier), aucune extrémité libre signalée.
4. **Séparation conservée.** Deux rectangles accolés, séparés par un voile `exterieur` commun. Attendu : deux sols.
5. **Prolongement.** (a) Voile extérieur de 20 cm arrêté à 0,30 m de l'axe d'un autre voile en T : fermé. (b) Angle ouvert de 0,32 m d'un côté et 0,10 m de l'autre : fermé au point de rencontre des axes. (c) Écart de 0,45 m pour un voile de 20 cm : extrémité libre signalée, pas de sol.
6. Réglage `FacteurProlongement` invalide (0,5 ; NaN) : `ArgumentException`.
7. Tous les tests existants passent. Adapte un test existant seulement si son attente contredit A ou B, et dis lequel et pourquoi.

Ne lis pas et n'affiche pas `.env`. Termine par un résumé, les modifications, les résultats de tests et les problèmes rencontrés.
