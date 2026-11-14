# Verdict — lot 7A, tâche 2 : fiche validée (passage 1, 2026-11-14)

**À CORRIGER.** Le mécanisme de validation est bon ; trois défauts sur les voiles, dont un qui vient du brief de Claude.

## Déroulé

Premier lancement : Codex s'arrête sur une question (une limite proposée est un trait ouvert, une zone doit être fermée). Réponse de Claude, conforme à D-056 (`brief-2-suite.md`) : seules les polylignes fermées du calque `LIMITE_NIVEAU` font une zone ; ligne CSV `limite` refusée. Second lancement : `validation.py`, `test_validation.py`, sous-commandes dans `outil.py`, README.

## Contrôles de Claude

| Contrôle | Résultat |
|---|---|
| Tests | **114 sur 114** |
| Vraie fiche du RDC, décisions de travail écrites par Claude (`sorties/lot7-fiches/essai-validation/decisions.csv`, pas celles de l'utilisateur) | Fiche validée produite dans le dossier temporaire de la session : 81 voiles, 458,0 m ; lots `voiles-essai` 5, `voiles-reste` 76, `joints` 0, `cages` 0 |
| Sortie sous le dépôt | Refusée |
| Fichier en lecture seule, empreinte `.sha256` | Oui ; `verifier-fiche` code 0 |
| Même nom une seconde fois | Refusé, rien remplacé |
| Un octet modifié | `verifier-fiche` code 2 |
| Ligne `limite` | Refusée (tests) |

## Défauts

1. **Type choisi par classe, pas par épaisseur** (défaut du brief de Claude) : les 5 voiles de 0,16 m recevraient `EC_VOILE_BA_20`, donc une épaisseur fausse dans Revit. Un type de mur porte son épaisseur : il doit être choisi par épaisseur.
2. **Voiles de joint jamais classés `joint`** : le brouillon ne garde pas la paire de voiles parallèles qui a servi à tracer le joint (seulement `voiles_coupes` et `voiles_proches`), donc le lot `joints` est vide.
3. **Coupes aux joints fausses** : la trace est prolongée d'un bord à l'autre du bâtiment, si bien qu'elle coupe des voiles d'autres ailes, loin du joint (V0010 et V0028 sont coupés par J0001 et J0002) ; et un voile coupé par deux joints ne donne que deux morceaux au lieu de trois.

## Constat sans correction

Avec `classe_defaut;a_confirmer;interieur`, 56 voiles sont intérieurs et 25 extérieurs : des façades sans l'indice 20 + 3 + 11 deviennent intérieures. C'est à l'utilisateur de les classer en 7B ; c'est aussi le poste de temps le plus lourd de 7B (49 voiles « à confirmer »).

---

# Passage 2 — après la correction 1 (2026-11-14)

**À CORRIGER, question à l'utilisateur avant la correction 2 (dernière).**

| Contrôle | Résultat |
|---|---|
| Tests | **121 sur 121** |
| Type par épaisseur | Fait (tests) |
| Coupes multiples `a`, `b`, `c` | Fait (tests) |
| Vrai RDC : `voiles_joint` | **Vide pour les 3 joints** |
| Vrai RDC : cordes des joints | 31,2 m, 30,8 m (borne de 30 m atteinte) et 19,2 m ; un voile coupé par joint (V0010, V0028, V0039) |

## Cause : hypothèse fausse de Claude

La correction 1 de la tâche 1 (13 novembre) supposait qu'un joint apparaît comme **deux voiles de 20 cm séparés de quelques centimètres**. Le vrai plan ne contient aucune telle paire près des repères `JD`. En revanche :

- **V0011 mesure 15,54 m**, exactement la longueur des trois voiles de joint `EC_VOILE_BA_18` de la référence ; il est lu en 0,20 m, classé « à confirmer » ; les repères J0001 et J0002 sont tous deux à environ 1 m de lui.
- Aucun autre voile de 15,5 m n'est lu : **deux des trois voiles de joint de la référence (31 m) manquent à la lecture**, ce qui explique une grande part des 48 m manquants.

La géométrie d'un joint sur ces plans et la façon de le modéliser doivent être demandées à l'utilisateur avant toute nouvelle correction.

---

# Passage 3 — après la correction 2 (2026-11-14, reprise automatique à 13:41)

**À CORRIGER. Limite de deux corrections atteinte : décision demandée à l'utilisateur.**

| Contrôle | Résultat |
|---|---|
| Tests | **126 sur 127** : `test_joints_prudence` (lot 1) attend 2 joints, en trouve 1, parce que deux repères `JD` le long du même voile sont désormais réunis (D-057) : test à adapter, pas un défaut |
| Vrai RDC, voiles | 71 voiles, 458,0 m : inchangés |
| Vrai RDC, voiles de joint proposés | J0001 → V0010 (façade, 14,17 m) ; J0002 → V0028 (façade extérieure, 10,53 m) ; J0003 → V0040 (façade extérieure, 19,99 m). **V0011 (15,54 m), le vrai voile de joint, n'est retenu nulle part** |
| Vrai RDC, coupes | Façades V0006, V0027, V0019, V0038, V0039, V0061 coupées le long de traces qui suivent des façades : **coupes fausses** |
| J0001 et J0002 réunis | Non |

## Cause

La règle « le plus long voile à moins de 1,50 m du repère » choisit une façade : sur ce plan, le repère `JD` est posé près d'un angle où une façade et le voile de joint se rejoignent. Les identifiants de voiles calculés avant la fusion des baies, puis réaffectés, ajoutent un doute sur le rattachement. La proximité seule ne suffit pas à désigner le voile de joint de façon sûre.

## Proposition

Faire désigner les voiles de joint par l'utilisateur sur la fiche (un verdict `joint` sur la ligne du voile, quelques lignes seulement), les propositions automatiques n'étant qu'une aide ; la validation calcule alors la trace et les coupes à partir des voiles **confirmés**, pas de la proposition. Cela demande une troisième correction, au-delà de la limite du workflow, sur autorisation de l'utilisateur.

---

# Passage 4 — après la correction 3 (D-058, 2026-11-14)

**ACCEPTÉ.**

| Contrôle | Résultat |
|---|---|
| Tests | **131 sur 131** (dont `test_joints_prudence` adapté à D-057) |
| Vrai RDC, décisions de travail de Claude avec V0011 marqué `joint` (`decisions3.csv`) | Validation code 0, `verifier-fiche` code 0 |
| Lots | `voiles-essai` 5, `voiles-reste` 67, `joints` 1 (V0011), `cages` 0 |
| Joint | Un groupe (V0011), trace de 15,7 m sur son axe jusqu'aux deux façades qu'il rejoint ; **seules V0010 et V0028 sont coupées** (V0010a/b, V0028a/b), conforme à EF-3 |
| Repère J0003 | Doute ouvert « Repère JD sans voile de joint confirmé » : son voile n'est pas lu (limite de lecture connue), sans bloquer |

Première essai de validation de Claude refusé à cause d'une ligne d'en-tête recopiée dans le fichier de décisions de travail : erreur de Claude, refus correct de l'outil.

## Réserves

1. Deux voiles de joint sur trois et environ 48 m de voiles ne sont pas lus : la fiche ne permet pas encore d'ajouter un voile.
2. Classement des voiles « à confirmer » à faire par l'utilisateur en 7B (49 voiles) ; `classe_defaut` aide mais rend intérieures des façades sans isolant dessiné.

---

# Passage 5 — après la correction 4 (D-059, 2026-11-14)

**ACCEPTÉ.** 135 tests sur 135. Vrai RDC : la liste de la nouvelle analyse porte `empreinte_brouillon` ; validation code 0, `verifier-fiche` code 0, lots inchangés (5, 67, 1 joint ; coupes V0010a/b et V0028a/b) ; une liste d'une analyse précédente est refusée (« Empreinte du brouillon absente, dupliquée ou différente »). Revue limitée lancée.
