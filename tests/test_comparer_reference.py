"""Tâche 7 du lot 7A : mesure d'exactitude contre la référence (brief-7.md). Valeurs synthétiques."""
import json
from itertools import permutations
from pathlib import Path
import tempfile
import unittest

from comparer_reference import comparer, main


def mur(ident, a, b, epaisseur=.2, type_='EC_VOILE_BA_20', bas='RDC', haut='R+1', dbas=0.0, dhaut=0.0):
    return {'id': ident, 'categorie': 'murs', 'type': type_, 'niveau_bas': bas, 'decalage_bas_m': dbas,
            'niveau_haut': haut, 'decalage_haut_m': dhaut, 'hauteur_m': 2.7, 'epaisseur_m': epaisseur,
            'debut': {'x_m': a[0], 'y_m': a[1]}, 'fin': {'x_m': b[0], 'y_m': b[1]}, 'structurel': True}


def sol(ident, points, type_='EC_DALLE_BA_23', niveau='RDC', decalage=0.0, trous=()):
    def boucle(p):
        p = list(p)
        return [{'x_m': x, 'y_m': y} for x, y in p + [p[0]]]
    contour = [boucle(points)] + [boucle(t) for t in trous]
    return {'id': ident, 'categorie': 'sols', 'type': type_, 'niveau': niveau, 'decalage_m': decalage,
            'epaisseur_m': .23, 'surface_m2': aire(points) - sum(aire(t) for t in trous), 'boucles': contour}


def aire(points):
    p = list(points)
    return abs(sum(p[i][0] * p[(i + 1) % len(p)][1] - p[(i + 1) % len(p)][0] * p[i][1] for i in range(len(p)))) / 2


RECT = [(0, 0), (10, 0), (10, 8), (0, 8)]
REFERENCE = [mur(1, (0, 0), (20, 0)), mur(2, (20, 0), (20, 8)), sol(3, RECT)]


class ComparerReference(unittest.TestCase):
    def test_reference_contre_elle_meme(self):
        r = comparer(REFERENCE, REFERENCE)
        self.assertEqual(r['exactitude'], {'retrouves': 3, 'total': 3, 'taux': 1.0})
        self.assertEqual(r['inventes'], [])
        self.assertEqual(r['manquants'], [])

    def test_reference_contre_vide(self):
        r = comparer(REFERENCE, [])
        self.assertEqual(r['exactitude'], {'retrouves': 0, 'total': 3, 'taux': 0.0})
        self.assertEqual(r['inventes'], [])
        self.assertEqual(len(r['manquants']), 3)

    def test_mur_de_20_m_par_deux_murs_de_10_m(self):
        r = comparer([REFERENCE[0]], [mur(11, (0, 0), (10, 0)), mur(12, (10, 0), (20, 0))])
        self.assertEqual(r['exactitude']['retrouves'], 1)
        self.assertEqual(sorted(r['retrouves'][0]['essai']), [11, 12])
        self.assertEqual(r['inventes'], [])

    def test_deux_copies_superposees_restent_un_doublon_invente_meme_dans_la_fiche(self):
        ref = mur(1, (0, 0), (10, 0), type_='Voile test', bas='Bas test', haut='Haut test')
        fiche = {'voiles': [{'lot': 'voiles-essai', 'debut': [0, 0], 'fin': [10, 0], 'epaisseur': .2}]}
        for f in (None, fiche):
            r = comparer([ref], [dict(ref, id=11), dict(ref, id=12)], fiche=f)
            self.assertEqual(r['exactitude']['retrouves'], 1)
            self.assertEqual(r['retrouves'][0]['essai'], [11])
            self.assertEqual(r['doublons'], [12])
            self.assertEqual(r['inventes'], [12])
            self.assertEqual(r['dans_fiche'], [])

    def test_deux_moities_contigues_sans_doublon(self):
        ref = mur(1, (0, 0), (10, 0), type_='Voile test', bas='Bas test', haut='Haut test')
        r = comparer([ref], [dict(ref, id=11, fin={'x_m': 5, 'y_m': 0}),
                             dict(ref, id=12, debut={'x_m': 5, 'y_m': 0})])
        self.assertEqual(r['exactitude']['retrouves'], 1)
        self.assertEqual(r['retrouves'][0]['essai'], [11, 12])
        self.assertEqual(r['doublons'], [])
        self.assertEqual(r['inventes'], [])

    def test_copie_couverte_par_union_des_deux_moities(self):
        ref = mur(1, (0, 0), (10, 0), type_='Voile test', bas='Bas test', haut='Haut test')
        murs = [dict(ref, id=11, fin={'x_m': 5, 'y_m': 0}),
                dict(ref, id=12, debut={'x_m': 5, 'y_m': 0}), dict(ref, id=13)]
        for ordre in permutations(murs):
            with self.subTest(ordre=[m['id'] for m in ordre]):
                r = comparer([ref], ordre)
                self.assertEqual(r['exactitude'], {'retrouves': 1, 'total': 1, 'taux': 1.0})
                self.assertEqual(r['retrouves'][0]['essai'], [13])
                self.assertEqual(r['doublons'], [11, 12])
                self.assertEqual(r['inventes'], [11, 12])

    def test_mur_partiel_et_complet_independants_de_l_ordre(self):
        ref = mur(1, (0, 0), (10, 0))
        murs = [mur(11, (0, 0), (5, 0)), mur(12, (0, 0), (10, 0))]
        for ordre in permutations(murs):
            with self.subTest(ordre=[m['id'] for m in ordre]):
                r = comparer([ref], ordre)
                self.assertEqual(r['exactitude'], {'retrouves': 1, 'total': 1, 'taux': 1.0})
                self.assertEqual(r['retrouves'][0]['essai'], [12])
                self.assertEqual(r['doublons'], [11])
                self.assertEqual(r['inventes'], [11])

    def test_second_passage_retire_le_mur_central_independamment_de_l_ordre(self):
        ref = mur(1, (0, 0), (10, 0))
        murs = [mur(11, (2, 0), (8, 0)), mur(12, (0, 0), (5, 0)), mur(13, (5, 0), (10, 0))]
        for ordre in permutations(murs):
            with self.subTest(ordre=[m['id'] for m in ordre]):
                r = comparer([ref], ordre)
                self.assertEqual(r['exactitude'], {'retrouves': 1, 'total': 1, 'taux': 1.0})
                self.assertEqual(r['retrouves'][0]['essai'], [12, 13])
                self.assertEqual(r['doublons'], [11])
                self.assertEqual(r['inventes'], [11])

    def test_mur_debordant_ignore_avec_et_sans_fiche(self):
        ref = mur(1, (0, 0), (10, 0))
        murs = [mur(11, (0, 0), (10, 0)), mur(12, (0, 0), (20, 0))]
        fiche = {'niveaux': {'bas': 'RDC', 'haut': 'R+1'},
                 'voiles': [{'lot': 'voiles-essai', 'debut': [0, 0], 'fin': [20, 0], 'epaisseur': .2}]}
        for ordre in permutations(murs):
            for f in (None, fiche):
                with self.subTest(ordre=[m['id'] for m in ordre], fiche=f is not None):
                    r = comparer([ref], ordre, fiche=f)
                    self.assertEqual(r['exactitude'], {'retrouves': 1, 'total': 1, 'taux': 1.0})
                    self.assertEqual(r['retrouves'][0]['essai'], [11])
                    self.assertEqual(r['retrouves'][0]['forme'], 'meme_forme')
                    self.assertEqual(r['doublons'], [])
                    self.assertEqual(r['inventes'], [12] if f is None else [])
                    self.assertEqual(r['dans_fiche'], [] if f is None else [12])

    def test_mur_long_seul_ne_retrouve_pas_les_references_comportement_inchange(self):
        # Comportement inchangé : le mur long n'est pas découpé entre les références.
        r1 = mur(1, (0, 0), (10, 0))
        r2 = mur(2, (10, 0), (20, 0))
        for refs in ([r1], [r1, r2], [r2, r1]):
            with self.subTest(references=[r['id'] for r in refs]):
                r = comparer(refs, [mur(12, (0, 0), (20, 0))])
                self.assertEqual(r['exactitude'], {'retrouves': 0, 'total': len(refs), 'taux': 0.0})
                self.assertEqual(r['retrouves'], [])
                self.assertEqual(r['doublons'], [])
                self.assertEqual(r['inventes'], [12])

    def test_deux_murs_ignore_le_mur_debordant(self):
        ref = mur(1, (0, 0), (10, 0), epaisseur=.18)
        murs = [mur(11, (0, -.065), (10, -.065), epaisseur=.05),
                mur(12, (0, -.065), (20, -.065), epaisseur=.05),
                mur(13, (0, .065), (10, .065), epaisseur=.05)]
        fiche = {'niveaux': {'bas': 'RDC', 'haut': 'R+1'},
                 'voiles': [{'lot': 'voiles-essai', 'debut': [0, -.065], 'fin': [20, -.065], 'epaisseur': .05}]}
        for ordre in permutations(murs):
            for f in (None, fiche):
                with self.subTest(ordre=[m['id'] for m in ordre], fiche=f is not None):
                    r = comparer([ref], ordre, fiche=f)
                    self.assertEqual(r['exactitude'], {'retrouves': 1, 'total': 1, 'taux': 1.0})
                    self.assertEqual(r['retrouves'][0]['essai'], [11, 13])
                    self.assertEqual(r['retrouves'][0]['forme'], 'deux_murs')
                    self.assertEqual(r['doublons'], [])
                    self.assertEqual(r['inventes'], [12] if f is None else [])
                    self.assertEqual(r['dans_fiche'], [] if f is None else [12])

    def test_mur_decale_de_1_1_cm(self):
        r = comparer([REFERENCE[0]], [mur(11, (0, .011), (20, .011))])
        self.assertEqual(r['exactitude']['retrouves'], 0)
        self.assertEqual(r['inventes'], [11])
        self.assertIn('distance_laterale_m', r['manquants'][0]['ecart_proche'])

    def test_mur_decale_de_9_mm_retrouve(self):
        self.assertEqual(comparer([REFERENCE[0]], [mur(11, (0, .009), (20, .009))])['exactitude']['retrouves'], 1)

    def test_mur_retourne(self):
        self.assertEqual(comparer([REFERENCE[0]], [mur(11, (20, 0), (0, 0))])['exactitude']['retrouves'], 1)

    def test_couverture_de_98_pour_cent(self):
        r = comparer([REFERENCE[0]], [mur(11, (0, 0), (9.8, 0)), mur(12, (10.2, 0), (20, 0))])
        self.assertEqual(r['exactitude']['retrouves'], 0)
        self.assertLess(r['manquants'][0]['ecart_proche']['couverture'], .99)

    def test_extremite_trop_longue(self):
        self.assertEqual(comparer([REFERENCE[0]], [mur(11, (0, 0), (20.02, 0))])['exactitude']['retrouves'], 0)

    def test_niveau_decalage_et_epaisseur(self):
        for essai in (mur(11, (0, 0), (20, 0), haut='R+2'), mur(11, (0, 0), (20, 0), dbas=.02),
                      mur(11, (0, 0), (20, 0), epaisseur=.18)):
            self.assertEqual(comparer([REFERENCE[0]], [essai])['exactitude']['retrouves'], 0)

    def test_type_ai_equivalent_et_ecart_de_type_signale(self):
        r = comparer([REFERENCE[0]], [mur(11, (0, 0), (20, 0), type_='AI_EC_VOILE_BA_20')])
        self.assertEqual((r['exactitude']['retrouves'], r['ecarts_regles']), (1, []))
        r = comparer([REFERENCE[0]], [mur(11, (0, 0), (20, 0), type_='EC_VOILE_BA_20_BIS')])
        self.assertEqual(r['exactitude']['retrouves'], 1)
        self.assertEqual(r['ecarts_regles'][0]['champ'], 'type')
        s = comparer([REFERENCE[2]], [sol(13, RECT, type_='AI_EC_DALLE_BA_23')])
        self.assertEqual(s['exactitude']['retrouves'], 1)

    def test_joint_par_deux_murs(self):
        joint = mur(5, (0, 0), (10, 0), epaisseur=.18)
        essai = [mur(15, (0, -.065), (10, -.065), epaisseur=.05), mur(16, (0, .065), (10, .065), epaisseur=.05)]
        r = comparer([joint], essai)
        self.assertEqual(r['exactitude']['retrouves'], 1)
        self.assertEqual(r['retrouves'][0]['forme'], 'deux_murs')
        self.assertEqual(sorted(r['retrouves'][0]['essai']), [15, 16])
        r = comparer([joint], [mur(15, (0, -.08), (10, -.08), epaisseur=.05), mur(16, (0, .065), (10, .065), epaisseur=.05)])
        self.assertEqual(r['exactitude']['retrouves'], 0)

    def test_sol_a_un_demi_pour_cent(self):
        proche = [(0, 0), (10, 0), (10, 8.004), (0, 8.004)]
        self.assertEqual(comparer([REFERENCE[2]], [sol(13, proche)])['exactitude']['retrouves'], 1)

    def test_sol_decale_de_2_cm(self):
        decale = [(x + .02, y) for x, y in RECT]
        r = comparer([REFERENCE[2]], [sol(13, decale)])
        self.assertEqual(r['exactitude']['retrouves'], 0)
        self.assertGreater(r['manquants'][0]['ecart_proche']['distance_max_m'], .01)

    def test_sol_niveau_decalage_et_tremie(self):
        self.assertEqual(comparer([REFERENCE[2]], [sol(13, RECT, decalage=-.3)])['exactitude']['retrouves'], 0)
        self.assertEqual(comparer([REFERENCE[2]], [sol(13, RECT, niveau='R+1')])['exactitude']['retrouves'], 0)
        avec_trou = sol(13, RECT, trous=[[(4, 4), (6, 4), (6, 6), (4, 6)]])
        self.assertEqual(comparer([REFERENCE[2]], [avec_trou])['exactitude']['retrouves'], 0)
        self.assertEqual(comparer([avec_trou], [avec_trou])['exactitude']['retrouves'], 1)

    def test_exclusion_des_petits_sols(self):
        petit = sol(30, [(0, 0), (2, 0), (2, 2), (0, 2)], niveau='R+1')
        grand = sol(31, RECT, niveau='R+1')
        r = comparer([petit, grand, REFERENCE[0]], [], exclusions=[('R+1', 10.0)])
        self.assertEqual(r['exactitude']['total'], 2)
        self.assertEqual([e['id'] for e in r['exclus']], [30])
        self.assertIn('R+1', r['exclus'][0]['motif'])

    def test_mur_sans_contrainte_haute_compare_sa_hauteur(self):
        libre = dict(mur(1, (0, 0), (20, 0)), niveau_haut=None, hauteur_m=2.5)
        self.assertEqual(comparer([libre], [dict(libre, id=11)])['exactitude']['retrouves'], 1)
        self.assertEqual(comparer([libre], [dict(libre, id=11, hauteur_m=2.52)])['exactitude']['retrouves'], 0)

    def test_sol_exclu_reproduit_n_est_pas_invente(self):
        balcon = sol(30, [(0, 0), (2, 0), (2, 2), (0, 2)], niveau='R+1')
        r = comparer([balcon], [dict(balcon, id=31)], exclusions=[('R+1', 10.0)])
        self.assertEqual((r['exactitude']['total'], r['inventes'], r['exclus'][0]['essai']), (0, [], [31]))

    def test_inventes_avec_et_sans_fiche(self):
        essai = [mur(11, (0, 0), (20, 0)), mur(12, (0, 5), (6, 5)), sol(13, [(0, 0), (3, 0), (3, 3), (0, 3)])]
        r = comparer([REFERENCE[0]], essai)
        self.assertEqual(r['inventes'], [12, 13])
        fiche = {'niveaux': {'bas': 'RDC', 'haut': 'R+1'},
                 'voiles': [{'id': 'v1', 'debut': [6, 5], 'fin': [0, 5], 'epaisseur': .2, 'lot': 'voiles-reste'}],
                 'sols': [{'lot': 'sols-rdc', 'niveau': 'RDC', 'type': 'EC_DALLE_BA_23', 'decalage_m': 0}]}
        r = comparer([REFERENCE[0]], essai, fiche=fiche)
        self.assertEqual(r['inventes'], [])
        self.assertEqual(sorted(r['dans_fiche']), [12, 13])

    def test_references_illisibles_comptees_et_essais_illisibles_non_inventes(self):
        illisible = {'id': 40, 'categorie': 'murs', 'illisible': True, 'motif': 'Mur courbe.'}
        r = comparer(REFERENCE + [illisible], REFERENCE + [illisible])
        self.assertEqual(r['exactitude'], {'retrouves': 3, 'total': 4, 'taux': .75})
        self.assertEqual(r['manquants'], [])
        self.assertEqual(r['inventes'], [])
        self.assertEqual([e['id'] for e in r['illisibles']['reference']], [40])

    def test_103_references_illisibles_sur_104(self):
        lisible = mur(1, (0, 0), (10, 0), type_='Voile test', bas='Bas test', haut='Haut test')
        illisibles = [{'id': i, 'categorie': 'murs', 'illisible': True, 'motif': 'Mur courbe.'} for i in range(2, 105)]
        r = comparer([lisible] + illisibles, [dict(lisible, id=201)])
        self.assertEqual(r['exactitude'], {'retrouves': 1, 'total': 104, 'taux': round(1 / 104, 4)})
        self.assertEqual(len(r['illisibles']['reference']), 103)
        self.assertEqual(r['manquants'], [])
        self.assertIn('dénominateur', r['note_illisibles'])

    def test_ligne_de_commande_et_pages(self):
        with tempfile.TemporaryDirectory() as dossier:
            d = Path(dossier)
            (d / 'ref.json').write_text(json.dumps({'total': 3, 'suivant': None, 'elements': REFERENCE}), encoding='utf-8')
            (d / 'essai.json').write_text(json.dumps([{'total': 3, 'suivant': 2, 'elements': REFERENCE[:2]},
                                                      {'total': 3, 'suivant': None, 'elements': REFERENCE[2:]}]), encoding='utf-8')
            code = main([str(d / 'ref.json'), str(d / 'essai.json'), '--exclure-petits-sols', 'R+1', '10',
                         '--sortie', str(d / 'rapport.json')])
            self.assertEqual(code, 0)
            rapport = json.loads((d / 'rapport.json').read_text(encoding='utf-8'))
            self.assertEqual(rapport['exactitude']['taux'], 1.0)
            self.assertEqual(rapport['parametres']['exclusions'], [{'niveau': 'R+1', 'surface_max_m2': 10.0}])
            (d / 'incomplet.json').write_text(json.dumps({'total': 3, 'suivant': 2, 'elements': REFERENCE[:2]}), encoding='utf-8')
            with self.assertRaises(SystemExit):
                main([str(d / 'ref.json'), str(d / 'incomplet.json'), '--sortie', str(d / 'r2.json')])


if __name__ == '__main__':
    unittest.main()
