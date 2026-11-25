"""Tests synthétiques sans donnée réelle."""
import contextlib
import csv
import hashlib
import io
import itertools
import json
import math
import os
from pathlib import Path
import tempfile
import unittest
from unittest import mock
from lecture_plan.outil import analyser, bilan, lire_dxf, main

TEST_CONFIG = {'calque_structure':'SYN_STRUCTURE','calques_complementaires':['SYN_ISOLANT'],
               'longueur_max_baie':0,'zone_utile':[-100,250,-100,250]}


def entity(kind,handle,values,layer='SYN_STRUCTURE'):
    return [(0,kind),(5,handle),(8,layer)]+values


def line(handle,a,b,layer='SYN_STRUCTURE'):
    return entity('LINE',handle,[(10,a[0]),(20,a[1]),(11,b[0]),(21,b[1])],layer)


def dxf(entities,unit=6,blocks=()):
    pairs=[(0,'SECTION'),(2,'HEADER')]
    if unit is not None: pairs += [(9,'$INSUNITS'),(70,unit)]
    pairs += [(0,'ENDSEC')]
    if blocks: pairs += [(0,'SECTION'),(2,'BLOCKS')]+list(blocks)+[(0,'ENDSEC')]
    pairs += [(0,'SECTION'),(2,'ENTITIES')]+entities+[(0,'ENDSEC'),(0,'EOF')]
    return ('\n'.join(str(v) for p in pairs for v in p)+'\n').encode('ascii')


class LecturePlanTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
        self.root=Path(temp.name); self.source=self.root/'entree'/'plan.dxf'
        self.source.parent.mkdir(); self.output=self.root/'sortie'
        self.cfg=self.root/'base-config.json'
        self.cfg.write_text(json.dumps(TEST_CONFIG),encoding='utf-8')

    def wall(self,length=4):
        return line('A',(0,0),(length,0))+line('B',(0,.2),(length,.2))

    def analyze(self,entities,unit=6,blocks=(),config=None):
        self.source.write_bytes(dxf(entities,unit,blocks))
        result=analyser(self.source,self.output,config or self.cfg)
        minimum=result['configuration']['recouvrement_minimal']
        for wall in result['voiles']:
            self.assertGreaterEqual(wall['longueur']+1e-8,minimum)
            self.assertGreaterEqual(math.dist(*wall['axe'])+1e-8,minimum)
        return result

    def test_sorties_determinisme_relecture_source(self):
        result=self.analyze(self.wall()); before=self.source.read_bytes()
        files={p.name:p.read_bytes() for p in self.output.iterdir()}
        self.assertEqual(set(files),{'fiche_brouillon.json','verification.dxf','liste_verification.csv','resume.txt'})
        analyser(self.source,self.root/'autre',self.cfg)
        self.assertEqual(files,{p.name:p.read_bytes() for p in (self.root/'autre').iterdir()})
        self.assertEqual(before,self.source.read_bytes())
        self.assertEqual(result['voiles'][0]['handles_sources'],['A','B'])
        checked=lire_dxf(files['verification.dxf'])
        self.assertEqual(sum(s['calque']=='LOT1_VOILE_AXE' for s in checked['segments']),1)
        self.assertEqual(sum(s['calque']=='LOT1_VOILE_RETENU' for s in checked['segments']),4)
        self.assertTrue(files['liste_verification.csv'].startswith(b'\xef\xbb\xbf'))
        rows=list(csv.DictReader(io.StringIO(files['liste_verification.csv'].decode('utf-8-sig')),delimiter=';'))
        self.assertEqual(rows[-1]['type'],'empreinte_brouillon')
        self.assertEqual(rows[-1]['id'],hashlib.sha256(files['fiche_brouillon.json']).hexdigest())
        self.assertTrue(all(not v for k,v in rows[-1].items() if k not in ('type','id')))
        self.assertEqual(bilan(self.output/'liste_verification.csv')['voiles_retenus'],1)
        self.assertNotIn('sols',result); self.assertNotIn('niveaux',result)

    def test_mur_20_3_11(self):
        entities=[]
        for i,y in enumerate((0,.20,.23,.34)): entities+=line(str(i),(0,y),(5,y))
        result=self.analyze(entities)
        self.assertEqual(len(result['voiles']),1)
        self.assertAlmostEqual(result['voiles'][0]['epaisseur'],.2)
        self.assertEqual(result['voiles'][0]['classement'],'extérieur')

    def test_v2_non_regression_geometrie_lot1(self):
        from lecture_plan.outil import geometrie, configuration, arrondir
        cases=[self.wall(), self.wall()+entity('TEXT','J',[(10,2),(20,1),(1,'JD')]),
               sum((line(str(i),(0,y),(5,y)) for i,y in enumerate((0,.2,.23,.34))),[])]
        for entities in cases:
            expected_walls,expected_joints,_,_=geometrie(lire_dxf(dxf(entities)),configuration(self.cfg))
            result=self.analyze(entities)
            self.assertEqual(result['voiles'],arrondir(expected_walls))
            self.assertEqual([{k:v for k,v in j.items() if k not in ('trace','voiles_coupes','voiles_joint_proposes','trace_non_bornee','reperes')}
                              for j in result['joints']],arrondir(expected_joints))

    def test_v2_determinisme_quatre_fichiers(self):
        entities=self.wall()+entity('TEXT','J',[(10,5),(20,3),(1,'JD')])
        self.analyze(entities)
        before={p.name:p.read_bytes() for p in self.output.iterdir()}
        self.analyze(entities)
        self.assertEqual(len(before),4)
        self.assertEqual(before,{p.name:p.read_bytes() for p in self.output.iterdir()})

    def test_reprise_sans_fusion_ne_reunit_pas_les_micro_intervalles(self):
        from lecture_plan.outil import geometrie, configuration, arrondir
        # Épaisseurs mesurées différentes : le lot 1 conserve deux voiles,
        # même quand le trou longitudinal est inférieur au micromètre.
        entities=self.wall(2)+line('C',(2.0000008,0),(4,0))+line('D',(2.0000008,.201),(4,.201))
        self.cfg.write_text(json.dumps({**TEST_CONFIG,'longueur_max_baie':.001}),encoding='utf-8')
        cfg=configuration(self.cfg)
        expected,_,_,_=geometrie(lire_dxf(dxf(entities),cfg),cfg)
        self.assertEqual(len(expected),2)
        result=self.analyze(entities)
        self.assertEqual(result['voiles'],arrondir(expected))
        self.assertFalse(any(w.get('baies') for w in result['voiles']))

    def test_reprise_zone_utile_filtre_publication_pas_compteur_extrusion(self):
        motif="Plan d'extrusion non pris en charge : entité écartée."
        normal=[(210,1),(220,0),(230,0)]
        entities=self.wall()+line('I',(1,1),(2,1))+normal
        entities+=line('O',(20,1),(21,1))+normal
        self.cfg.write_text(json.dumps({**TEST_CONFIG,'zone_utile':[-5,5,-5,5]}),encoding='utf-8')
        local=self.analyze(entities)
        cfg={k:v for k,v in TEST_CONFIG.items() if k!='zone_utile'}
        self.cfg.write_text(json.dumps(cfg),encoding='utf-8')
        full=self.analyze(entities)
        self.assertEqual(local['voiles'],full['voiles'])
        self.assertEqual(sum(d['motif']==motif for d in local['doutes']),1)
        self.assertEqual(sum(d['motif']==motif for d in full['doutes']),2)
        for result in (local,full): self.assertEqual(result['resume']['evenements_comptes'][motif],2)

    def test_bloc_imbrique(self):
        blocks=[(0,'BLOCK'),(2,'interieur'),(10,1),(20,2)]
        blocks+=line('F',(1,2),(3,2),'0')+[(0,'ENDBLK')]
        blocks += [(0,'BLOCK'),(2,'exterieur'),(10,2),(20,1)]
        blocks+=entity('INSERT','I',[(2,'interieur'),(10,4),(20,5),(41,2),(42,3),(50,90)],'0')+[(0,'ENDBLK')]
        entities=entity('INSERT','E',[(2,'exterieur'),(10,10),(20,20),(41,2),(42,2),(50,90)])
        s=lire_dxf(dxf(entities,blocks=blocks))['segments'][0]
        self.assertLess(math.dist(s['a'],(-6,24)),.001)
        self.assertLess(math.dist(s['b'],(2,24)),.001)
        self.assertEqual(s['calque'],'SYN_STRUCTURE'); self.assertEqual(s['handle'],'F')
        self.assertEqual(s['insertions'],['E','I'])

    def test_15cm_isole_handles(self):
        r=self.analyze(line('A',(0,0),(4,0))+line('B',(0,.15),(4,.15))+line('C',(7,0),(7,3)))
        self.assertEqual(r['voiles'],[])
        self.assertTrue(any('Écart non admis' in d['motif'] for d in r['doutes']))
        self.assertTrue(any('sans vis-à-vis' in d['motif'] for d in r['doutes']))
        r=self.analyze([(c,v) for c,v in self.wall() if c!=5])
        self.assertEqual(r['voiles'],[])
        self.assertTrue(any('handle source absent' in d['motif'] for d in r['doutes']))

    def test_unites_calque(self):
        r=self.analyze(self.wall(),unit=4)
        self.assertEqual(r['voiles'],[])
        self.assertTrue(any(d['gravite']=='bloquant' and 'Unité' in d['motif'] for d in r['doutes']))
        self.assertEqual(lire_dxf(self.output/'verification.dxf')['unite'],4)
        self.assertEqual(len(self.analyze(self.wall(),unit=None)['voiles']),1)
        r=self.analyze(line('X',(0,0),(1,0),'autre'))
        self.assertTrue(any('Calque de structure absent' in d['motif'] for d in r['doutes']))
        r=self.analyze(line('X',(0,0),(1,0)),unit=None)
        self.assertTrue(any('Unité' in d['motif'] for d in r['doutes']))

    def test_erreurs_claires(self):
        for data in (b'',b'0\nSECTION\n2\nENTITIES\n',b'n\nEOF\n',b'0\nEOF\n'):
            self.source.write_bytes(data); stream=io.StringIO()
            with contextlib.redirect_stderr(stream):
                code=main(['analyser',str(self.source),'--sortie',str(self.output),'--config',str(self.cfg),'--etage','Etage-test'])
            self.assertEqual(code,2); self.assertIn('Erreur',stream.getvalue()); self.assertNotIn('Traceback',stream.getvalue())

    def test_protection_source_et_liens(self):
        self.source.write_bytes(dxf(self.wall())); before=self.source.read_bytes()
        for out in (self.source,self.source.parent,self.source.parent/'enfant'):
            with self.assertRaises(ValueError): analyser(self.source,out,self.cfg)
        self.output.mkdir(); os.link(self.source,self.output/'verification.dxf')
        with self.assertRaises(ValueError): analyser(self.source,self.output,self.cfg)
        self.assertEqual(before,self.source.read_bytes()); self.assertEqual(len(list(self.output.iterdir())),1)

    def test_polylignes_types_papier(self):
        poly=entity('LWPOLYLINE','P',[(90,4),(70,1),(10,0),(20,0),(10,4),(20,0),(10,4),(20,.2),(10,0),(20,.2)])
        self.assertEqual(len(lire_dxf(dxf(poly))['segments']),4)
        curved=entity('LWPOLYLINE','C',[(90,2),(10,10),(20,10),(42,.5),(10,11),(20,10)])
        others=entity('CIRCLE','R',[(10,0),(20,0),(40,1)])+entity('ARC','S',[(10,0),(20,0),(40,1)])+entity('SPLINE','T',[])
        paper=entity('LINE','U',[(67,1),(10,30),(20,30),(11,40),(21,30)])
        r=self.analyze(poly+curved+others+paper)
        self.assertEqual(len(r['voiles']),1)
        self.assertTrue(any('Renflement' in d['motif'] for d in r['doutes']))
        self.assertEqual(r['resume']['types_ignores'],{'ARC':1,'CIRCLE':1,'SPLINE':1})
        self.assertEqual(r['resume']['segments_structure'],4)

    def test_joints_prudence(self):
        entities=self.wall()+entity('TEXT','J',[(10,2),(20,.1),(1,'JD')])+entity('MTEXT','K',[(10,1),(20,1),(3,'note '),(1,'JD ici')])
        entities+=entity('TEXT','L',[(10,20),(20,20),(1,'ADJDX')])
        r=self.analyze(entities)
        self.assertEqual(len(r['joints']),1); self.assertEqual(r['joints'][0]['voiles_proches'],['V0001'])
        self.assertEqual(len(r['joints'][0]['reperes']),2)
        self.assertEqual(r['joints'][0]['handles_sources'],['J','K'])
        self.assertEqual(r['voiles'][0]['classement'],'à confirmer')

    def test_configuration_zone(self):
        cfg=self.root/'config.json'; cfg.write_text(json.dumps({**TEST_CONFIG,'zone_utile':[-1,2,-1,2]}),encoding='utf-8')
        r=self.analyze(self.wall(),config=cfg)
        self.assertEqual(r['voiles'],[])
        self.assertEqual(r['resume']['evenements_comptes']['Segment hors zone utile écarté.'],2)
        cfg.write_text(json.dumps({**TEST_CONFIG,'epaisseurs':[float('nan')]}),encoding='utf-8')
        with self.assertRaisesRegex(ValueError,'Nombre non fini'): analyser(self.source,self.output,cfg)

    def test_recouvrement_fusion_ouverture(self):
        r=self.analyze(line('A',(0,0),(6,0))+line('B',(1,.2),(5,.2)))
        self.assertEqual(r['voiles'][0]['longueur'],4)
        entities=[]
        for i,(start,end) in enumerate(((0,2),(2,4),(5,7))):
            entities+=line(str(i*2),(start,0),(end,0))+line(str(i*2+1),(start,.2),(end,.2))
        r=self.analyze(entities)
        self.assertEqual([w['longueur'] for w in r['voiles']],[4,2])

    def test_orientation_court(self):
        p=.2/math.sqrt(2)
        r=self.analyze(line('A',(0,0),(3,3))+line('B',(-p,p),(3-p,3+p)))
        self.assertEqual(len(r['voiles']),1); self.assertEqual(r['voiles'][0]['confiance'],'forte')
        self.assertFalse(any('Orientation isolée' in d['motif'] for d in r['doutes']))
        r=self.analyze(self.wall(length=.2))
        self.assertTrue(any('très court' in d['motif'] for d in r['doutes']))

    def test_isolant_distant_et_portion_non_appariee(self):
        r=self.analyze(line('A',(0,0),(10,0))+line('B',(0,.2),(1,.2))+line('C',(9,.23),(10,.23),'SYN_ISOLANT'))
        self.assertEqual(r['voiles'][0]['classement'],'à confirmer')
        self.assertTrue(any('sans vis-à-vis' in d['motif'] and 'A' in d['handles_sources'] for d in r['doutes']))

    def test_bilan_seuils(self):
        path=self.root/'liste.csv'
        def run(verdicts):
            with path.open('w',encoding='utf-8-sig',newline='') as stream:
                writer=csv.writer(stream,delimiter=';'); writer.writerow(['type','id','verdict'])
                for i,v in enumerate(verdicts): writer.writerow(['voile',f'V{i}',v])
            return bilan(path)
        for vs,expected in ((['exact']*9+['faux'],'continuer'),(['exact']*7+['faux']*3,'reexamen'),(['exact']*6+['faux']*4,'arret_ou_changement_de_methode'),(['exact']*9+['invente'],'reexamen')):
            self.assertEqual(run(vs)['conclusion'],expected)
        r=run(['exact','']); self.assertEqual(r['statut'],'incomplet'); self.assertIsNone(r['conclusion'])
        r=run(['exact','manquant']); self.assertEqual(r['part_exact'],1); self.assertEqual(r['manquant'],1)
        self.assertEqual(run([])['statut'],'incomplet')
        with self.assertRaises(ValueError): run(['autre'])

    def test_commandes(self):
        self.source.write_bytes(dxf(self.wall()))
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(main(['analyser',str(self.source),'--sortie',str(self.output),'--config',str(self.cfg),'--etage','Etage-test']),0)
            self.assertEqual(main(['bilan',str(self.output/'liste_verification.csv')]),0)

    def test_normales_proches_de_z(self):
        entities=line('A',(0,0),(4,0))+[(210,.0002),(220,.0003),(230,.9999)]
        entities+=line('B',(0,.2),(4,.2))+[(210,.0002),(220,.0003),(230,.9999)]
        r=self.analyze(entities)
        self.assertEqual(len(r['voiles']),1)
        self.assertEqual(r['voiles'][0]['confiance'],'forte')
        self.assertFalse(any('extrusion' in d['motif'] for d in r['doutes']))
        self.assertEqual(r['resume']['evenements_comptes']['Normale proche de Z normalisée.'],2)

    def test_ocs_moins_z_polyligne_texte_bloc_et_line_wcs(self):
        normal=[(210,0),(220,0),(230,-1)]
        poly=entity('LWPOLYLINE','P',[(90,2),(10,1),(20,2),(10,3),(20,2)]+normal)
        text=entity('TEXT','T',[(10,2),(20,3),(1,'JD')]+normal,'annotations')
        wcs=line('L',(1,5),(3,5))+normal
        blocks=[(0,'BLOCK'),(2,'bloc'),(10,1),(20,2)]
        blocks+=line('F',(1,2),(3,2),'0')+[(0,'ENDBLK')]
        insert=entity('INSERT','I',[(2,'bloc'),(10,10),(20,20),(41,2),(42,2),(50,90)]+normal)
        plan=lire_dxf(dxf(poly+text+wcs+insert,blocks=blocks))
        segments={s['handle']:s for s in plan['segments']}
        self.assertEqual(segments['P']['a'],(-3,2)); self.assertEqual(segments['P']['b'],(-1,2))
        self.assertEqual(segments['L']['a'],(1,5)); self.assertEqual(segments['L']['b'],(3,5))
        ends=[segments['F']['a'],segments['F']['b']]
        self.assertLess(min(math.dist(p,(-10,20)) for p in ends),.001)
        self.assertLess(min(math.dist(p,(-10,24)) for p in ends),.001)
        self.assertEqual(plan['textes'][0]['position'],(-2,3))

    def test_jd_normale_non_plane_conserve(self):
        entities=self.wall()+entity('MTEXT','J',[(10,2),(20,1),(1,'repere JD'),(210,0),(220,1),(230,.00001)],'annotations')
        r=self.analyze(entities)
        self.assertEqual(len(r['joints']),1)
        self.assertEqual(r['joints'][0]['voiles_proches'],['V0001'])
        self.assertEqual(r['resume']['types_ignores']['MTEXT'],1)
        self.assertEqual(sum(d['motif']=='Tracé du joint non borné' for d in r['doutes']),1)
        self.assertFalse(any('extrusion' in d['motif'] for d in r['doutes']))

    def test_autres_calques_uniquement_compteurs(self):
        entities=self.wall()+line('N',(0,0),(0,0),'annotations')
        entities+=line('H',(300,300),(301,300),'annotations')
        entities+=line('X',(2,2),(3,3),'annotations')+[(210,1),(220,0),(230,0)]
        r=self.analyze(entities)
        self.assertEqual(r['doutes'],[])
        counts=r['resume']['evenements_comptes']
        self.assertEqual(counts['Segment de longueur nulle écarté.'],1)
        self.assertEqual(counts['Segment hors zone utile écarté.'],1)
        self.assertEqual(counts["Plan d'extrusion non pris en charge : entité écartée."],1)

    def test_segment_nul_structure_compte_sans_doute(self):
        r=self.analyze(self.wall()+line('N',(1,1),(1,1)))
        self.assertEqual(r['doutes'],[])
        self.assertEqual(r['resume']['evenements_comptes']['Segment de longueur nulle écarté.'],1)

    def test_entite_partiellement_hors_zone_sans_doute_z_ou_renflement(self):
        entities=self.wall()+line('H',(0,5),(300,5))+[(30,.25),(31,.25)]
        entities+=entity('LWPOLYLINE','P',[(90,2),(10,0),(20,8),(42,.5),(10,300),(20,8)])
        r=self.analyze(entities)
        self.assertEqual(r['doutes'],[])
        counts=r['resume']['evenements_comptes']
        self.assertEqual(counts['Segment hors zone utile écarté.'],1)
        self.assertEqual(counts['Entité avec écart Z d\'au moins 1 mm.'],1)
        self.assertEqual(counts['Renflement de polyligne : segment courbe écarté.'],1)

    def test_z_regroupe_par_valeur_sans_modifier_xy(self):
        entities=line('A',(0,0),(4,0))+[(30,.25),(31,.25)]
        entities+=line('B',(0,.2),(4,.2))+[(30,.25),(31,.25)]
        entities+=line('C',(10,0),(14,0))+[(30,.5),(31,.5)]
        entities+=line('D',(10,.2),(14,.2))+[(30,.0004),(31,.0004)]
        r=self.analyze(entities)
        zs=[d for d in r['doutes'] if 'z' in d]
        self.assertEqual([(d['z'],d['nombre_entites']) for d in zs],[(.25,2),(.5,1)])
        self.assertEqual(r['voiles'][0]['axe'],[[0.0,.1],[4.0,.1]])
        self.assertEqual(r['resume']['evenements_comptes']['Entité avec écart Z inférieur à 1 mm.'],1)
        self.assertEqual(r['resume']['longueur_structure_zone_utile'],16)
        self.assertEqual(r['resume']['longueur_structure_couverte_par_voiles'],16)
        self.assertEqual(r['resume']['longueur_axes_voiles'],8)

    def test_epaisseur_17cm_refusee_avec_doute(self):
        r=self.analyze(line('A',(0,0),(4,0))+line('B',(0,.17),(4,.17)))
        self.assertEqual(r['voiles'],[])
        self.assertTrue(any('Écart non admis' in d['motif'] for d in r['doutes']))

    def test_parallelisme_et_epaisseur_aux_deux_extremites(self):
        for angle,expected in ((.1,1),(1,0)):
            with self.subTest(angle=angle):
                slope=math.tan(math.radians(angle))
                # A, plus longue, impose le repère de mesure horizontal.
                r=self.analyze(line('A',(-1,0),(5,0))+line('B',(0,.2),(4,.2+4*slope)))
                self.assertEqual(len(r['voiles']),expected)
                if expected:
                    self.assertAlmostEqual(r['voiles'][0]['epaisseur'],.2+2*slope,places=8)
                else:
                    self.assertTrue(any('sans vis-à-vis' in d['motif'] for d in r['doutes']))
        # Une moyenne admissible ne suffit pas si une extrémité dépasse 208 mm.
        r=self.analyze(line('A',(-1,0),(5,0))+line('B',(0,.202),(4,.209)))
        self.assertEqual(r['voiles'],[])
        self.assertTrue(any('Écart non admis' in d['motif'] for d in r['doutes']))

    def test_face_longue_deux_vis_a_vis_ouverture(self):
        r=self.analyze(line('A',(0,0),(8,0))+line('B',(0,.2),(3,.2))+line('C',(4,.2),(8,.2)))
        self.assertEqual([w['longueur'] for w in r['voiles']],[3,4])
        self.assertFalse(any('Plusieurs vis-à-vis' in d['motif'] for d in r['doutes']))
        missing=[d for d in r['doutes'] if 'sans vis-à-vis' in d['motif']]
        self.assertEqual(len(missing),1)
        self.assertEqual(missing[0]['portion'],[[3,0],[4,0]])
        self.assertEqual(r['resume']['longueur_structure_couverte_par_voiles'],14)

    def test_face_deja_utilisee_partie_libre_retenue(self):
        r=self.analyze(line('A',(0,0),(6,0))+line('B',(0,.2),(4,.2))+line('C',(2,.2),(6,.2)))
        self.assertEqual(sum(w['longueur'] for w in r['voiles']),6)
        self.assertFalse(any('Plusieurs vis-à-vis' in d['motif'] for d in r['doutes']))
        self.assertEqual(r['resume']['longueur_structure_couverte_par_voiles'],12)
        self.assertFalse(any('sans vis-à-vis' in d['motif'] for d in r['doutes']))

    def test_face_intermediaire_rejet_local(self):
        r=self.analyze(line('A',(0,0),(6,0))+line('B',(0,.2),(6,.2))+line('C',(2,.1),(4,.1)))
        self.assertEqual([w['longueur'] for w in r['voiles']],[2,2])
        rejected=[d for d in r['doutes'] if 'face intermédiaire' in d['motif']]
        self.assertTrue(rejected)
        for d in rejected:
            self.assertEqual([p[0] for p in d['portion']],[2,4])

    def test_doutes_uniques_par_source_et_portion(self):
        r=self.analyze(line('A',(0,0),(4,0))+line('B',(0,.15),(4,.15))+line('C',(0,.17),(4,.17)))
        for reason in ('sans vis-à-vis','Écart non admis'):
            ds=[d for d in r['doutes'] if reason in d['motif']]
            self.assertEqual(len(ds),3)
            self.assertEqual({tuple(d['handles_sources']) for d in ds},{('A',),('B',),('C',)})
        r=self.analyze(self.wall())
        self.assertFalse(any('sans vis-à-vis' in d['motif'] for d in r['doutes']))

    def test_15cm_admissible_par_configuration_sans_exception(self):
        cfg=self.root/'config.json'
        cfg.write_text(json.dumps({**TEST_CONFIG,'tolerance_epaisseur':.012}),encoding='utf-8')
        r=self.analyze(line('A',(0,0),(4,0))+line('B',(0,.15),(4,.15)),config=cfg)
        self.assertEqual(len(r['voiles']),1)

    def test_parallelisme_configurable(self):
        cfg=self.root/'config.json'
        cfg.write_text(json.dumps({**TEST_CONFIG,'tolerance_parallelisme_deg':.05}),encoding='utf-8')
        r=self.analyze(line('A',(-1,0),(5,0))+line('B',(0,.2),(4,.2+4*math.tan(math.radians(.1)))),config=cfg)
        self.assertEqual(r['voiles'],[])
        for invalid in (0,-1,90,float('inf')):
            cfg.write_text(json.dumps({**TEST_CONFIG,'tolerance_parallelisme_deg':invalid}),encoding='utf-8')
            with self.assertRaises(ValueError): analyser(self.source,self.output,cfg)

    def test_vraie_concurrence_epaisseurs_differentes(self):
        r=self.analyze(line('A',(0,0),(4,0))+line('B',(0,-.16),(4,-.16))+line('C',(0,.2),(4,.2)))
        self.assertEqual(len(r['voiles']),1)
        self.assertAlmostEqual(r['voiles'][0]['epaisseur'],.16)
        ds=[d for d in r['doutes'] if 'Plusieurs vis-à-vis' in d['motif']]
        self.assertEqual(len(ds),1)
        self.assertEqual(ds[0]['handles_sources'],['A'])
        self.assertEqual(ds[0]['portion'],[[0,0],[4,0]])
        r=self.analyze(line('A',(0,0),(6,0))+line('B',(0,-.16),(3,-.16))+line('C',(3,.2),(6,.2)))
        self.assertEqual(len(r['voiles']),2)
        self.assertFalse(any('Plusieurs vis-à-vis' in d['motif'] for d in r['doutes']))

    def test_texte_brut_espaces_et_fragments(self):
        entities=entity('TEXT','T',[(10,0),(20,0),(1,'  JD  ')])
        entities+=entity('MTEXT','M',[(10,0),(20,1),(3,' note '),(1,'JD ici  ')])
        for data in (dxf(entities),dxf(entities).replace(b'\n',b'\r\n')):
            self.assertEqual([t['texte'] for t in lire_dxf(data)['textes']],['  JD  ',' note JD ici  '])

    def test_faces_expliquees_uniquement_sur_portion_commune(self):
        entities=line('A',(0,0),(6,0))+line('B',(0,.2),(6,.2))
        entities+=line('C',(0,.23),(6,.23))+line('D',(0,.34),(3,.34))
        r=self.analyze(entities)
        self.assertEqual(len(r['voiles']),1)
        self.assertAlmostEqual(r['resume']['longueur_structure_expliquee_faces_3_11'],6)
        ds=[d for d in r['doutes'] if 'sans vis-à-vis' in d['motif']]
        self.assertEqual(len(ds),1)
        self.assertEqual(ds[0]['handles_sources'],['C'])
        self.assertEqual(ds[0]['portion'],[[3,.23],[6,.23]])

    def test_mur_20_3_11_oblique_couverture(self):
        angle=math.radians(27)
        def p(x,y):
            return (x*math.cos(angle)-y*math.sin(angle),x*math.sin(angle)+y*math.cos(angle))
        entities=[]
        for i,y in enumerate((0,.20,.23,.34)):
            entities+=line(str(i),p(0,y),p(5,y))
        r=self.analyze(entities)
        self.assertEqual(len(r['voiles']),1)
        self.assertAlmostEqual(r['voiles'][0]['epaisseur'],.2)
        self.assertEqual(r['voiles'][0]['classement'],'extérieur')
        self.assertFalse(any('sans vis-à-vis' in d['motif'] for d in r['doutes']))
        self.assertAlmostEqual(r['resume']['longueur_structure_couverte_par_voiles'],10)
        self.assertAlmostEqual(r['resume']['longueur_structure_expliquee_faces_3_11'],10)
        self.assertEqual(r['resume']['segments_structure_expliques_faces_3_11'],2)
        self.assertAlmostEqual(r['resume']['part_structure_couverte_par_voiles'],.5)
        self.assertAlmostEqual(r['resume']['part_structure_expliquee_faces_3_11'],.5)

    def test_fusion_tolerance_angulaire_et_ouverture_centimetre(self):
        angle=math.radians(.1); u=(math.cos(angle),math.sin(angle)); n=(-u[1],u[0])
        for gap,expected in ((0,1),(.02,2)):
            with self.subTest(gap=gap):
                start=(2+gap,.1); end=(start[0]+10*u[0],start[1]+10*u[1])
                entities=self.wall(2)
                for handle,sign in (('C',-1),('D',1)):
                    entities+=line(handle,tuple(start[k]+sign*.1*n[k] for k in (0,1)),
                                   tuple(end[k]+sign*.1*n[k] for k in (0,1)))
                self.assertEqual(len(self.analyze(entities)['voiles']),expected)

    def test_bilan_rappel_avertissement_sans_changer_seuil(self):
        path=self.root/'liste.csv'
        for exact,missing,warning in ((1,1,True),(9,1,False),(0,1,True),(0,0,False)):
            with self.subTest(exact=exact,missing=missing):
                with path.open('w',encoding='utf-8-sig',newline='') as stream:
                    writer=csv.writer(stream,delimiter=';'); writer.writerow(['type','id','verdict'])
                    for i,v in enumerate(['exact']*exact+['manquant']*missing):
                        writer.writerow(['voile',f'V{i}',v])
                r=bilan(path)
                self.assertEqual(r['rappel'],exact/(exact+missing) if exact+missing else None)
                self.assertEqual(bool(r['avertissement_rappel']),warning)
                self.assertEqual(r['conclusion'],'continuer' if exact else None)
                stream=io.StringIO()
                with contextlib.redirect_stdout(stream): main(['bilan',str(path)])
                self.assertEqual('ATTENTION' in stream.getvalue(),warning)

    def test_copies_partagent_occupation_sources_et_longueurs(self):
        base=line('A',(0,-.16),(4,-.16))+line('B',(0,0),(4,0))+line('C',(0,.2),(4,.2))
        before=self.analyze(base)
        after=self.analyze(base+line('D',(0,0),(4,0)))
        self.assertEqual([(w['axe'],w['epaisseur']) for w in before['voiles']],
                         [(w['axe'],w['epaisseur']) for w in after['voiles']])
        self.assertEqual(len(after['voiles']),1)
        self.assertEqual(after['voiles'][0]['handles_sources'],['A','B','D'])
        self.assertEqual({s['handle'] for s in after['voiles'][0]['sources']},{'A','B','D'})
        for key in ('longueur_structure_zone_utile','longueur_structure_couverte_par_voiles',
                    'longueur_structure_expliquee_faces_3_11','part_structure_couverte_par_voiles'):
            self.assertEqual(before['resume'][key],after['resume'][key])

    def test_copie_oblique_et_face_distincte(self):
        length=.01/math.tan(math.radians(.06))
        base=self.wall(length)
        before=self.analyze(base)
        r=self.analyze(base+line('C',(0,.2),(length,.19)))
        self.assertEqual(len(r['voiles']),1)
        self.assertEqual(r['voiles'][0]['handles_sources'],['A','B','C'])
        self.assertEqual(r['voiles'][0]['axe'],before['voiles'][0]['axe'])
        self.assertEqual(r['resume']['longueur_structure_zone_utile'],before['resume']['longueur_structure_zone_utile'])
        self.assertFalse(any('face intermédiaire' in d['motif'] for d in r['doutes']))
        # Même si la copie peut elle-même former un voile, garder la paire exacte.
        r=self.analyze(base+line('C',(0,.2),(length,.195)))
        self.assertEqual(r['voiles'][0]['axe'],before['voiles'][0]['axe'])
        self.assertEqual(r['resume']['longueur_structure_zone_utile'],before['resume']['longueur_structure_zone_utile'])
        r=self.analyze(base+line('C',(0,.18),(length,.17)))
        self.assertFalse(any({'A','B'}.issubset(w['handles_sources']) for w in r['voiles']))
        self.assertTrue(any('face intermédiaire' in d['motif'] for d in r['doutes']))

    def test_copie_partielle_ne_raccourcit_pas_la_paire_physique(self):
        for length,copy_length in ((1,.8),(10,9.8)):
            before=self.analyze(self.wall(length))
            for at_end in (False,True):
                start=length-copy_length if at_end else 0
                entities=[line('A',(0,0),(length,0)),line('B',(0,.2),(length,.2)),
                          line('C',(start,.2),(start+copy_length,.2))]
                for reverse in (False,True):
                    with self.subTest(length=length,at_end=at_end,reverse=reverse):
                        ordered=list(reversed(entities)) if reverse else entities
                        r=self.analyze([pair for ent in ordered for pair in ent])
                        self.assertEqual(len(r['voiles']),1)
                        wall=r['voiles'][0]
                        self.assertEqual(wall['axe'],[[0,.1],[length,.1]])
                        self.assertEqual(wall['longueur'],length)
                        self.assertEqual(wall['confiance'],before['voiles'][0]['confiance'])
                        self.assertEqual(wall['confiance'],'forte')
                        self.assertEqual(wall['handles_sources'],['A','B','C'])
                        self.assertEqual({s['handle'] for s in wall['sources']},{'A','B','C'})
                        for key in ('longueur_structure_zone_utile','longueur_structure_couverte_par_voiles',
                                    'longueur_structure_expliquee_faces_3_11','longueur_axes_voiles',
                                    'part_structure_couverte_par_voiles','part_structure_expliquee_faces_3_11'):
                            self.assertEqual(r['resume'][key],before['resume'][key])
                        self.assertEqual(r['resume']['longueur_structure_couverte_par_voiles'],2*length)
                        self.assertEqual(r['doutes'],[])

    def test_copies_chevauchantes_consolidees_avant_seuil(self):
        # Aucun vis-à-vis ne couvre seul 1 m ; leur union n'a aucune ouverture.
        entities=line('A',(0,0),(1,0))+line('B',(0,.2),(.8,.2))+line('C',(.6,.2),(1,.2))
        r=self.analyze(entities)
        self.assertEqual(len(r['voiles']),1)
        self.assertEqual(r['voiles'][0]['axe'],[[0,.1],[1,.1]])
        self.assertEqual(r['voiles'][0]['confiance'],'forte')
        self.assertEqual(r['voiles'][0]['handles_sources'],['A','B','C'])
        self.assertEqual(r['resume']['longueur_structure_couverte_par_voiles'],2)
        self.assertEqual(r['doutes'],[])

    def test_seuil_applique_a_union_des_copies_et_non_aux_candidats(self):
        cfg=self.root/'config.json'
        cfg.write_text(json.dumps({**TEST_CONFIG,'recouvrement_minimal':.9}),encoding='utf-8')
        entities=line('A',(0,0),(1,0))+line('B',(0,.2),(.8,.2))+line('C',(.6,.2),(1,.2))
        r=self.analyze(entities,config=cfg)
        self.assertEqual(len(r['voiles']),1)
        self.assertEqual(r['voiles'][0]['axe'],[[0,.1],[1,.1]])
        self.assertEqual(r['voiles'][0]['confiance'],'forte')
        self.assertEqual(r['resume']['longueur_structure_couverte_par_voiles'],2)
        self.assertEqual(r['doutes'],[])

    def test_copies_successives_sans_perte_au_bout_de_la_chaine(self):
        entities=line('A',(0,0),(1,0))+line('B',(0,.2),(.4,.2))
        entities+=line('C',(.2,.2),(.6,.2))+line('D',(.5,.2),(1,.2))
        r=self.analyze(entities)
        self.assertEqual(len(r['voiles']),1)
        self.assertEqual(r['voiles'][0]['axe'],[[0,.1],[1,.1]])
        self.assertEqual(r['voiles'][0]['confiance'],'forte')
        self.assertEqual(r['voiles'][0]['handles_sources'],['A','B','C','D'])
        self.assertEqual(r['resume']['longueur_structure_couverte_par_voiles'],2)
        self.assertEqual(r['doutes'],[])

    def test_reliquat_court_apres_ouverture_signale_sans_la_franchir(self):
        entities=line('A',(0,0),(1,0))+line('B',(0,.2),(.8,.2))+line('C',(.9,.2),(1,.2))
        r=self.analyze(entities)
        motif='Reliquat de voile inférieur au recouvrement minimal : portion non retenue.'
        self.assertEqual(len(r['voiles']),1)
        wall=r['voiles'][0]
        self.assertEqual(wall['axe'],[[0,.1],[.8,.1]])
        self.assertEqual(wall['longueur'],.8)
        self.assertEqual(wall['confiance'],'faible')
        self.assertIn(motif,wall['motif'])
        self.assertEqual(r['resume']['longueur_structure_couverte_par_voiles'],1.6)
        ds=[d for d in r['doutes'] if d['motif']==motif]
        self.assertTrue(ds)
        for d in ds:
            self.assertEqual(d['gravite'],'à vérifier')
            self.assertEqual([p[0] for p in d['portion']],[.9,1])
            self.assertTrue({'A','C'}.issubset(d['handles_sources']))
            self.assertTrue({'A','C'}.issubset({s['handle'] for s in d['sources']}))
        self.assertFalse(any(motif in key for key in r['resume']['evenements_comptes']))

    def test_reliquat_court_apres_rejet_local_signale(self):
        entities=self.wall(1)+line('C',(.8,.1),(.9,.1))
        r=self.analyze(entities)
        motif='Reliquat de voile inférieur au recouvrement minimal : portion non retenue.'
        self.assertEqual(len(r['voiles']),1)
        self.assertEqual(r['voiles'][0]['axe'],[[0,.1],[.8,.1]])
        self.assertEqual(r['voiles'][0]['confiance'],'faible')
        self.assertIn(motif,r['voiles'][0]['motif'])
        ds=[d for d in r['doutes'] if d['motif']==motif]
        self.assertEqual(len(ds),1)
        self.assertEqual(ds[0]['portion'],[[.9,.1],[1,.1]])
        self.assertEqual(r['resume']['longueur_structure_couverte_par_voiles'],1.6)

    def test_sans_reliquat_aucun_signal_de_perte(self):
        r=self.analyze(self.wall(1))
        self.assertEqual(r['voiles'][0]['confiance'],'forte')
        self.assertEqual(r['doutes'],[])
        self.assertNotIn('Reliquat de voile',r['voiles'][0]['motif'])

    def test_micro_recouvrement_faces_successives_sans_fragment(self):
        entities=[line('A',(0,0),(10,0)),line('B1',(0,.2),(5.00001,.2)),
                  line('B2',(5,.2),(10,.2))]
        for ordered in itertools.permutations(entities):
            r=self.analyze([pair for ent in ordered for pair in ent])
            self.assertEqual(len(r['voiles']),1)
            wall=r['voiles'][0]
            self.assertEqual(wall['axe'],[[0,.1],[10,.1]])
            self.assertEqual(wall['longueur'],10)
            self.assertEqual(wall['confiance'],'forte')
            self.assertEqual(wall['handles_sources'],['A','B1','B2'])
            self.assertEqual({s['handle'] for s in wall['sources']},{'A','B1','B2'})
            self.assertFalse(any('Reliquat de voile' in d['motif'] for d in r['doutes']))

    def test_micro_vis_a_vis_ne_cree_ni_voile_ni_reliquat(self):
        cfg=self.root/'config.json'
        for minimum in (.3,.001):
            cfg.write_text(json.dumps({**TEST_CONFIG,'recouvrement_minimal':minimum}),encoding='utf-8')
            for overlap in (0,.00001,.005,.00999):
                with self.subTest(minimum=minimum,overlap=overlap):
                    entities=line('A',(0,0),(5,0))+line('B',(5-overlap,.2),(10,.2))
                    r=self.analyze(entities,config=cfg)
                    self.assertEqual(r['voiles'],[])
                    self.assertFalse(any('Reliquat de voile' in d['motif'] or 'très court' in d['motif']
                                         for d in r['doutes']))

    def test_paires_en_bout_et_ouverture_sur_deux_faces(self):
        for gap,axes in ((0,[[[0,.1],[10,.1]]]),
                         (.1,[[[0,.1],[5,.1]],[[5.1,.1],[10,.1]]])):
            entities=[line('A',(0,0),(5,0)),line('B',(0,.2),(5,.2)),
                      line('C',(5+gap,0),(10,0)),line('D',(5+gap,.2),(10,.2))]
            for ordered in itertools.permutations(entities):
                with self.subTest(gap=gap,handles=[ent[1][1] for ent in ordered]):
                    r=self.analyze([pair for ent in ordered for pair in ent])
                    self.assertEqual([w['axe'] for w in r['voiles']],axes)
                    self.assertTrue(all(w['confiance']=='forte' for w in r['voiles']))
                    self.assertFalse(any('Reliquat de voile' in d['motif'] for d in r['doutes']))
                    if gap==0:
                        self.assertEqual(r['voiles'][0]['handles_sources'],['A','B','C','D'])

    def test_micro_recouvrement_ne_relie_pas_les_groupes(self):
        cfg=self.root/'config.json'
        cfg.write_text(json.dumps({**TEST_CONFIG,'recouvrement_minimal':.9}),encoding='utf-8')
        for overlap in (0,.00001,.005,.00999):
            with self.subTest(overlap=overlap):
                entities=line('A',(0,0),(1,0))+line('B',(0,.2),(.5+overlap,.2))
                entities+=line('C',(.5,.2),(1,.2))
                r=self.analyze(entities,config=cfg)
                self.assertEqual(r['voiles'],[])
                self.assertFalse(any('Reliquat de voile' in d['motif'] for d in r['doutes']))

    def test_fragment_consolide_epaisseur_proche_et_invariant_final(self):
        cfg=self.root/'config.json'
        entities=line('A',(0,0),(1,0))+line('B',(0,.2),(.8,.2))
        entities+=line('C',(.6,.201),(1,.201))
        r=self.analyze(entities)
        self.assertEqual(len(r['voiles']),1)
        self.assertEqual(r['voiles'][0]['axe'],[[0,.1],[1,.1005]])
        self.assertEqual(r['voiles'][0]['handles_sources'],['A','B','C'])
        self.assertEqual(r['voiles'][0]['confiance'],'forte')
        self.assertFalse(any('Reliquat de voile' in d['motif'] for d in r['doutes']))
        # En interdisant ce raccord, le morceau de 20 cm ne doit pas sortir
        # comme voile, ni gonfler la couverture. Ses sources sont conservées.
        cfg.write_text(json.dumps({**TEST_CONFIG,'tolerance_fusion':.00001}),encoding='utf-8')
        r=self.analyze(entities,config=cfg)
        self.assertEqual([w['axe'] for w in r['voiles']],[[[0,.1],[.8,.1]]])
        self.assertEqual(r['voiles'][0]['handles_sources'],['A','B','C'])
        self.assertEqual({s['handle'] for s in r['voiles'][0]['sources']},{'A','B','C'})
        self.assertEqual(r['resume']['longueur_structure_couverte_par_voiles'],1.6)
        self.assertEqual(r['voiles'][0]['confiance'],'faible')
        ds=[d for d in r['doutes'] if 'Reliquat de voile' in d['motif']]
        self.assertEqual(len(ds),1)
        self.assertEqual(ds[0]['portion'],[[.8,.1005],[1,.1005]])
        cfg.write_text(json.dumps({**TEST_CONFIG,'tolerance_fusion':.00001,'recouvrement_minimal':.9}),encoding='utf-8')
        r=self.analyze(entities,config=cfg)
        self.assertEqual(r['voiles'],[])
        self.assertEqual(r['resume']['longueur_structure_couverte_par_voiles'],0)
        self.assertFalse(any('Reliquat de voile' in d['motif'] for d in r['doutes']))

    def test_fragment_final_de_cinq_mm_provenance_sans_declassement(self):
        cfg=self.root/'config.json'
        cfg.write_text(json.dumps({**TEST_CONFIG,'tolerance_fusion':.00001}),encoding='utf-8')
        entities=line('A',(0,0),(1,0))+line('B',(0,.2),(.995,.2))
        entities+=line('C',(.6,.201),(1,.201))
        r=self.analyze(entities,config=cfg)
        self.assertEqual([w['axe'] for w in r['voiles']],[[[0,.1],[.995,.1]]])
        self.assertEqual(r['voiles'][0]['handles_sources'],['A','B','C'])
        self.assertEqual({s['handle'] for s in r['voiles'][0]['sources']},{'A','B','C'})
        self.assertEqual(r['voiles'][0]['confiance'],'forte')
        self.assertNotIn('Reliquat de voile',r['voiles'][0]['motif'])
        self.assertEqual(r['resume']['longueur_structure_couverte_par_voiles'],1.99)
        self.assertFalse(any('Reliquat de voile' in d['motif'] for d in r['doutes']))

    def test_seuil_reliquat_reel_et_confiance_locale(self):
        motif='Reliquat de voile inférieur au recouvrement minimal : portion non retenue.'
        for length,loss in ((.1,True),(.01,True),(.005,False)):
            with self.subTest(length=length):
                # La face A est commune à deux voiles séparés. La perte prolonge
                # seulement celui de gauche ; le voile de droite reste fort.
                entities=line('A',(0,0),(5,0))+line('B',(0,.2),(.8,.2))
                entities+=line('C',(.9,.2),(.9+length,.2))+line('D',(3,.2),(5,.2))
                r=self.analyze(entities)
                self.assertEqual([w['axe'] for w in r['voiles']],[[[0,.1],[.8,.1]],[[3,.1],[5,.1]]])
                self.assertEqual([w['confiance'] for w in r['voiles']],
                                 ['faible' if loss else 'forte','forte'])
                self.assertNotIn(motif,r['voiles'][1]['motif'])
                ds=[d for d in r['doutes'] if d['motif']==motif]
                self.assertEqual(len(ds),int(loss))
                if loss:
                    self.assertIn(motif,r['voiles'][0]['motif'])
                    self.assertEqual(ds[0]['gravite'],'à vérifier')
                    self.assertAlmostEqual(math.dist(*ds[0]['portion']),length)
                    self.assertTrue({'A','C'}.issubset(ds[0]['handles_sources']))
                else:
                    self.assertNotIn(motif,r['voiles'][0]['motif'])

    def test_reliquat_millimetrique_apres_rejet_local_sans_declassement(self):
        r=self.analyze(self.wall(1)+line('C',(.8,.1),(.995,.1)))
        self.assertEqual([w['axe'] for w in r['voiles']],[[[0,.1],[.8,.1]]])
        self.assertEqual(r['voiles'][0]['confiance'],'forte')
        self.assertFalse(any('Reliquat de voile' in d['motif'] for d in r['doutes']))

    def test_trois_faces_signalent_mur_double(self):
        r=self.analyze(self.wall()+line('C',(0,.4),(4,.4)))
        motif='Face libre dont le vis-à-vis est déjà utilisé : mur double ou mur plus épais possible, à confirmer.'
        self.assertEqual(len(r['voiles']),1)
        self.assertEqual(r['voiles'][0]['confiance'],'faible')
        self.assertIn(motif,r['voiles'][0]['motif'])
        ds=[d for d in r['doutes'] if d['motif']==motif]
        self.assertEqual(len(ds),1)
        self.assertEqual(ds[0]['gravite'],'à vérifier')
        self.assertEqual(ds[0]['portion'],[[0,.4],[4,.4]])
        self.assertTrue({'B','C'}.issubset(ds[0]['handles_sources']))
        self.assertFalse(any('sans vis-à-vis' in d['motif'] or 'Écart non admis' in d['motif'] for d in r['doutes']))

    def bent_walls(self,points):
        entities=[]
        for i,(a,b) in enumerate(zip(points,points[1:])):
            length=math.dist(a,b); n=(-(b[1]-a[1])/length,(b[0]-a[0])/length)
            for side,sign in enumerate((-1,1)):
                entities+=line(f'F{i}_{side}',tuple(a[k]+sign*.1*n[k] for k in (0,1)),
                               tuple(b[k]+sign*.1*n[k] for k in (0,1)))
        return entities

    def test_fusion_controle_toutes_les_origines(self):
        angle=math.radians(.1)
        points=[(0,0),(50,0),(50+50*math.cos(angle),50*math.sin(angle))]
        r=self.analyze(self.bent_walls(points))
        self.assertEqual(len(r['voiles']),2)
        # Chaque raccord passe isolément ; la chaîne entière dépasse 5 mm.
        points=[(0,0),(10,0),(20,.008),(30,.024),(40,.048)]
        for i in range(len(points)-2):
            self.assertEqual(len(self.analyze(self.bent_walls(points[i:i+3]))['voiles']),1)
        r=self.analyze(self.bent_walls(points))
        self.assertGreater(len(r['voiles']),1)
        self.assertFalse(any(key.startswith('_') for w in r['voiles'] for key in w))

    def test_publication_echec_troisieme_fichier_restaure_generation(self):
        self.analyze(self.wall())
        before={p.name:p.read_bytes() for p in self.output.iterdir()}
        self.source.write_bytes(dxf(self.wall(6)))
        replace=os.replace; calls=[]
        def fail_third(source,target):
            calls.append((source,target))
            if len(calls)==3: raise OSError('échec simulé du troisième remplacement')
            return replace(source,target)
        stream=io.StringIO()
        with mock.patch('lecture_plan.outil.os.replace',side_effect=fail_third), contextlib.redirect_stderr(stream):
            code=main(['analyser',str(self.source),'--sortie',str(self.output),'--config',str(self.cfg),'--etage','Etage-test'])
        self.assertEqual(code,2)
        self.assertIn('Erreur',stream.getvalue()); self.assertNotIn('Traceback',stream.getvalue())
        self.assertEqual(before,{p.name:p.read_bytes() for p in self.output.iterdir()})

    def test_publication_initiale_echec_ne_laisse_aucun_fichier(self):
        self.source.write_bytes(dxf(self.wall()))
        replace=os.replace; count=0
        def fail_third(source,target):
            nonlocal count
            count+=1
            if count==3: raise OSError('échec simulé')
            return replace(source,target)
        with mock.patch('lecture_plan.outil.os.replace',side_effect=fail_third), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(main(['analyser',str(self.source),'--sortie',str(self.output),'--config',str(self.cfg),'--etage','Etage-test']),2)
        self.assertEqual(list(self.output.iterdir()),[])

    def test_relecture_temporaire_avant_publication(self):
        self.analyze(self.wall())
        before={p.name:p.read_bytes() for p in self.output.iterdir()}
        def fail_on_temporary(data,config=None):
            if isinstance(data,Path) and data.name.startswith('.lot1-'):
                raise ValueError('DXF temporaire invalide simulé')
            return lire_dxf(data,config)
        with mock.patch('lecture_plan.outil.lire_dxf',side_effect=fail_on_temporary), mock.patch('lecture_plan.outil.os.replace') as replace:
            with self.assertRaisesRegex(ValueError,'Publication annulée'):
                analyser(self.source,self.output,self.cfg)
            replace.assert_not_called()
        self.assertEqual(before,{p.name:p.read_bytes() for p in self.output.iterdir()})

    def test_nouvelles_tolerances_configurables(self):
        cfg=self.root/'config.json'
        for key in ('tolerance_superposition','tolerance_fusion'):
            for invalid in (0,-1,float('nan')):
                cfg.write_text(json.dumps({**TEST_CONFIG,key:invalid}),encoding='utf-8')
                with self.assertRaises(ValueError): self.analyze(self.wall(),config=cfg)
        cfg.write_text(json.dumps({**TEST_CONFIG,'tolerance_superposition':.005}),encoding='utf-8')
        entities=self.wall()+line('C',(0,.19),(4,.19))
        r=self.analyze(entities,config=cfg)
        self.assertFalse(any({'A','B'}.issubset(w['handles_sources']) for w in r['voiles']))
        angle=math.radians(.1)
        points=[(0,0),(50,0),(50+50*math.cos(angle),50*math.sin(angle))]
        cfg.write_text(json.dumps({**TEST_CONFIG,'tolerance_fusion':.05}),encoding='utf-8')
        self.assertEqual(len(self.analyze(self.bent_walls(points),config=cfg)['voiles']),1)

    def test_copies_des_faces_expliquees_longueurs_dedoublonnees(self):
        entities=[]
        for i,y in enumerate((0,.2,.23,.34)):
            entities+=line(str(i),(0,y),(5,y))
        before=self.analyze(entities)
        after=self.analyze(entities+line('C',(0,.23),(5,.23))+line('D',(0,.34),(5,.34)))
        for key in ('longueur_structure_zone_utile','longueur_structure_couverte_par_voiles',
                    'longueur_structure_expliquee_faces_3_11','part_structure_expliquee_faces_3_11'):
            self.assertEqual(before['resume'][key],after['resume'][key])

    def test_portions_courtes_comptees_et_signal_long_conserve(self):
        for length,expected in ((.03,0),(1,2)):
            r=self.analyze(line('A',(0,0),(length,0))+line('B',(0,.15),(length,.15)))
            ds=[d for d in r['doutes'] if 'Écart non admis' in d['motif']]
            self.assertEqual(len(ds),expected)
            if length==.03:
                counts=r['resume']['evenements_comptes']
                self.assertEqual(sum(n for m,n in counts.items() if 'Doute court non publié' in m),2)
                self.assertAlmostEqual(r['resume']['longueur_doutes_courts_non_publies'],.06)
        r=self.analyze(self.wall()+line('I',(10,0),(11,0)))
        self.assertTrue(any('sans vis-à-vis' in d['motif'] and 'I' in d['handles_sources'] for d in r['doutes']))
        r=self.analyze(self.wall()+line('C',(1,.1),(1.03,.1)))
        self.assertFalse(any('face intermédiaire' in d['motif'] for d in r['doutes']))
        counts=r['resume']['evenements_comptes']
        self.assertEqual(sum(n for m,n in counts.items() if 'Doute court non publié' in m and 'face intermédiaire' in m),2)
        lengths=r['resume']['longueur_doutes_courts_non_publies_par_motif']
        self.assertAlmostEqual(sum(v for m,v in lengths.items() if 'face intermédiaire' in m),.06)

    def test_doutes_copies_regroupees_et_voile_court_couvert(self):
        r=self.analyze(line('A',(0,0),(1,0))+line('B',(0,.15),(1,.15))+line('C',(0,.15),(1,.15)))
        for motif in ('Écart non admis','sans vis-à-vis'):
            ds=[d for d in r['doutes'] if motif in d['motif']]
            self.assertEqual(len(ds),2)
            self.assertTrue(any(d['handles_sources']==['B','C'] for d in ds))
        r=self.analyze(self.wall()+line('C',(1,0),(1.1,0))+line('D',(1,.2),(1.1,.2)))
        self.assertFalse(any('très court' in d['motif'] for d in r['doutes']))
        r=self.analyze(line('A',(0,0),(.1,0))+line('B',(0,.2),(.1,.2))+line('C',(.01,.2),(.11,.2)))
        ds=[d for d in r['doutes'] if 'très court' in d['motif']]
        self.assertEqual(len(ds),1)
        self.assertEqual(ds[0]['handles_sources'],['A','B','C'])

    def test_confiance_geometrique_independante_du_classement(self):
        r=self.analyze(self.wall())
        self.assertEqual(r['voiles'][0]['classement'],'à confirmer')
        self.assertEqual(r['voiles'][0]['confiance'],'forte')
        r=self.analyze(line('A',(0,0),(10,0))+line('B',(5,.2),(15,.2)))
        self.assertEqual(r['voiles'][0]['confiance'],'faible')
        self.assertIn('80 %',r['voiles'][0]['motif'])

    def test_fusion_classements_differents_confiance_preservee(self):
        entities=line('A',(0,0),(2,0))+line('B',(0,.2),(2,.2))
        entities+=line('C',(2,0),(4,0))+line('D',(2,.2),(4,.2))
        entities+=line('E',(0,.23),(2,.23),'SYN_ISOLANT')
        r=self.analyze(entities)
        self.assertEqual(len(r['voiles']),1)
        self.assertEqual(r['voiles'][0]['classement'],'à confirmer')
        self.assertEqual(r['voiles'][0]['confiance'],'forte')
        self.assertIn('recouvrement',r['voiles'][0]['motif'])

    def redent(self,decalage,angle=0,retours=True,ambigu=False,copie=False):
        """Six côtés fermables ; chaque couche dessine le même ressaut.

        Les coins éloignés ont leurs axes déjà raccordés afin que la fermeture
        du réseau ne dépende que du retour étudié.
        """
        c,s=math.cos(math.radians(angle)),math.sin(math.radians(angle))
        def transform(p):
            return (c*p[0]-s*p[1],s*p[0]+c*p[1])
        def trait(handle,a,b,layer='SYN_STRUCTURE'):
            return line(handle,transform(a),transform(b),layer)
        entities=[]
        for index,t in enumerate((0,.2,-.03,-.14)):
            entities+=trait(f'A{index}',(0,t),(4+t,t))
            entities+=trait(f'B{index}',(4+t,-decalage+t),(8,-decalage+t))
            if retours:
                entities+=trait(f'R{index}',(4+t,t),(4+t,-decalage+t))
        for index,t in enumerate((-.1,.1)):
            entities+=trait(f'C{index}',(8+t,-decalage+.1),(8+t,4))
            entities+=trait(f'D{index}',(0,4+t),(8,4+t))
            entities+=trait(f'E{index}',(t,.1),(t,4))
        entities+=trait('IC',(8.13,-decalage+.1),(8.13,4),'SYN_ISOLANT')
        entities+=trait('ID',(0,4.13),(8,4.13),'SYN_ISOLANT')
        entities+=trait('IE',(-.13,.1),(-.13,4),'SYN_ISOLANT')
        if ambigu:
            # Trait intermédiaire connecté aux faces des deux façades : aucun
            # choix de deux faces voisines d'épaisseur admise n'est possible.
            entities+=trait('RX',(4.1,.2),(4.1,-decalage))
        if copie:
            entities+=trait('RC',(4.2,-decalage+.2),(4.2,.2))
            entities+=trait('RD',(4,-decalage),(4,0))
            entities+=trait('RI',(3.97,-decalage-.03),(3.97,-.03))
        return entities,transform

    def verifier_redent(self,decalage,angle=0,copie=False):
        entities,transform=self.redent(decalage,angle,copie=copie)
        result=self.analyze(entities)
        returns=[w for w in result['voiles'] if 'R0' in w['handles_sources'] and 'R1' in w['handles_sources']]
        self.assertEqual(len(returns),1)
        wall=returns[0]
        self.assertAlmostEqual(wall['longueur'],decalage,places=7)
        self.assertAlmostEqual(wall['epaisseur'],.2,places=7)
        self.assertEqual(wall['classement'],'extérieur')
        expected=[transform((4.1,.1)),transform((4.1,-decalage+.1))]
        for p in expected:
            self.assertLess(min(math.dist(p,q) for q in wall['axe']),1e-7)
        if copie: self.assertTrue({'RC','RD'} <= set(wall['handles_sources']))
        self.assertFalse(any('Retour de décrochement non reconnu' in d['motif'] for d in result['doutes']))
        self.assertEqual(len(result['voiles']),6)
        # Graphe réellement fermé et connexe, et pas seulement présence d'un
        # segment perpendiculaire : chaque sommet a deux arêtes incidentes.
        graph={}
        for w in result['voiles']:
            self.assertEqual(w['classement'],'extérieur')
            a,b=[tuple(round(v,7) for v in p) for p in w['axe']]
            graph.setdefault(a,[]).append(b); graph.setdefault(b,[]).append(a)
        self.assertTrue(all(len(neighbours)==2 for neighbours in graph.values()))
        seen=set(); pending=[next(iter(graph))]
        while pending:
            p=pending.pop()
            if p in seen: continue
            seen.add(p); pending.extend(graph[p])
        self.assertEqual(len(seen),len(graph))

    def test_redent_multicouche_050_reseau_ferme(self):
        self.verifier_redent(.50)

    def test_redent_multicouche_155_reseau_ferme(self):
        self.verifier_redent(1.55)

    def test_redent_ajoute_si_recouvrement_initial_trop_court(self):
        self.verifier_redent(.45)

    def test_redent_oblique_et_face_dupliquee(self):
        self.verifier_redent(.50,angle=37,copie=True)

    def test_redent_faces_ambigues_doute_sans_voile(self):
        entities,_=self.redent(.50,ambigu=True)
        result=self.analyze(entities)
        self.assertFalse(any(any(h.startswith('R') for h in w['handles_sources']) for w in result['voiles']))
        doubts=[d for d in result['doutes'] if 'Retour de décrochement non reconnu' in d['motif']]
        self.assertEqual(len(doubts),1)
        self.assertIsNotNone(doubts[0]['position'])
        self.assertTrue({'R0','R1','RX'} <= set(doubts[0]['handles_sources']))
        self.assertTrue(doubts[0]['sources'])

    def test_redent_ambigu_conserve_voiles_et_facades(self):
        entities,_=self.redent(1.55)
        # Le lecteur historique conserve deux portions de retour de part et
        # d'autre de ce trait intermédiaire ; le nouveau doute ne les efface pas.
        entities+=line('RX',(4.1,-.8),(4.1,-.7))
        result=self.analyze(entities)
        returns=[w for w in result['voiles'] if {'R0','R1'} <= set(w['handles_sources'])]
        # D-075 : les portions et les façades vont jusqu'au croisement de leurs axes.
        self.assertEqual(sorted(w['axe'] for w in returns),
                         [[[4.1,-1.45],[4.1,-.8]],[[4.1,-.7],[4.1,.1]]])
        facades={h:w for w in result['voiles'] for h in ('A0','B0') if h in w['handles_sources']}
        self.assertEqual(facades['A0']['axe'],[[0,.1],[4.1,.1]])
        self.assertEqual(facades['B0']['axe'],[[4.1,-1.45],[8,-1.45]])
        doubts=[d for d in result['doutes'] if d['motif'].startswith('Retour de décrochement non reconnu')]
        self.assertEqual(len(doubts),1)
        self.assertTrue({'R0','R1','RX'} <= set(doubts[0]['handles_sources']))

    def test_redent_trait_isole_meme_duplique_sans_doute_nouveau(self):
        entities,_=self.redent(.50,retours=False)
        before=self.analyze(entities)
        entities+=line('R0',(4,0),(4,-.5))
        for extra in ([],line('RC',(4,-.5),(4,0))):
            with self.subTest(copie=bool(extra)):
                result=self.analyze(entities+extra)
                self.assertEqual(result['voiles'],before['voiles'])
                self.assertFalse(any(d['motif'].startswith('Retour de décrochement non reconnu') for d in result['doutes']))

    def test_redent_multicouche_deux_faces_et_isolant_dupliques(self):
        self.verifier_redent(1.55,copie=True)

    def test_redent_trait_isole_ne_bloque_pas_un_vrai_retour(self):
        entities,_=self.redent(1.55)
        entities+=line('F0',(4,-3),(8,-3))+line('F1',(4,-2.8),(8,-2.8))
        # Ce seul trait relie A à F et partage le bout de A avec le vrai
        # retour A/B : sa proposition isolée ne doit pas créer de conflit.
        entities+=line('T',(4,0),(4,-3))
        result=self.analyze(entities)
        returns=[w for w in result['voiles'] if {'R0','R1'} <= set(w['handles_sources'])]
        self.assertEqual(len(returns),1)
        self.assertEqual(returns[0]['axe'],[[4.1,-1.45],[4.1,.1]])
        self.assertFalse(any(d['motif'].startswith('Retour de décrochement non reconnu') for d in result['doutes']))

    def test_redent_prefere_epaisseur_commune_des_facades(self):
        entities=line('A0',(0,0),(4.2,0))+line('A1',(0,.2),(4,.2))
        entities+=line('B0',(3.84,1.5),(8,1.5))+line('B1',(4,1.7),(8,1.7))
        # Deux paires voisines admises : 16 cm et 20 cm. Seule la seconde
        # prolonge l'épaisseur commune des deux façades.
        entities+=line('R0',(3.84,0),(3.84,1.5))+line('R1',(4,0),(4,1.5))
        entities+=line('R2',(4.2,0),(4.2,1.7))+line('RC',(4.2,1.7),(4.2,0))
        result=self.analyze(entities)
        returns=[w for w in result['voiles'] if any(h.startswith('R') for h in w['handles_sources'])]
        self.assertEqual(len(returns),1)
        self.assertEqual(returns[0]['epaisseur'],.2)
        self.assertEqual(returns[0]['axe'],[[4.1,.1],[4.1,1.6]])
        self.assertTrue({'R1','R2','RC'} <= set(returns[0]['handles_sources']))
        self.assertFalse(any(d['motif'].startswith('Retour de décrochement non reconnu') for d in result['doutes']))

    def test_redent_copie_partielle_ne_tronque_pas_voile_continu(self):
        entities,_=self.redent(1.55)
        entities+=line('RL0',(4,-1.55),(4,5))+line('RL1',(4.2,-1.35),(4.2,5.2))
        result=self.analyze(entities)
        continuous=[w for w in result['voiles'] if {'RL0','RL1'} <= set(w['handles_sources'])]
        self.assertEqual(len(continuous),1)
        # D-075 : le bas du voile continu, au nu de B, rejoint l'axe de B.
        self.assertEqual(continuous[0]['axe'],[[4.1,-1.45],[4.1,5]])
        self.assertEqual(continuous[0]['longueur'],6.45)
        doubts=[d for d in result['doutes'] if d['motif'].startswith('Retour de décrochement non reconnu')]
        # Le manque de 10 cm est la demi-épaisseur de la façade : le voile
        # continu est conservé, mais il porte désormais le raccord sans doute.
        self.assertEqual(doubts,[])
        self.assertTrue({'R0','R1','RL0','RL1'} <= set(continuous[0]['handles_sources']))
        facades={h:w for w in result['voiles'] for h in ('A0','B0') if h in w['handles_sources']}
        self.assertEqual(facades['A0']['axe'],[[0,.1],[4.1,.1]])
        self.assertEqual(facades['B0']['axe'],[[4.1,-1.45],[8,-1.45]])

    def verifier_aucune_superposition_orthogonale(self,result):
        """Contrôler toutes les paires des montages horizontaux/verticaux."""
        tolerance=result['configuration']['tolerance_superposition']
        walls=result['voiles']
        for wall in walls:
            a,b=wall['axe']
            self.assertTrue(abs(a[0]-b[0])<1e-8 or abs(a[1]-b[1])<1e-8)
        for first,second in itertools.combinations(walls,2):
            for lateral,axial in ((0,1),(1,0)):
                points=first['axe']+second['axe']
                if max(p[lateral] for p in points)-min(p[lateral] for p in points)>tolerance+1e-8:
                    continue
                lo,hi=sorted(p[axial] for p in first['axe'])
                left,right=sorted(p[axial] for p in second['axe'])
                self.assertLessEqual(min(hi,right)-max(lo,left),tolerance+1e-8,
                                     (first['axe'],second['axe']))

    def test_redent_ne_superpose_pas_retour_au_voile_fusionne(self):
        entities,_=self.redent(1.55)
        entities+=line('P0',(4,0),(4,5))+line('P1',(4.2,0),(4.2,5.2))
        result=self.analyze(entities)
        continuous=[w for w in result['voiles'] if all(abs(p[0]-4.1)<1e-8 for p in w['axe'])]
        self.assertEqual(len(continuous),1)
        self.assertEqual(continuous[0]['axe'],[[4.1,-1.45],[4.1,5]])  # D-075 : axe de B.
        self.assertTrue({'R0','R1','P0','P1'} <= set(continuous[0]['handles_sources']))
        self.verifier_aucune_superposition_orthogonale(result)
        doubts=[d for d in result['doutes'] if d['motif'].startswith('Retour de décrochement non reconnu')]
        # Le retour dépasse de 10 cm en bas : ce cas entre dans la nouvelle
        # marge d'une demi-épaisseur, sans modifier le voile fusionné.
        self.assertEqual(doubts,[])
        facades={h:w for w in result['voiles'] for h in ('A0','B0') if h in w['handles_sources']}
        self.assertEqual(facades['A0']['axe'],[[0,.1],[4.1,.1]])
        self.assertEqual(facades['B0']['axe'],[[4.1,-1.45],[8,-1.45]])

    def test_redent_recouvrement_au_nu_ou_complet_sans_doute(self):
        # Les faces longues portent les copies du retour. Dans le premier
        # cas, il manque une demi-épaisseur ; les deux cas sont couverts.
        # D-075 : arrêté au nu de B (-1,35), le voile rejoint l'axe de B (-1,45).
        for bottom0,bottom1,expected_bottom in ((-1.55,-1.35,-1.45),(-3,-3,-3)):
            with self.subTest(bas_du_voile=expected_bottom):
                entities,_=self.redent(1.55)
                entities+=line('L0',(4,bottom0),(4,5))+line('L1',(4.2,bottom1),(4.2,5.2))
                result=self.analyze(entities)
                continuous=[w for w in result['voiles'] if all(abs(p[0]-4.1)<1e-8 for p in w['axe'])]
                self.assertEqual(len(continuous),1)
                self.assertEqual(continuous[0]['axe'],[[4.1,expected_bottom],[4.1,5]])
                self.assertAlmostEqual(continuous[0]['longueur'],5-expected_bottom)
                self.verifier_aucune_superposition_orthogonale(result)
                doubts=[d for d in result['doutes'] if d['motif'].startswith('Retour de décrochement non reconnu')]
                self.assertEqual(doubts,[])
                self.assertTrue({'R0','R1','L0','L1'} <= set(continuous[0]['handles_sources']))
                facades={h:w for w in result['voiles'] for h in ('A0','B0') if h in w['handles_sources']}
                self.assertEqual(facades['A0']['axe'],[[0,.1],[4.1,.1]])
                self.assertEqual(facades['B0']['axe'],[[4.1,-1.45],[8,-1.45]])

    def test_redent_voile_continu_aux_nus_reseau_ferme(self):
        from lecture_plan.sols import anneaux_voiles
        entities,_=self.redent(1.55)
        # Le voile traverse A et s'arrête aux nus de B et D. Il ferme les
        # deux parties du réseau avec les raccords aux demi-épaisseurs.
        entities+=line('P0',(4,0),(4,3.9))+line('P1',(4.2,0),(4.2,4.1))
        result=self.analyze(entities)
        continuous=[w for w in result['voiles'] if all(abs(p[0]-4.1)<1e-8 for p in w['axe'])]
        self.assertEqual(len(continuous),1)
        # D-075 : arrêté aux nus de B et D, le voile rejoint leurs axes.
        self.assertEqual(continuous[0]['axe'],[[4.1,-1.45],[4.1,4]])
        self.assertAlmostEqual(continuous[0]['longueur'],5.45)
        self.assertTrue({'R0','R1','P0','P1'} <= set(continuous[0]['handles_sources']))
        self.assertFalse(any(d['motif'].startswith('Retour de décrochement non reconnu') for d in result['doutes']))
        facades={h:w for w in result['voiles'] for h in ('A0','B0') if h in w['handles_sources']}
        self.assertEqual(facades['A0']['axe'],[[0,.1],[4.1,.1]])
        self.assertEqual(facades['B0']['axe'],[[4.1,-1.45],[8,-1.45]])
        self.verifier_aucune_superposition_orthogonale(result)
        self.assertEqual(len(result['voiles']),6)
        rings=anneaux_voiles(result['voiles'])
        self.assertEqual(len(rings),2)
        self.assertEqual({ident for _,ids,_ in rings for ident in ids},
                         {w['id'] for w in result['voiles']})
        self.assertTrue(all(continuous[0]['id'] in ids for _,ids,_ in rings))
        # Le calcul des anneaux ne doit pas avoir prolongé le voile publié.
        self.assertEqual(continuous[0]['axe'],[[4.1,-1.45],[4.1,4]])

    def test_redent_recouvrement_au_dela_marge_doute_sans_prolongement(self):
        entities,_=self.redent(.45)
        # Le vis-à-vis initial de 25 cm est sous le seuil. Le voile continu
        # commence à +2 cm : il manque 37 cm au retour, bien au-delà de 10 cm.
        entities+=line('P0',(4,.02),(4,5))+line('P1',(4.2,.02),(4.2,5.2))
        result=self.analyze(entities)
        continuous=[w for w in result['voiles'] if all(abs(p[0]-4.1)<1e-8 for p in w['axe'])]
        self.assertEqual(len(continuous),1)
        self.assertEqual(continuous[0]['axe'],[[4.1,.02],[4.1,5]])
        self.verifier_aucune_superposition_orthogonale(result)
        doubts=[d for d in result['doutes'] if d['motif'].startswith('Retour de décrochement non reconnu')]
        self.assertEqual(len(doubts),1)
        self.assertIn('recouvrement partiel',doubts[0]['motif'])
        self.assertTrue({'R0','R1','P0','P1'} <= set(doubts[0]['handles_sources']))
        self.assertTrue({'R0','R1','P0','P1'} <= {s['handle'] for s in doubts[0]['sources']})
        facades={h:w for w in result['voiles'] for h in ('A0','B0') if h in w['handles_sources']}
        # D-075 : A s'arrête au nu du voile continu, dans son étendue : raccord en T à son axe.
        # B reste au nu : sa projection est hors de l'étendue du voile continu.
        self.assertEqual(facades['A0']['axe'],[[0,.1],[4.1,.1]])
        self.assertEqual(facades['B0']['axe'],[[4.2,-.35],[8,-.35]])

    def test_redent_sans_traits_aucun_raccord_invente(self):
        entities,_=self.redent(.50,retours=False)
        result=self.analyze(entities)
        self.assertEqual(len(result['voiles']),5)
        self.assertFalse(any('décrochement' in d['motif'] for d in result['doutes']))

    def test_facade_droite_multicouche_inchangee(self):
        entities=[]
        for index,t in enumerate((0,.2,.23,.34)):
            entities+=line(f'F{index}',(0,t),(4,t))
        result=self.analyze(entities)
        self.assertEqual(len(result['voiles']),1)
        wall=result['voiles'][0]
        self.assertEqual(wall['axe'],[[0,.1],[4,.1]])
        self.assertEqual(wall['epaisseur'],.2)
        self.assertEqual(wall['classement'],'extérieur')
        self.assertEqual(wall['confiance'],'forte')
        self.assertEqual(wall['handles_sources'],['F0','F1'])
        self.assertEqual(result['joints'],[])
        self.assertEqual(result['cages'],[])
        self.assertEqual(result['doutes'],[])

    def test_redent_preserve_les_elements_eloignes(self):
        other=line('Z0',(20,0),(24,0))+line('Z1',(20,.2),(24,.2))
        other+=line('Z2',(30,0),(34,0))+line('Z3',(30,.15),(34,.15))
        other+=entity('TEXT','ZJ',[(10,22),(20,1),(1,'JD')])
        without,_=self.redent(.50,retours=False)
        with_return,_=self.redent(.50)
        before=self.analyze(without+other)
        after=self.analyze(with_return+other)
        def distant(result):
            # Les identifiants sont renumérotés par tri ; comparer la géométrie,
            # les sources et les diagnostics, sans confondre ID et contenu.
            walls=[{k:v for k,v in w.items() if k!='id'} for w in result['voiles'] if w['axe'][0][0]>=20]
            doubts=[{k:v for k,v in d.items() if k!='id'} for d in result['doutes']
                    if d['position'] and d['position'][0]>=20]
            joints=[{k:v for k,v in j.items() if k not in ('id','voiles_proches','voiles_joint_proposes','voiles_coupes')}
                    for j in result['joints'] if j['position'][0]>=20]
            return walls,doubts,joints
        self.assertEqual(distant(before),distant(after))

    # D-075 : une extrémité arrêtée au nu d'un voile non parallèle va jusqu'à son axe.
    def voile_par_handle(self,result,handle):
        walls=[w for w in result['voiles'] if handle in w['handles_sources']]
        self.assertEqual(len(walls),1,handle)
        return walls[0]

    def test_raccord_axe_en_t_et_sorties(self):
        entities=line('B0',(0,0),(8,0))+line('B1',(0,.2),(8,.2))
        entities+=line('A0',(3.9,.2),(3.9,4))+line('A1',(4.1,.2),(4.1,4))
        result=self.analyze(entities)
        self.assertEqual(len(result['voiles']),2)
        tee=self.voile_par_handle(result,'A0'); facade=self.voile_par_handle(result,'B0')
        # Le bas rejoint l'axe de B ; le haut, libre, ne bouge pas.
        self.assertEqual(sorted(tee['axe']),[[4,.1],[4,4]])
        self.assertAlmostEqual(tee['longueur'],3.9)
        self.assertIn("Raccord d'axe à axe",tee['motif'])
        self.assertEqual(facade['axe'],[[0,.1],[8,.1]])
        self.assertNotIn("Raccord d'axe",facade['motif'])
        self.assertFalse(any('Raccord' in d['motif'] for d in result['doutes']))
        # Liste, DXF de vérification et brouillon reprennent l'axe prolongé.
        rows=list(csv.DictReader(io.StringIO((self.output/'liste_verification.csv').read_bytes().decode('utf-8-sig')),delimiter=';'))
        row=next(r for r in rows if r['id']==tee['id'])
        self.assertEqual(sorted([(float(row['x1']),float(row['y1'])),(float(row['x2']),float(row['y2']))]),[(4,.1),(4,4)])
        self.assertAlmostEqual(float(row['longueur']),3.9)
        axes=[sorted((s['a'],s['b'])) for s in lire_dxf(self.output/'verification.dxf')['segments'] if s['calque']=='LOT1_VOILE_AXE']
        self.assertIn([(4,.1),(4,4)],axes)
        fiche=json.loads((self.output/'fiche_brouillon.json').read_text(encoding='utf-8'))
        self.assertEqual(sorted(next(w for w in fiche['voiles'] if w['id']==tee['id'])['axe']),[[4,.1],[4,4]])

    def test_raccord_axe_angle_mutuel_independant_de_l_ordre(self):
        pieces=[line('B0',(0,0),(3.8,0)),line('B1',(0,.2),(3.8,.2)),
                line('A0',(3.8,.2),(3.8,4)),line('A1',(4,.2),(4,4))]
        results=[]
        for order in (pieces,pieces[::-1],pieces[2:]+pieces[:2],[pieces[1],pieces[3],pieces[0],pieces[2]]):
            with self.subTest(ordre=[p[1][1] for p in order]):
                result=self.analyze(sum(order,[]))
                horizontal=self.voile_par_handle(result,'B0'); vertical=self.voile_par_handle(result,'A0')
                corner=[3.9,.1]
                self.assertIn(corner,horizontal['axe']); self.assertIn(corner,vertical['axe'])
                self.assertEqual(sorted(horizontal['axe']),[[0,.1],corner])
                self.assertEqual(sorted(vertical['axe']),[corner,[3.9,4]])
                results.append(result['voiles'])
        self.assertTrue(all(r==results[0] for r in results))

    def test_raccord_axe_oblique(self):
        # Voile à 60° dont l'axe s'arrête au nu de B (bout coupé d'équerre).
        u=(math.cos(math.radians(60)),math.sin(math.radians(60))); n=(-u[1],u[0])
        start=(4,.2); end=(4+3*u[0],.2+3*u[1])
        entities=line('B0',(0,0),(8,0))+line('B1',(0,.2),(8,.2))
        for handle,sign in (('O0',1),('O1',-1)):
            entities+=line(handle,*[(p[0]+sign*.1*n[0],p[1]+sign*.1*n[1]) for p in (start,end)])
        result=self.analyze(entities)
        oblique=self.voile_par_handle(result,'O0')
        expected=(4-.1/math.tan(math.radians(60)),.1)
        low=min(oblique['axe'],key=lambda p:p[1]); high=max(oblique['axe'],key=lambda p:p[1])
        self.assertLess(math.dist(low,expected),1e-7)
        self.assertLess(math.dist(high,end),1e-7)
        self.assertAlmostEqual(oblique['longueur'],3+.1/math.sin(math.radians(60)),places=7)
        self.assertEqual(self.voile_par_handle(result,'B0')['axe'],[[0,.1],[8,.1]])

    def test_raccord_axe_extremites_libre_ou_deja_a_l_axe_inchangees(self):
        entities=line('B0',(0,0),(8,0))+line('B1',(0,.2),(8,.2))
        # A : bout libre à 5 cm du nu (pas à une demi-épaisseur). C : déjà à l'axe de B.
        entities+=line('A0',(1.9,.25),(1.9,3))+line('A1',(2.1,.25),(2.1,3))
        entities+=line('C0',(5.9,.1),(5.9,3))+line('C1',(6.1,.1),(6.1,3))
        result=self.analyze(entities)
        self.assertEqual(sorted(self.voile_par_handle(result,'A0')['axe']),[[2,.25],[2,3]])
        self.assertEqual(sorted(self.voile_par_handle(result,'C0')['axe']),[[6,.1],[6,3]])
        self.assertEqual(self.voile_par_handle(result,'B0')['axe'],[[0,.1],[8,.1]])
        self.assertFalse(any("Raccord d'axe" in w['motif'] for w in result['voiles']))

    def test_raccord_axe_deja_sur_axe_et_au_nu_d_un_tiers(self):
        from lecture_plan import outil
        axes = [('A', [(-3,0),(0,0)]), ('B', [(0,0),(0,3)]),
                ('C', [(.1,-3),(.1,0)])]
        for ordre in itertools.permutations(axes):
            with self.subTest(ordre=[ident for ident,_ in ordre]):
                walls = [{'id': ident, 'axe': list(axe), 'epaisseur': .2,
                          'longueur': math.dist(*axe), 'motif': ''} for ident,axe in ordre]
                ambiguous = outil.raccorder_axes(walls, outil.configuration(self.cfg))
                self.assertEqual(next(w for w in walls if w['id']=='A')['axe'],
                                 [(-3,0),(0,0)])
                self.assertEqual(ambiguous, [])

    def test_raccord_axe_en_face_d_une_ouverture_inchange(self):
        # B s'arrête à 3,85 : l'axe de A (x = 4) est à 15 cm de son bout, au-delà de la
        # demi-épaisseur de A plus la tolérance. A est en face de l'ouverture.
        entities=line('B0',(0,0),(3.85,0))+line('B1',(0,.2),(3.85,.2))
        entities+=line('D0',(5,0),(8,0))+line('D1',(5,.2),(8,.2))
        entities+=line('A0',(3.9,.2),(3.9,4))+line('A1',(4.1,.2),(4.1,4))
        default=self.root/'baies.json'
        default.write_text(json.dumps({k:v for k,v in TEST_CONFIG.items() if k!='longueur_max_baie'}),encoding='utf-8')
        for config in (self.cfg,default):
            with self.subTest(config=config.name):
                result=self.analyze(entities,config=config)
                self.assertEqual(sorted(self.voile_par_handle(result,'A0')['axe']),[[4,.2],[4,4]])
                self.assertFalse(any("Raccord d'axe" in w['motif'] for w in result['voiles']))

    def test_raccord_axe_deux_candidats_doute_sans_prolongement(self):
        # Le bout de A est au nu de B (horizontal) et de C (à 45°) : deux points de raccord.
        entities=line('B0',(0,0),(3.95,0))+line('B1',(0,.2),(3.95,.2))
        entities+=line('A0',(3.9,.2),(3.9,4))+line('A1',(4.1,.2),(4.1,4))
        c=math.sqrt(.5); tip=(4,.2-.1/c); base=(tip[0]-3*c,tip[1]-3*c)
        for handle,sign in (('C0',1),('C1',-1)):
            entities+=line(handle,*[(p[0]-sign*.1*c,p[1]+sign*.1*c) for p in (base,tip)])
        default=self.root/'baies.json'
        default.write_text(json.dumps({k:v for k,v in TEST_CONFIG.items() if k!='longueur_max_baie'}),encoding='utf-8')
        for config in (self.cfg,default):
            with self.subTest(config=config.name):
                result=self.analyze(entities,config=config)
                tee=self.voile_par_handle(result,'A0')
                self.assertEqual(sorted(tee['axe']),[[4,.2],[4,4]])
                self.assertNotIn("Raccord d'axe à axe",tee['motif'])
                doubts=[d for d in result['doutes'] if d['motif'].startswith("Raccord d'axe ambigu")]
                self.assertEqual(len(doubts),1)
                others=sorted(self.voile_par_handle(result,h)['id'] for h in ('B0','C0'))
                self.assertEqual(doubts[0]['voiles'],[tee['id']]+others)
                for ident in [tee['id']]+others: self.assertIn(ident,doubts[0]['motif'])
                self.assertEqual(doubts[0]['gravite'],'à vérifier')
                self.assertEqual(doubts[0]['position'],[4,.2])
                self.assertTrue({'A0','B0','C0'} <= set(doubts[0]['handles_sources']))

    # Correction 1 de D-075 : le raccord se fait après la fusion des baies.
    def avant_et_apres_raccord(self,entities):
        """Analyse avec la configuration par défaut des baies, sans puis avec le raccord d'axe à axe."""
        import lecture_plan.outil as outil
        config=self.root/'baies.json'
        config.write_text(json.dumps({k:v for k,v in TEST_CONFIG.items() if k!='longueur_max_baie'}),encoding='utf-8')
        with mock.patch.object(outil,'raccorder_axes',lambda walls,cfg:[]):
            before=self.analyze(entities,config=config)
        return before,self.analyze(entities,config=config)

    def test_raccord_apres_fusion_voile_traversant_en_deux_morceaux(self):
        # La face basse de B est continue ; la face haute s'interrompt sous le voile en T.
        entities=line('B0',(0,0),(8,0))+line('B1',(0,.2),(3.9,.2))+line('B2',(4.1,.2),(8,.2))
        entities+=line('A0',(3.9,.2),(3.9,4))+line('A1',(4.1,.2),(4.1,4))
        before,after=self.avant_et_apres_raccord(entities)
        self.assertEqual(len(before['voiles']),2); self.assertEqual(len(after['voiles']),2)
        crossing=self.voile_par_handle(after,'B1')
        self.assertEqual(crossing,self.voile_par_handle(before,'B1'))
        self.assertEqual(crossing['axe'],[[0,.1],[8,.1]])
        self.assertTrue({'B1','B2'} <= set(crossing['handles_sources']))
        self.assertEqual(crossing['baies'],[{'debut':[3.9,.1],'fin':[4.1,.1]}])
        # Le voile en T rejoint l'axe du voile réuni, même face à la petite baie sous lui.
        self.assertEqual(sorted(self.voile_par_handle(before,'A0')['axe']),[[4,.2],[4,4]])
        tee=self.voile_par_handle(after,'A0')
        self.assertEqual(sorted(tee['axe']),[[4,.1],[4,4]])
        self.assertIn("Raccord d'axe à axe",tee['motif'])
        self.assertFalse(any(d['motif'].startswith("Raccord d'axe ambigu") for d in after['doutes']))

    def test_raccord_apres_fusion_voile_de_joint_en_deux_morceaux(self):
        entities=line('F0',(0,0),(8,0))+line('F1',(0,.2),(8,.2))
        entities+=line('G0',(0,6),(8,6))+line('G1',(0,6.2),(8,6.2))
        # Voile de joint : face gauche continue, face droite interrompue par un voile en T.
        entities+=line('J0',(3.9,.2),(3.9,6))+line('J1',(4.1,.2),(4.1,2.9))+line('J2',(4.1,3.1),(4.1,6))
        entities+=line('T0',(4.1,2.9),(5,2.9))+line('T1',(4.1,3.1),(5,3.1))
        entities+=entity('TEXT','JD',[(10,4),(20,1.7),(1,'JD')])
        before,after=self.avant_et_apres_raccord(entities)
        self.assertEqual(len(after['voiles']),len(before['voiles']))
        def handles(result,ids):
            by_id={w['id']:w for w in result['voiles']}
            return sorted(tuple(by_id[i]['handles_sources']) for i in ids)
        self.assertEqual(len(after['joints']),1); self.assertEqual(len(before['joints']),1)
        for key in ('voiles_joint_proposes','voiles_coupes'):
            self.assertEqual(handles(after,after['joints'][0][key]),handles(before,before['joints'][0][key]))
        self.assertEqual(after['joints'][0]['trace'],before['joints'][0]['trace'])
        self.assertEqual(sorted(after['joints'][0]['trace']),[[4,.1],[4,6.1]])
        self.assertEqual(after['joints'][0]['trace_non_bornee'],False)
        # Les deux morceaux du joint et le voile en T se rejoignent sur leurs axes.
        for handle in ('J1','J2','T0'):
            self.assertIn([4,3],self.voile_par_handle(after,handle)['axe'])

    def test_raccord_apres_fusion_croisement_en_x(self):
        vertical=line('V0',(3.9,-4),(3.9,0))+line('V1',(4.1,-4),(4.1,0))
        vertical+=line('V2',(3.9,.2),(3.9,4))+line('V3',(4.1,.2),(4.1,4))
        cases={'traversant_continu':line('H0',(0,0),(8,0))+line('H1',(0,.2),(8,.2)),
               'quatre_bras':line('H0',(0,0),(3.9,0))+line('H1',(0,.2),(3.9,.2))+
                             line('H2',(4.1,0),(8,0))+line('H3',(4.1,.2),(8,.2))}
        for name,horizontal in cases.items():
            with self.subTest(cas=name):
                before,after=self.avant_et_apres_raccord(horizontal+vertical)
                self.assertEqual(len(before['voiles']),3); self.assertEqual(len(after['voiles']),3)
                self.assertEqual(self.voile_par_handle(after,'H0'),self.voile_par_handle(before,'H0'))
                # Les deux bras verticaux, arrêtés aux nus du voile horizontal, se rejoignent sur son axe.
                self.assertEqual(sorted(self.voile_par_handle(after,'V0')['axe']),[[4,-4],[4,.1]])
                self.assertEqual(sorted(self.voile_par_handle(after,'V2')['axe']),[[4,.1],[4,4]])


if __name__=='__main__': unittest.main()
