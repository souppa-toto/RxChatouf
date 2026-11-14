# Revue finale Codex — tâche 1 reprise (2026-11-13)

# Codex Adversarial Review

Target: working tree diff
Verdict: needs-attention

Ne pas livrer : fusion possible malgré un joint signalé, classement excessif des voiles de cage et limites de niveau omises. Constats statiques ; Python et tests non exécutés, conformément aux briefs.

Findings:
- [high] Un joint sans trace ne bloque jamais la fusion (src/lecture_plan/sols.py:60-63)
  Le garde-fou utilise voiles_coupes lorsque trace est absente, mais enrichir_joints laisse précisément cette liste vide dans ce cas. Avec deux axes (0,0)–(3,0) et (5,0)–(8,0), et un texte JD en (4,0), aucune trace n'est déduite et la fusion comble néanmoins l'intervalle signalé comme joint. Le test actuel fournit directement une trace et manque ce chemin réel.
  Recommendation: Refuser la fusion lorsqu'un repère JD non résolu se situe dans l'intervalle candidat. Ajouter un test passant par enrichir_joints puis fusionner_baies, sans trace préconstruite.
- [medium] Une cage reclasse un voile entier qui ne la borde que partiellement (src/lecture_plan/outil.py:1195-1197)
  anneaux_voiles découpe les axes aux intersections, mais conserve seulement les identifiants des voiles entiers dans voiles_bord. Ici, une cage de 3 m adossée à une façade continue de 20 m reclasse les 20 m en cage, y compris les 17 m hors cage. La fiche et le CSV perdent ainsi le classement extérieur de cette façade. Les tests utilisent des anneaux dont les voiles s'arrêtent aux coins.
  Recommendation: Conserver les portions effectivement utilisées par chaque cage et leur rôle extérieur éventuel, au lieu d'écraser le classement du voile entier. Tester une cage adossée à une façade prolongée.
- [medium] L'exclusion par handle masque des limites de niveau valides (src/lecture_plan/sols.py:341-343)
  Le filtre exclut tous les segments d'une entité dès que son handle participe à un voile. Une LWPOLYLINE contenant une face de voile puis un segment reliant deux voiles perd donc ce second segment comme candidat de limite, même près d'une cote signée. Le problème concerne aussi les occurrences de blocs partageant les handles de leur définition. Le lecteur conserve pourtant segment et insertions pour distinguer ces sources.
  Recommendation: Exclure les sources effectivement utilisées via le triplet handle, insertions, segment et, si nécessaire, leur portion géométrique. Ajouter un test avec une polyligne mêlant face de voile et limite.

Next steps:
- Corriger ces trois chemins, ajouter les tests ciblés et faire exécuter la suite ainsi que l'analyse du DXF réel.

## Lecture de Claude

Les trois constats sont exacts à la lecture du code. Sur le vrai RDC, les 3 joints ont une trace, donc le constat 1 n'a pas d'effet aujourd'hui ; il en aurait sur un autre plan. Le constat 2 touche la généralité (cage adossée à une façade). Le constat 3 peut masquer une limite proposée. Livraison suspendue, décision demandée à l'utilisateur (une correction reste admise).

---

# Revue limitée après la correction 2 (2026-11-14, 01:56, programmée)

Verdict: approve

Les trois constats sont corrigés dans le code et couverts par des tests ciblés. Aucune régression substantielle identifiée dans ce périmètre. Revue statique du diff et des nouveaux fichiers ; tests non exécutés pendant cette revue.

No material findings.
