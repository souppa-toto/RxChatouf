"""Tâche 7 du lot 7A : mesure d'exactitude contre la référence (brief-7.md). Valeurs synthétiques."""
import json
import math
from copy import deepcopy
from itertools import permutations
from pathlib import Path
import tempfile
import unittest

from comparer_reference import comparer, main, translater
from comparer_reference import affiner_calage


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


def essai_rigide(elements, angle=-.55, dx=34.34, dy=144.84):
    """Construction indépendante du transformateur testé."""
    resultat = deepcopy(elements)
    for e in resultat:
        points = [e['debut'], e['fin']] if e['categorie'] == 'murs' else [p for b in e['boucles'] for p in b]
        for p in points:
            x, y = p['x_m'], p['y_m']
            theta = math.radians(angle)
            p['x_m'] = x * math.cos(theta) - y * math.sin(theta) + dx
            p['y_m'] = x * math.sin(theta) + y * math.cos(theta) + dy
    return resultat


class ComparerReference(unittest.TestCase):
    def test_calage_robuste_un_mur_deplace_de_10_cm(self):
        refs = [mur(i, (i * 7, i * 9), (i * 7 + i + 2, i * 9)) for i in range(1, 6)]
        refs.append(mur(6, (50, 0), (50, 8)))
        locaux = deepcopy(refs)
        for k in ('debut', 'fin'):
            locaux[4][k]['y_m'] += .1
        essai = essai_rigide(locaux, angle=0, dx=34, dy=145)
        r = comparer(refs, essai, calage='auto')
        c = r['parametres']['calage']
        self.assertEqual(c['etat'], 'appliqué')
        self.assertLess(math.hypot(c['dx'] - 34, c['dy'] - 145), .001)
        self.assertAlmostEqual(c['angle_deg'], 0, places=6)
        self.assertEqual(c['murs_concordants'], 5)
        self.assertEqual(r['exactitude']['retrouves'], 5)
        self.assertEqual([m['reference'] for m in r['manquants']], [5])
        self.assertEqual(r['inventes'], [5])
        self.assertAlmostEqual(r['manquants'][0]['ecart_proche']['distance_laterale_m'], .1)

    def test_calage_robuste_un_mur_deplace_rotation_et_raccords(self):
        refs = [mur(i, (i * 7, i * 9), (i * 7 + i + 2, i * 9)) for i in range(1, 6)]
        refs.append(mur(6, (50, 0), (50, 8)))
        for raccord in (-.1, .1):
            with self.subTest(raccord=raccord):
                locaux = deepcopy(refs)
                for i, e in enumerate(locaux):
                    # Raccord asymétrique : raccourcissement ou prolongement axial.
                    coord = 'x_m' if i < 5 else 'y_m'
                    e['debut'][coord] -= raccord
                for k in ('debut', 'fin'):
                    locaux[4][k]['y_m'] += .1
                essai = essai_rigide(locaux, angle=-.55, dx=34, dy=145)
                r = comparer(refs, essai, calage='auto')
                c = r['parametres']['calage']
                self.assertEqual(c['etat'], 'appliqué')
                self.assertLess(math.hypot(c['dx'] - 34, c['dy'] - 145), .001)
                self.assertAlmostEqual(c['angle_deg'], -.55, places=6)
                self.assertEqual(c['murs_concordants'], 5)
                # Les raccords restent soumis aux règles finales, plus strictes.
                attendu = comparer(essai_rigide(refs, angle=-.55, dx=34, dy=145), essai)
                for champ in ('exactitude', 'retrouves', 'inventes'):
                    self.assertEqual(r[champ], attendu[champ])
                self.assertEqual([m['reference'] for m in r['manquants']],
                                 [m['reference'] for m in attendu['manquants']])
                deplace = next(m for m in r['manquants'] if m['reference'] == 5)
                self.assertAlmostEqual(deplace['ecart_proche']['distance_laterale_m'], .1)

    def test_calage_robuste_deux_murs_deplaces_sur_dix(self):
        refs = [mur(i, (i * 7, i * i * 3), (i * 7 + 5, i * i * 3)) for i in range(1, 9)]
        refs.extend([mur(9, (90, 2), (90, 8)), mur(10, (100, 20), (100, 28))])
        locaux = deepcopy(refs)
        for i, ecart in ((0, .05), (7, .15)):
            for k in ('debut', 'fin'):
                locaux[i][k]['y_m'] += ecart
        for angle in (0, -.55):
            with self.subTest(angle=angle):
                essai = essai_rigide(locaux, angle=angle, dx=34, dy=145)
                r = comparer(refs, essai, calage='auto')
                c = r['parametres']['calage']
                self.assertEqual(c['etat'], 'appliqué')
                self.assertLess(math.hypot(c['dx'] - 34, c['dy'] - 145), .001)
                self.assertAlmostEqual(c['angle_deg'], angle, places=6)
                self.assertEqual(c['murs_concordants'], 8)
                self.assertEqual(r['exactitude']['retrouves'], 8)
                self.assertEqual([m['reference'] for m in r['manquants']], [1, 8])
                self.assertEqual(r['inventes'], [1, 8])
                self.assertEqual([m['ecart_proche']['distance_laterale_m'] for m in r['manquants']],
                                 [.05, .15])

    def test_affinage_robuste_ecarte_un_angle_aberrant_sur_mur_court(self):
        refs = [mur(i, (i * 3, i * 3), (i * 3 + 2, i * 3)) for i in range(1, 6)]
        refs.append(mur(6, (20, 0), (20, 2)))
        locaux = deepcopy(refs)
        theta = math.radians(.16)
        locaux[4]['fin']['x_m'] = 15 + 2 * math.cos(theta)
        locaux[4]['fin']['y_m'] = 15 + 2 * math.sin(theta)
        essai = essai_rigide(locaux, angle=0, dx=34, dy=145)
        # Résidu latéral inférieur à 3 cm : seul le rejet angulaire protège le calage.
        dx, dy, angle = affiner_calage(refs, essai, 34, 145, 0)
        self.assertLess(math.hypot(dx - 34, dy - 145), .001)
        self.assertAlmostEqual(angle, 0, places=6)

    def test_affinage_robuste_revient_au_vote_si_paires_insuffisantes(self):
        refs = [mur(1, (0, 0), (2, 0)), mur(2, (5, 5), (7, 5)),
                mur(3, (10, 0), (10, 2))]
        locaux = deepcopy(refs)
        for i, ecart in ((0, -.1), (1, .1)):
            for k in ('debut', 'fin'):
                locaux[i][k]['y_m'] += ecart
        essai = essai_rigide(locaux, angle=0, dx=34, dy=145)
        vote = (34.02, 145, 0)
        self.assertEqual(affiner_calage(refs, essai, *vote), vote)

    def test_affinage_robuste_revient_au_vote_si_normales_paralleles(self):
        refs = [mur(i, (i * 3, i * 3), (i * 3 + 2, i * 3)) for i in range(1, 4)]
        refs.extend([mur(4, (15, 0), (15, 2)), mur(5, (20, 0), (20, 2))])
        locaux = deepcopy(refs)
        for i, ecart in ((3, -.1), (4, .1)):
            for k in ('debut', 'fin'):
                locaux[i][k]['x_m'] += ecart
        essai = essai_rigide(locaux, angle=0, dx=34, dy=145)
        vote = (34, 145.02, 0)
        self.assertEqual(affiner_calage(refs, essai, *vote), vote)

    def test_calage_rigide_auto_et_manuel(self):
        essai = essai_rigide(REFERENCE)
        # Sens des extrémités indifférent : directions modulo 180°.
        essai[1]['debut'], essai[1]['fin'] = essai[1]['fin'], essai[1]['debut']
        for mode in ('auto', '34.34,144.84,-0.55'):
            with self.subTest(mode=mode):
                r = comparer(REFERENCE, essai, calage=mode)
                self.assertEqual(r['exactitude']['taux'], 1)
                c = r['parametres']['calage']
                self.assertEqual(c['etat'], 'appliqué')
                self.assertAlmostEqual(c['angle_deg'], -.55, places=6)
                self.assertAlmostEqual(c['dx'], 34.34, places=6)
                self.assertAlmostEqual(c['dy'], 144.84, places=6)

    def test_calage_rigide_raccords_sans_assouplir_comparaison(self):
        for raccord in (-.1, .1):
            with self.subTest(raccord=raccord):
                raccordes = deepcopy(REFERENCE)
                # Raccords asymétriques : le centre des segments est déplacé.
                raccordes[0]['debut']['x_m'] -= raccord
                raccordes[1]['fin']['y_m'] += raccord
                essai = essai_rigide(raccordes)
                r = comparer(REFERENCE, essai, calage='auto')
                c = r['parametres']['calage']
                self.assertEqual(c['etat'], 'appliqué')
                self.assertEqual(c['murs_concordants'], 2)
                self.assertAlmostEqual(c['dx'], 34.34, places=6)
                self.assertAlmostEqual(c['dy'], 144.84, places=6)
                self.assertAlmostEqual(c['angle_deg'], -.55, places=6)
                # Même verdict qu'une comparaison déjà dans le bon repère.
                attendu = comparer(essai_rigide(REFERENCE), essai)
                for champ in ('exactitude', 'retrouves', 'inventes', 'excedents'):
                    self.assertEqual(r[champ], attendu[champ])
                if raccord < 0:
                    self.assertEqual([m['reference'] for m in r['manquants']], [1, 2])
                    self.assertEqual(r['exactitude']['retrouves'], 1)  # le sol seulement
                else:
                    # D-073 : un mur prolongé couvre la référence (voile_continu) ; le surplus est un excédent.
                    self.assertEqual(r['manquants'], [])
                    self.assertEqual(r['exactitude']['retrouves'], 3)
                    self.assertEqual([t['forme'] for t in r['retrouves'] if t['categorie'] == 'murs'],
                                     ['voile_continu'] * 2)
                    self.assertEqual([x['excedent_m'] for x in r['excedents']], [.1, .1])

    def test_calage_rotation_bornee(self):
        essai = essai_rigide(REFERENCE, angle=7)
        r = comparer(REFERENCE, essai, calage='auto')
        c = r['parametres']['calage']
        self.assertEqual((c['etat'], c['dx'], c['dy'], c['angle_deg']), ('refusé', 0, 0, 0))
        self.assertIn('borne', c['raison'])
        self.assertEqual(comparer(REFERENCE, essai, calage='auto', rotation_max_calage_deg=8)['exactitude']['taux'], 1)
        self.assertEqual(comparer(REFERENCE, essai, calage='34.34,144.84,7')['exactitude']['taux'], 1)

    def test_calage_rigide_cli(self):
        with tempfile.TemporaryDirectory() as dossier:
            d = Path(dossier)
            (d / 'ref.json').write_text(json.dumps(REFERENCE), encoding='utf-8')
            (d / 'essai.json').write_text(json.dumps(essai_rigide(REFERENCE)), encoding='utf-8')
            for options in ([], ['--calage=34.34,144.84,-0.55']):
                self.assertEqual(main([str(d / 'ref.json'), str(d / 'essai.json'),
                                       '--sortie', str(d / 'rapport.json')] + options), 0)
                rapport = json.loads((d / 'rapport.json').read_text(encoding='utf-8'))
                self.assertEqual(rapport['exactitude']['taux'], 1)
                self.assertAlmostEqual(rapport['parametres']['calage']['angle_deg'], -.55)

    def test_calage_translation_modes(self):
        essai = translater(REFERENCE, 34.45, 145.07)
        for mode, taux in [('auto', 1), ('aucun', 0), ('34.45,145.07', 1)]:
            with self.subTest(mode=mode):
                r = comparer(REFERENCE, essai, calage=mode)
                self.assertEqual(r['exactitude']['taux'], taux)
                if taux:
                    self.assertAlmostEqual(r['parametres']['calage']['dx'], 34.45)
                    self.assertAlmostEqual(r['parametres']['calage']['dy'], 145.07)
        self.assertEqual(REFERENCE[0]['debut']['x_m'], 0)

    def test_calage_refuse(self):
        essai = [mur(10, (30, 40), (32, 43)), mur(11, (50, 60), (54, 67))]
        r = comparer(REFERENCE, essai, calage='auto')
        c = r['parametres']['calage']
        self.assertEqual((c['etat'], c['dx'], c['dy']), ('refusé', 0, 0))
        self.assertIn('raison', c)
        self.assertEqual(r['exactitude'], comparer(REFERENCE, essai)['exactitude'])

    def test_calage_nul(self):
        ancien = comparer(REFERENCE, REFERENCE)
        nouveau = comparer(REFERENCE, REFERENCE, calage='auto')
        self.assertEqual(nouveau['parametres']['calage']['etat'], 'appliqué')
        ancien.pop('parametres')
        nouveau.pop('parametres')
        self.assertEqual(ancien, nouveau)

    def test_calage_preserve_erreur_locale_et_fiche(self):
        refs = [mur(i, (i * 7, i * 9), (i * 7 + i + 2, i * 9)) for i in range(1, 6)]
        essai = translater(refs, 34.45, 145.07)
        essai[-1:] = translater(essai[-1:], 0, .5)
        r = comparer(refs, essai, calage='auto')
        self.assertEqual(r['exactitude']['retrouves'], 4)
        self.assertEqual(r['inventes'], [5])
        self.assertEqual(r['manquants'][0]['reference'], 5)
        fiche = {'voiles': [{'debut': essai[-1]['debut'], 'fin': essai[-1]['fin'],
                             'epaisseur': .2, 'lot': 'test'}]}
        self.assertEqual(comparer(refs, essai, fiche=fiche, calage='auto')['dans_fiche'], [5])

    def test_calage_parametres_invalides(self):
        for mode in ('1', 'nan,0', '1,2,3,4', '1,2,nan', 'inconnu'):
            with self.assertRaises(ValueError):
                comparer(REFERENCE, REFERENCE, calage=mode)
        for seuil in (0, 1.1, float('nan')):
            with self.assertRaises(ValueError):
                comparer(REFERENCE, REFERENCE, part_min_calage=seuil)
        for borne in (0, 90, float('nan')):
            with self.assertRaises(ValueError):
                comparer(REFERENCE, REFERENCE, rotation_max_calage_deg=borne)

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

    def test_mur_long_seul_retrouve_les_references_decoupees(self):
        # D-073 (change le résultat de D-067) : le mur long retrouve chaque référence en voile_continu ;
        # la longueur qu'aucune référence ne couvre devient un excédent.
        r1 = mur(1, (0, 0), (10, 0))
        r2 = mur(2, (10, 0), (20, 0))
        for refs in ([r1], [r1, r2], [r2, r1]):
            with self.subTest(references=[r['id'] for r in refs]):
                r = comparer(refs, [mur(12, (0, 0), (20, 0))])
                self.assertEqual(r['exactitude'], {'retrouves': len(refs), 'total': len(refs), 'taux': 1.0})
                self.assertEqual([t['forme'] for t in r['retrouves']], ['voile_continu'] * len(refs))
                self.assertEqual(r['doublons'], [])
                self.assertEqual(r['inventes'], [])
                attendu = [] if len(refs) == 2 else [{'essai': 12, 'longueur_m': 20.0, 'excedent_m': 10.0}]
                self.assertEqual(r['excedents'], attendu)

    def test_voile_continu_trois_murs_bout_a_bout(self):
        refs = [mur(i, (4 * (i - 1), 0), (4 * i, 0)) for i in (1, 2, 3)]
        r = comparer(refs, [mur(11, (0, 0), (12, 0))])
        self.assertEqual(r['exactitude'], {'retrouves': 3, 'total': 3, 'taux': 1.0})
        self.assertEqual([(t['essai'], t['forme']) for t in r['retrouves']], [([11], 'voile_continu')] * 3)
        self.assertEqual((r['inventes'], r['doublons'], r['excedents']), ([], [], []))

    def test_voile_continu_a_travers_une_baie(self):
        refs = [mur(1, (0, 0), (4, 0)), mur(2, (4, 0), (8, 0)), mur(3, (9.5, 0), (13.5, 0))]
        r = comparer(refs, [mur(11, (0, 0), (13.5, 0))])
        self.assertEqual(r['exactitude'], {'retrouves': 3, 'total': 3, 'taux': 1.0})
        self.assertEqual((r['inventes'], r['doublons']), ([], []))
        self.assertEqual(r['excedents'], [{'essai': 11, 'longueur_m': 13.5, 'excedent_m': 1.5}])

    def test_voile_continu_refus_gardes(self):
        refs = [mur(i, (4 * (i - 1), 0), (4 * i, 0)) for i in (1, 2, 3)]
        for essai in (mur(11, (0, .02), (12, .02)), mur(11, (0, 0), (12, 0), epaisseur=.18),
                      mur(11, (0, 0), (12, 0), dhaut=-.1)):
            with self.subTest(essai=essai):
                r = comparer(refs, [essai])
                self.assertEqual(r['exactitude']['retrouves'], 0)
                self.assertEqual((r['inventes'], r['excedents']), ([11], []))

    def test_voile_continu_couverture_de_90_pour_cent(self):
        r = comparer([mur(1, (0, 0), (10, 0))], [mur(11, (-5, 0), (9, 0))])
        self.assertEqual(r['exactitude']['retrouves'], 0)
        self.assertEqual((r['inventes'], r['excedents']), ([11], []))

    def test_voile_continu_apres_meme_forme(self):
        refs = [mur(1, (0, 0), (10, 0)), mur(2, (10, 0), (20, 0))]
        murs = [mur(11, (0, 0), (10, 0)), mur(12, (0, 0), (20, 0))]
        for ordre in permutations(murs):
            with self.subTest(ordre=[m['id'] for m in ordre]):
                r = comparer(refs, ordre)
                self.assertEqual([(t['reference'], t['essai'], t['forme']) for t in r['retrouves']],
                                 [(1, [11], 'meme_forme'), (2, [12], 'voile_continu')])
                # 11 reste utilisé, mais sa longueur est entièrement couverte par 12.
                self.assertEqual((r['inventes'], r['doublons'], r['excedents']), ([], [11], []))
                self.assertEqual(r['exactitude']['taux'], 1.0)

    def test_murs_utilises_recouvrement_partiel_sans_doublon(self):
        refs = [mur(1, (0, 0), (10, 0)), mur(2, (5, 0), (15, 0))]
        murs = [mur(11, (0, 0), (10, 0)), mur(12, (5, 0), (15, 0))]
        for ordre in permutations(murs):
            with self.subTest(ordre=[m['id'] for m in ordre]):
                r = comparer(refs, ordre)
                self.assertEqual(r['exactitude']['retrouves'], 2)
                self.assertEqual(r['doublons'], [])

    def test_voile_continu_redondant_reste_doublon(self):
        refs = [mur(1, (0, 0), (4, 0)), mur(2, (4, 0), (8, 0))]
        murs = [mur(11, (0, 0), (8, 0)), mur(12, (0, 0), (8, 0)), mur(13, (2, 0), (6, 0))]
        for ordre in permutations(murs):
            with self.subTest(ordre=[m['id'] for m in ordre]):
                r = comparer(refs, ordre)
                self.assertEqual(r['exactitude']['retrouves'], 2)
                self.assertEqual([t['essai'] for t in r['retrouves']], [[11], [11]])
                self.assertEqual(r['doublons'], [12, 13])
                self.assertEqual(r['inventes'], [12, 13])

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
        # D-073 (change le résultat) : retrouvé en voile_continu, le dépassement de 2 cm est signalé en excédent.
        r = comparer([REFERENCE[0]], [mur(11, (0, 0), (20.02, 0))])
        self.assertEqual(r['exactitude']['retrouves'], 1)
        self.assertEqual(r['retrouves'][0]['forme'], 'voile_continu')
        self.assertEqual(r['excedents'], [{'essai': 11, 'longueur_m': 20.02, 'excedent_m': .02}])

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
