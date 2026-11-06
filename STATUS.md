# STATUS

Dernière mise à jour : 2026-11-06

## Où en est le projet

- **Phases 1 (socle) et 2 (orchestration) :** en place et testées, sauf les deux contrôles listés sous « NON TESTÉ ».
- **Phase 3 (recherche) :** faite le 2026-11-01 avant la lecture du besoin réel. Conclusion et options écartées, le reste est réutilisable selon le diagnostic.
- **Étude Chatouf × Revit :** cadre fixé par `Revit_Etude_Besoin.md` (D-007). **Diagnostic validé le 2026-11-01** : `docs/study/00-diagnostic-initial.pdf`.
- **Cadrage :** validé le 2026-11-01 (D-008) : `docs/study/01-cadrage.pdf`. Exigence ajoutée : boucle d'auto-amélioration des skills et des agents.
- **Brique 1 (connexion Chatouf ↔ Revit) :** validée le 2026-11-01 (D-009) : `docs/study/02-brique-1-synthese.pdf`. Direction d'étude, rien n'a été testé.
- **Brique 2 (lecture des plans) :** validée le 2026-11-02 (D-010) : `docs/study/03-brique-2-synthese-v2.pdf` (fait foi ; `03-brique-2-synthese.pdf` est périmé, verrouillé à l'écriture lors de la mise à jour). Direction d'étude. Plans sans poteau, poutre ni matériau, pas de plan de structure : essais sur voiles et sols seulement. Voile = couche de 20 cm du mur 20 + 3 + 11. Cotes = dessus de dalle brute. Deux points ouverts, à vérifier auprès de l'architecte avant de modéliser le RDC : écart de 60 cm de `EST-PIGNION`, emplacement de la partie à −0,65. Aucun voile reconstruit, aucun test dans Revit, aucune IA essayée sur ces fichiers.
- **Brique 5 (moteur de modélisation Revit) :** validée le 2026-11-02 (D-011) : `docs/study/04-brique-5-synthese.pdf`, notes : `docs/study/04-brique-5-moteur.md`. Direction d'étude : garder la connexion du dépôt, remplacer ses outils de création par 8 outils métier. Gabarit extrait par script, jamais ouvert dans Revit.
- **Brique 3 (gestion des connaissances BIM) :** validée le 2026-11-02 (D-012) : `docs/study/05-brique-3-synthese.pdf`, notes : `docs/study/05-brique-3-connaissances.md`. Direction d'étude : coffre BIM dédié en Markdown et Git, lu par les skills de Chatouf, règles vérifiables dans les outils. Rien de créé ni de testé.
- **Brique 6 (vérification et contrôle qualité) :** validée le 2026-11-02 (D-013) : `docs/study/06-brique-6-synthese.pdf`, notes : `docs/study/06-brique-6-controle.md`. Direction d'étude : contrôles par calcul dans l'add-in, Solibri en complément manuel, 3 outils ajoutés à D-011 (11 au total). Rien de testé.
- **Brique 4 (orchestration des tâches) :** validée le 2026-11-02 (D-014) : `docs/study/07-brique-4-synthese.pdf`, notes : `docs/study/07-brique-4-orchestration.md`. Direction d'étude : agent unique, ordre gardé par les outils, 13 outils au total, petite adaptation de Chatouf sur une copie. Rien de testé.
- **Rapport final de l'étude :** validé le 2026-11-02 (D-018) : `docs/study/09-rapport-final.pdf`. Projet plausible pour voiles et sols, non démontré.
- **Cahier des charges :** version 1 validée le 2026-11-03 (D-019) : `docs/spec/cahier-des-charges.pdf`, source : `docs/spec/cahier-des-charges.html`. Plan en 7 lots ; aucun lot lancé.

Le sujet est validé : faire évoluer Chatouf (`00 - WIP\clone\forge`, en lecture seule) pour qu'il lise des plans et modélise dans Revit selon la charte BIM de l'utilisateur.

## Vérifié (2026-11-01)

- `.env` est ignoré par git et absent de l'historique.
- **Workflow Codex de bout en bout** via `/codex-workflow` : exécution avec `gpt-6-astra` (confirmé dans le journal de session), vérification par Claude, revue `adversarial-review` (verdict `approve`). Trace : `docs/runs/2026-11-01-smoke-test/`.
- **Clé OpenRouter valide**, et `perplexity/sonar` répond via le fournisseur Perplexity.
- **Recherches de la phase 3 :** 8 requêtes lancées par l'utilisateur, pour un coût réel de 0,05102 $.

## Points d'attention

- **La clé OpenRouter n'a aucune limite de dépense** (`limit: null`). Avant les recherches : 0,405 $ consommés sur cette clé et 11,08 $ sur 16 $ de crédits pour le compte. Il restait donc environ 4,92 $, soit environ 4,86 $ après les recherches (calcul, non relu).
- **Les réponses de `perplexity/sonar` contiennent des erreurs** : ne pas les citer sans le tableau de la section 2 de la synthèse.
- **`perplexity/sonar` coûte surtout par recherche** : 0,005 $ par recherche web, contre 1 $ par million de tokens en entrée comme en sortie (tarif public relevé le 2026-11-01).
- `sonar` est le seul modèle Perplexity testé.
- Le script de recherche a passé ses contrôles hors ligne et son exécution réelle, sans revue Codex (D-006).

## Limites de la phase 3

- **Pages inaccessibles (403) :** FAQ Autodesk Assistant, conditions d'Autodesk, article MDPI, page OpenAI. Les constats concernés sont marqués `RECOUPÉ` ou `NON VÉRIFIÉ`.
- **Lacunes :** RGPD, AWS et contrats clients.
- **Écarts relevés dans le coffre :** non corrigés, le coffre n'a pas été modifié.
- **Aucun test dans Revit.**

## NON TESTÉ

- Exclusion du `CLAUDE.md` parent : `/memory` a été annulé. Indice favorable, sans valeur de contrôle complet : seul le `CLAUDE.md` du projet figurait dans le contexte de la session du 2026-11-01.
- Application des règles de refus de `.claude/settings.json` : volontairement pas d'essai de lecture de `.env`.

## En attente de l'utilisateur

1. Vérifier auprès de l'architecte l'écart de 60 cm de `EST-PIGNION`, l'emplacement de la partie à −0,65, ainsi que l'épaisseur et la nature du sol du RDC (23 cm lus sur la coupe ; `EC_DALLE_BA_23` ou `EC_DALLE_DAP_16+5+2`, D-028). Préciser avec la DSI le modèle et la voie d'accès. Usages autorisés par Eiffage selon l'utilisateur, clé API obtenue par la DSI. Chatouf et l'add-in iront sur le poste Eiffage, avec Revit. Numéro 2026.x à relever au premier essai. Cadrage validé (`docs/study/01-cadrage.pdf`). `BON--R+2` : R+2 du bâtiment B. Niveaux : déjà dans le gabarit, altimétrie à ajuster et à confirmer par l'utilisateur. *Contenu de la maquette numérique* et *Nomenclature* : non nécessaires au premier essai, non couverts par le contrôle. Texte en rouge du gros œuvre : aucun passage retenu. Convention de nommage reçue et lue. Préfixe `AI_` retiré après validation humaine. Poste d'essai : un autre poste, Revit 2026, tous les droits. Référence : RDC modélisé à la main et chronométré avant le premier essai complet. Cas de référence : `00 - WIP\Exemple plans` ; premier essai : bâtiment A, RDC, gros œuvre.
2. Décider du commit : `STATUS.md`, `Revit_Etude_Besoin.md`, `docs/decisions.md`, `docs/study/`, `docs/research/` et `docs/runs/2026-11-01-smoke-test/`. `/codex-workflow` demande une zone de travail propre.
3. Fixer une limite de dépense sur la clé OpenRouter (recommandé).
4. Terminer le contrôle `/memory` et `/status`.

## Prochaine action

**Reprise :** les six briques sont validées (D-009 à D-014). Vérification faite le 2026-11-02 avec Claude sur Chrome et Perplexity (6 requêtes lancées par l'utilisateur, coût réel 0,03796 $) : `docs/research/2026-11-02-verification-briques.md`. **Connexion écrite par nos soins, en reprenant le meilleur des deux dépôts (D-016) : aucun dépôt installé.** `mcp-servers-for-revit` écoute sur toutes les interfaces, port 8080, sans authentification trouvée. Revue globale validée (D-017), rapport final validé (D-018), cahier des charges validé (D-019). Dépôt envoyé sur GitHub (D-020), branche `etude/chatouf-revit`. **Lot 1 autorisé, correction 2 appliquée le 2026-11-04, livraison suspendue :** code non commité dans `src/lecture_plan/` et `tests/`, trace dans `docs/runs/2026-11-03-lot1-lecture-dxf/` (`verdict.md`, `revue.md`). 38 tests réussis. Sur le DXF réel : 147 voiles, 425,6 m d'axes, 3 joints, 943 doutes, rappel par faces de 93,6 % (mesure géométrique de `controle_residu.py`, pas une vérité de terrain). Verdict de Claude : accepté avec réserves (environ 30 m d'axes manquants, liste de doutes trop longue). Revue Codex `needs-attention` : 3 constats reproduits, sans effet mesurable sur le RDC actuel. Limite de deux corrections atteinte. Copie de Chatouf et installations : autorisation distincte. `AGENTS.md` reste ignoré par `.git/info/exclude`, origine à confirmer.

**Reprise du lot 1 :**

1. **Correction 3 (D-021) terminée et contrôlée par Claude :** 49 tests réussis ; sur le DXF réel 99 voiles, 443,2 m d'axes, 3 joints, 183 doutes, rappel par faces de 96,9 % ; les 3 constats de `revue.md` ne se reproduisent plus. Ces chiffres remplacent ceux du paragraphe précédent. Détail et réserves : `verdict.md`, passage 4.
2. **Revue finale refaite le 2026-11-04 : `needs-attention`, livraison suspendue.** Copie partielle d'une face : voile raccourci sans doute, confirmé par Claude, 2,9 m de faces au plus concernés sur le RDC. Publications simultanées : non reproduit, sans effet dans l'usage actuel. Détail : `revue.md`. **Corrections 4 et 4b (D-022) appliquées et contrôlées par Claude :** 64 tests réussis ; sur le DXF réel 96 voiles, 443,45 m d'axes, 3 joints, 177 doutes, rappel par faces de 96,9 %, aucun voile de moins de 30 cm. Ces chiffres remplacent ceux du point 1. Revue limitée faite : `needs-attention`, deux constats moyens sans effet sur la géométrie du RDC (`revue.md`). Livraison avec réserves décidée (D-023), seuil complété par le rappel (D-024). `--resume-last` est bloqué par le travail périmé ci-dessous : utiliser `--fresh`. Les travaux `task-mw1qyljh-nt7lw6` et `review-mw23694q-pbe5mx`, encore affichés en cours, sont périmés. Lancer les revues au premier plan quand la mémoire est basse : l'arrière-plan a été coupé deux fois.
3. **Liste remplie par Claude (D-025), contrôle géométrique et non humain :** 96 `exact`, 5 `manquant`, `bilan` à `continuer`, rappel de 95,0 %. Copie : `sorties/lot1-rdc-controle-claude/liste_verification_claude.csv` ; limites : `verdict.md`, passage 6.
4. **Lot 1 validé à titre provisoire et commité (D-026), commit `4435cec` envoyé sur GitHub.** En attente de l'utilisateur : regarder sur le plan les 4 murs à trois faces, `M0005`, les 7 voiles à ligne traversante et les deux courts murs hors façade ouest, pour rendre la validation définitive. Ouverture de `verification.dxf` dans AutoCAD non encore testée.
5. **Lot 2 autorisé (D-027), plan à valider :** `docs/runs/2026-11-04-lot2-gabarit/plan-et-liste.pdf`. Après validation, l'utilisateur fait les contrôles dans Revit 2026 sur le poste d'essai et renvoie les résultats ; Claude les compare à `docs/study/04-brique-5-moteur.md`. Modifications de suivi non commitées depuis `4435cec`.
6. **Lot 2 : résultats reçus le 2026-11-05 (Revit 2026.5), lot non conclu.** Dépouillement provisoire : `docs/runs/2026-11-04-lot2-gabarit/verdict.md`. Voiles, sols à 20 et 25 cm, noms des niveaux et paramètre confirmés. `EC_DALLE_BA_23` existe d'après l'utilisateur, contrairement à nos notes ; couches et épaisseur à relever, 23 cm à confirmer par l'architecte. Altitudes NGF affichées justes (`C2.png`), les 18 niveaux décalés de +48,80 m en modifiant leur paramètre *Élévation*. Aucune alerte (C4). Doublon sans alerte sur un mur (E2). `EC_DALLE_BA_23` : 1 couche ; `EC_DALLE_DAP_16+5+2` : 3 couches ; épaisseurs non relevées. **Lot 2 clos avec trois réserves (D-028) :** `docs/runs/2026-11-04-lot2-gabarit/rapport-lot2.pdf`. Commit `474e788` envoyé sur GitHub, sans `~$Lot2.xlsx`. 
7. **Lot 3 autorisé (D-029), démarré le 2026-11-05 :** `docs/runs/2026-11-05-lot3-connexion/plan.pdf`. HTTP direct de Chatouf vers l'add-in, sans serveur séparé ; copie de Chatouf reportée au lot 4. Installations autorisées : SDK .NET 10 et paquet `Nice3point.Revit.Api.RevitAPI` sur ce PC, add-in sur le poste d'essai. Paquet tiers utilisé sur ce PC, sur décision de l'utilisateur. À demander avant l'essai : présence de Chatouf sur le poste d'essai. Code non commité dans `src/revit_addin/` et `tests/revit_addin/` ; passage 1 à corriger (`verdict.md`, 47 tests sur 55). **Corrections 1, 2 et 3 (D-030) terminées et contrôlées par Claude (`verdict.md`, passage 4 : ACCEPTÉ)** : compilation .NET 8 et .NET 10 sans avertissement, 59 tests console sur 59, conformité avec le client MCP de Chatouf réussie. Revue finale `needs-attention` (2 constats), corrigée par la correction 3, puis revue limitée `approve` (`revue.md`). **Code commité et envoyé sur GitHub le 2026-11-06, sur demande de l'utilisateur ; prochaine étape : l'essai sur le poste Revit 2026.5** (README, section « Essai requis »). À confirmer dans Revit : réveil par `Idling` des demandes laissées au passage suivant. Après un `/clear` : `--fresh`. La sonde des refus est à refaire : script de la session dans le scratchpad, à recréer si absent. Revit 2026.5 passe à .NET 10 selon Autodesk : à tester. `PLI DE DALLE` absent : nos notes étaient trompeuses, sans effet sur l'essai. Ensuite : rapport PDF à valider, puis décision d'autoriser ou non le lot 3.

**Notes de l'utilisateur pour le rapport final (2026-11-02), après sa question sur un système semblable à Obsidian construit avec Replica :**

- Vérifier avec la DSI si Obsidian peut être installé sur le poste Eiffage ; à défaut, VS Code ou un autre éditeur de texte suffit pour modifier les règles.
- Besoin à noter : une interface propre à ses règles BIM. Pas de clone ni de construction pour l'instant : l'utilisateur suit la recommandation. À réexaminer après le cahier des charges. D-012 inchangée.

**À éclaircir :** un `AGENTS.md` non suivi est apparu à la racine le 2026-11-02 à 18:45, copie de `CLAUDE.md` avec une phrase différente (« Codex orchestre et vérifie »). Non créé par Claude, non modifié ; origine à confirmer par l'utilisateur.

**Mise en forme des PDF :** Edge headless à partir d'un HTML dans le scratchpad, puis contrôle de chaque page avec le moteur PDF de Windows. Les HTML sources restent dans le scratchpad temporaire : ils peuvent disparaître, mais les PDF, les `.md` et les scripts de `docs/study/03-brique-2-scripts/` sont conservés.
