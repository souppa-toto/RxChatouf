"""Reprise v2 : baies, cages, limites et joints ; aucun calcul de sol."""
import contextlib
import copy
import csv
import io
import json
import math
from pathlib import Path
import tempfile
import unittest
from test_lecture_plan import dxf, line, entity, TEST_CONFIG
from lecture_plan.outil import analyser, main, configuration, grouper_doutes, lire_dxf, classer_bords_cages
from lecture_plan.sols import fusionner_baies, proposer_cages, proposer_limites, enrichir_joints, actualiser_joints


def voile(ident,a,b):
    return {'id':ident,'axe':[a,b],'longueur':math.dist(a,b),'epaisseur':.2,
            'classement':'à confirmer','confiance':'forte','motif':'Synthétique',
            'handles_sources':[ident],'sources':[]}


def anneau(width=3,height=2.5):
    points=[(0,0),(width,0),(width,height),(0,height)]
    return [voile(f'V{i}',p,points[(i+1)%4]) for i,p in enumerate(points)]


def anneau_ouvert(gap=.9):
    walls=anneau()
    # Quatre voiles, porte en bout du côté inférieur.
    walls[0]=voile('V0',(gap,0),(3,0))
    return walls


class RepriseTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
        self.root=Path(temp.name); (self.root/'in').mkdir()
        self.source=self.root/'in'/'plan.dxf'; self.output=self.root/'out'
        self.cfg=self.root/'config.json'
        self.cfg.write_text(json.dumps({**TEST_CONFIG,'longueur_max_baie':3.5}),encoding='utf-8')
        self.config=configuration(self.cfg)

    def test_fusion_baie_et_refus(self):
        for gap,count in ((2,1),(4,2)):
            walls=[voile('A',(0,0),(3,0)),voile('B',(3+gap,0),(6+gap,0))]
            original=copy.deepcopy(walls)
            result,doubts=fusionner_baies(walls,[],self.config)
            self.assertEqual(len(result),count); self.assertEqual(walls,original)
            if count==1:
                self.assertEqual(result[0]['baies'],[{'debut':(3,0),'fin':(5,0)}])
                self.assertAlmostEqual(result[0]['longueur'],8)
                self.assertEqual(doubts[0]['motif'],'Baie supposée : voiles alignés réunis')
        walls=[voile('A',(0,0),(3,0)),voile('B',(5,0),(8,0))]
        joint={'trace':[(4,-2),(4,2)],'voiles_coupes':[]}
        self.assertEqual(len(fusionner_baies(walls,[joint],self.config)[0]),2)
        crossing=voile('C',(4,-2),(4,2))
        self.assertEqual(len(fusionner_baies(walls+[crossing],[],self.config)[0]),3)

    def test_fusion_chaines_deterministe(self):
        walls=[voile('A',(0,0),(2,0)),voile('B',(3,0),(5,0)),voile('C',(6,0),(8,0))]
        result,_=fusionner_baies(walls,[],self.config)
        self.assertEqual(len(result),1); self.assertEqual(len(result[0]['baies']),2)
        self.assertEqual(result,fusionner_baies(list(reversed(walls)),[],self.config)[0])

    def test_jd_sans_trace_empeche_fusion(self):
        walls=[voile('A',(0,0),(3,0)),voile('B',(5,0),(8,0))]
        for w in walls: w['classement']='extérieur'
        joints=enrichir_joints(walls,[{'id':'J0001','position':(4,0),'handles_sources':['JD']}],
                              {**self.config,'distance_joint':.5})
        self.assertIsNone(joints[0]['trace'])
        self.assertEqual(joints[0]['voiles_coupes'],[])
        result,doubts=fusionner_baies(walls,joints,self.config)
        self.assertEqual(len(result),2); self.assertEqual(doubts,[])
        # La proximité du repère prime aussi sur une trace éloignée.
        for thickness,distance,expected in ((.2,.49,2),(.2,.51,1),(.7,.69,2),(.7,.71,1)):
            candidates=[dict(w,epaisseur=thickness) for w in walls]
            joint={'id':'J0001','position':(4,distance),'trace':[(20,0),(20,3)]}
            self.assertEqual(len(fusionner_baies(candidates,[joint],self.config)[0]),expected)

    def test_cage_facade_continue_portions_et_csv(self):
        entities=[]
        for i,y in enumerate((0,.2,.23,.34)):
            entities+=line(f'F{i}',(0,y),(20,y))
        walls=[voile('A',(4,.1),(4,2.6)),voile('B',(4,2.6),(7,2.6)),
               voile('C',(7,.1),(7,2.6))]
        for w in walls:
            a,b=w['axe']; length=math.dist(a,b); n=(-(b[1]-a[1])/length,(b[0]-a[0])/length)
            for side in (-1,1):
                entities+=line(w['id']+str(side),tuple(a[k]+side*.1*n[k] for k in (0,1)),
                               tuple(b[k]+side*.1*n[k] for k in (0,1)))
        entities+=entity('TEXT','T',[(10,5),(20,1),(1,'ASC')])
        self.source.write_bytes(dxf(entities))
        result=analyser(self.source,self.output,self.cfg)
        self.assertEqual(len(result['voiles']),4); self.assertEqual(len(result['cages']),1)
        facade=next(w for w in result['voiles'] if 'F0' in w['handles_sources'])
        cage=result['cages'][0]
        self.assertEqual(facade['classement'],'extérieur')
        self.assertEqual(facade['longueur'],20)
        self.assertEqual(facade['borde_cage'],[cage['id']])
        portions=[p for p in cage['portions_bord'] if p['id']==facade['id']]
        self.assertEqual(portions,[{'id':facade['id'],'debut':[4,.1],'fin':[7,.1]}])
        with (self.output/'liste_verification.csv').open(encoding='utf-8-sig',newline='') as stream:
            rows=list(csv.DictReader(stream,delimiter=';'))
        self.assertEqual(next(r['classement'] for r in rows if r['id']==facade['id']),'extérieur')

    def test_classe_cage_seuil_et_union_des_portions(self):
        for end,expected in ((8.99,'extérieur'),(9,'cage')):
            wall=dict(voile('V',(0,0),(10,0)),classement='extérieur')
            cage={'id':'C1','classement':'cage','voiles_bord':['V'],'portions_bord':[
                {'id':'V','debut':(0,0),'fin':(5,0)}, {'id':'V','debut':(4,0),'fin':(end,0)}]}
            classer_bords_cages([wall],[cage])
            self.assertEqual(wall['classement'],expected)
            if expected=='extérieur': self.assertEqual(wall['borde_cage'],['C1'])
        wall=dict(voile('V',(0,0),(10,0)),classement='extérieur')
        cages=[{'id':f'C{i}','classement':'cage','voiles_bord':['V'],'portions_bord':[
            {'id':'V','debut':(start,0),'fin':(start+5,0)}]} for i,start in enumerate((0,5))]
        classer_bords_cages([wall],list(reversed(cages)))
        self.assertEqual(wall['classement'],'extérieur')
        self.assertEqual(wall['borde_cage'],['C0','C1'])

    def test_limite_polyligne_partiellement_utilisee_par_voile(self):
        entities=entity('LWPOLYLINE','P',[(90,3),(10,0),(20,0),(10,4),(20,0),(10,4),(20,4)])
        entities+=line('A',(0,.2),(4,.2))+line('B',(0,3.8),(4,3.8))+line('C',(0,4),(4,4))
        entities+=entity('TEXT','T',[(10,3.8),(20,2),(1,'-0.65')])
        self.source.write_bytes(dxf(entities))
        result=analyser(self.source,self.output,self.cfg)
        self.assertTrue(any(s['handle']=='P' and s['segment']==0 for w in result['voiles'] for s in w['sources']))
        self.assertEqual(len(result['limites_niveau']),1)
        self.assertEqual(result['limites_niveau'][0]['trace'],[[4,0],[4,4]])
        self.assertEqual(result['limites_niveau'][0]['cote'],-.65)

    def test_limite_sources_distinguent_occurrences_de_bloc(self):
        walls=[voile('A',(0,0),(4,0)),voile('B',(0,4),(4,4))]
        walls[0]['sources']=[{'handle':'P','insertions':['I1'],'segment':0}]
        texts=[{'texte':'-0.65','position':(2,2)}]
        segment={'a':(2,0),'b':(2,4),'handle':'P','insertions':['I1'],'segment':0}
        self.assertEqual(proposer_limites(walls,texts,[segment],self.config)[0],[])
        for changes in ({'insertions':['I2']},{'segment':1}):
            limits,_=proposer_limites(walls,texts,[dict(segment,**changes)],self.config)
            self.assertEqual(len(limits),1)

    def test_cage_texte(self):
        walls=anneau(); textes=[{'texte':'ASC','position':(1,1),'handles_sources':['T']}]
        cages,doubts=proposer_cages(walls,textes,[],[],self.config)
        self.assertEqual(len(cages),1); self.assertEqual(cages[0]['indices'],['texte'])
        self.assertEqual(cages[0]['classement'],'cage')
        self.assertTrue(any(d['motif']=='Cage supposée : à confirmer' for d in doubts))

    def test_cage_escalier(self):
        segments=[{'a':(.4,.3+i*.28),'b':(2.6,.3+i*.28),'handle':str(i)} for i in range(8)]
        cages,_=proposer_cages(anneau(),[],segments,[],self.config)
        self.assertEqual(cages[0]['indices'],['dessin_escalier'])
        self.assertEqual(cages[0]['classement'],'cage')

    def test_cage_face_composee_de_voiles_colineaires(self):
        walls=anneau()
        walls[0:1]=[voile('A',(0,0),(1.5,0)),voile('B',(1.5,0),(3,0))]
        cages,_=proposer_cages(walls,[{'texte':'ASC','position':(1,1)}],[],[],self.config)
        self.assertEqual(len(cages),1)
        self.assertEqual(len(cages[0]['contour']),4)
        self.assertAlmostEqual(cages[0]['surface_m2'],2.8*2.3)
        self.assertEqual(len(cages[0]['voiles_bord']),5)

    def test_cage_indice_unique_et_grande_surface(self):
        cages,doubts=proposer_cages(anneau(),[],[],[],self.config)
        self.assertEqual(cages[0]['indices'],[])
        self.assertEqual(cages[0]['motif'],'Cage supposée : indice unique')
        self.assertNotEqual(cages[0]['classement'],'cage')
        self.assertTrue(any(d['motif']=='Cage supposée : indice unique' for d in doubts))
        self.assertEqual(proposer_cages(anneau(10,6),[],[],[],self.config)[0],[])

    def test_cage_bloc_et_motifs_reglables(self):
        cfg={**self.config,'motifs_texte_cage':['ELEVATEUR'],'motifs_bloc_cage':['MARCHE']}
        cages,_=proposer_cages(anneau(),[{'texte':'élévateur','position':(1,1)}],[],[],cfg)
        self.assertEqual(cages[0]['indices'],['texte'])
        cages,_=proposer_cages(anneau(),[],[],[{'nom':'MARCHE_01','position':(1,1)}],cfg)
        self.assertEqual(cages[0]['indices'],['bloc'])

    def test_cage_porte_bloc_et_seuil(self):
        blocks=[{'nom':'AscensSeur','position':(1,1)}]
        walls=anneau_ouvert(); original=copy.deepcopy(walls)
        cages,_=proposer_cages(walls,[],[],blocks,self.config)
        self.assertEqual(len(cages),1); self.assertEqual(cages[0]['indices'],['bloc'])
        self.assertEqual(cages[0]['classement'],'cage')
        self.assertEqual(len(cages[0]['ouvertures']),1)
        opening=cages[0]['ouvertures'][0]
        self.assertAlmostEqual(math.dist(opening['debut'],opening['fin']),.9)
        self.assertEqual(walls,original)
        self.assertEqual(cages,proposer_cages(list(reversed(walls)),[],[],blocks,self.config)[0])
        self.assertEqual(proposer_cages(anneau_ouvert(2),[],[],blocks,self.config)[0],[])
        cfg={**self.config,'ouverture_max_cage':.8}
        self.assertEqual(proposer_cages(walls,[],[],blocks,cfg)[0],[])
        cages,doubts=proposer_cages(walls,[],[],[],self.config)
        self.assertEqual(cages[0]['motif'],'Cage supposée : indice unique')
        self.assertEqual(doubts[0]['motif'],'Cage supposée : indice unique')

    def test_cage_porte_au_milieu_et_baies_deja_fusionnees(self):
        for gap,expected in ((.9,1),(2,0)):
            walls=anneau()
            walls[0:1]=[voile('A',(0,0),(.5,0)),voile('B',(.5+gap,0),(3,0))]
            blocks=[{'nom':'ASC','position':(1,1)}]
            cages,_=proposer_cages(walls,[],[],blocks,self.config)
            self.assertEqual(len(cages),expected)
            merged,_=fusionner_baies(walls,[],self.config)
            cages,_=proposer_cages(merged,[],[],blocks,self.config)
            self.assertEqual(len(cages),expected)
            if expected: self.assertEqual(len(cages[0]['ouvertures']),1)
        walls=anneau_ouvert()
        walls[2]=voile('V2',(3,2.5),(.9,2.5))
        self.assertEqual(proposer_cages(walls,[],[],blocks,self.config)[0],[])

    def test_cage_porte_coin_raccorde_a_demi_epaisseur(self):
        walls=anneau_ouvert()
        walls[3]=voile('V3',(0,.1),(0,2.5))
        cages,_=proposer_cages(walls,[],[],[{'nom':'ASC','position':(1,1)}],self.config)
        self.assertEqual(len(cages),1)
        opening=cages[0]['ouvertures'][0]
        self.assertAlmostEqual(math.dist(opening['debut'],opening['fin']),.9)

    def test_cage_bloc_proche_sur_calque_zero_et_sous_chaine(self):
        blocks=[(0,'BLOCK'),(2,'AscensSeur'),(10,0),(20,0),(0,'ENDBLK')]
        inserts=entity('INSERT','I',[(2,'AscensSeur'),(10,-.5),(20,1)],'0')
        plan=lire_dxf(dxf(inserts,blocks=blocks))
        cages,_=proposer_cages(anneau(),[],[],plan['blocs'],self.config)
        self.assertEqual(cages[0]['indices'],['bloc'])
        cfg={**self.config,'motifs_bloc_cage':['élev.[']}
        cages,_=proposer_cages(anneau(),[],[],[{'nom':'X_ELEV.[_Y','position':(1,1)}],cfg)
        self.assertEqual(cages[0]['indices'],['bloc'])
        cages,_=proposer_cages(anneau(),[],[],[{'nom':'ASC','position':(-2,1)}],self.config)
        self.assertEqual(cages[0]['indices'],[])

    def test_cage_numeros_mtext_et_refus(self):
        entities=[]
        for i in range(8):
            entities+=entity('MTEXT',str(i),[(10,.5),(20,.25+i*.28),(1,'\\pxqr;'+str(i+1))],'0')
        texts=lire_dxf(dxf(entities))['textes']
        cages,_=proposer_cages(anneau(),texts,[],[],self.config)
        self.assertEqual(cages[0]['indices'],['dessin_escalier'])
        self.assertEqual(cages,proposer_cages(anneau(),list(reversed(texts)),[],[],self.config)[0])
        for invalid in (texts[:4],
                        [dict(t,texte=str(2*i+1)) for i,t in enumerate(texts)],
                        [dict(t,position=(.5,.25+i*.6)) for i,t in enumerate(texts)],
                        [dict(t,position=(.2 if i%2 else 2.8,.25+i*.28)) for i,t in enumerate(texts)]):
            cages,_=proposer_cages(anneau(),invalid,[],[],self.config)
            self.assertNotIn('dessin_escalier',cages[0]['indices'])

    def test_limite_calque_vide_et_configuration_ouverture(self):
        self.source.write_bytes(dxf(line('A',(0,0),(3,0))+line('B',(0,.2),(3,.2))))
        result=analyser(self.source,self.output,self.cfg)
        self.assertEqual(result['limites_niveau'],[])
        pairs=(self.output/'verification.dxf').read_text(encoding='ascii').splitlines()
        self.assertIn('LIMITE_NIVEAU',pairs)
        self.assertFalse(any(s['calque']=='LIMITE_NIVEAU' for s in lire_dxf(self.output/'verification.dxf')['segments']))
        self.assertEqual(self.config['ouverture_max_cage'],1.3)
        for invalid in (-1,float('nan')):
            self.cfg.write_text(json.dumps({**TEST_CONFIG,'ouverture_max_cage':invalid}),encoding='utf-8')
            with self.assertRaises(ValueError): configuration(self.cfg)
        self.cfg.write_text(json.dumps({**TEST_CONFIG,'motifs_bloc_cage':['élév.[']}),encoding='utf-8')
        self.assertEqual(configuration(self.cfg)['motifs_bloc_cage'],['élév.['])

    def test_cage_ouverte_depuis_dxf_et_determinisme(self):
        entities=[]
        for w in anneau_ouvert():
            a,b=w['axe']; length=math.dist(a,b); n=(-(b[1]-a[1])/length,(b[0]-a[0])/length)
            for side in (-1,1):
                entities+=line(w['id']+str(side),tuple(a[k]+side*.1*n[k] for k in (0,1)),
                               tuple(b[k]+side*.1*n[k] for k in (0,1)))
        blocks=[(0,'BLOCK'),(2,'AscensSeur'),(10,0),(20,0),(0,'ENDBLK')]
        entities+=entity('INSERT','I',[(2,'AscensSeur'),(10,1),(20,1)],'0')
        self.source.write_bytes(dxf(entities,blocks=blocks))
        result=analyser(self.source,self.output,self.cfg)
        self.assertEqual(len(result['cages']),1)
        self.assertEqual(result['cages'][0]['indices'],['bloc'])
        self.assertEqual(len(result['cages'][0]['ouvertures']),1)
        self.assertEqual(len(result['voiles']),4)
        files={p.name:p.read_bytes() for p in self.output.iterdir()}
        analyser(self.source,self.output,self.cfg)
        self.assertEqual(files,{p.name:p.read_bytes() for p in self.output.iterdir()})

    def test_limites_signees_et_absence_trait(self):
        walls=[voile('A',(0,0),(4,0)),voile('B',(0,4),(4,4))]
        segments=[{'a':(2,0),'b':(2,4),'handle':'L'}]
        for content,value in (('-0.65',-.65),('+1,75',1.75),('Altitude\\P−2,40',-2.4)):
            texts=[{'texte':content,'position':(1.8,2),'handles_sources':['T']}]
            limits,doubts=proposer_limites(walls,texts,segments,self.config)
            self.assertEqual(len(limits),1); self.assertEqual(limits[0]['cote'],value)
            self.assertEqual(limits[0]['trace'],[(2,0),(2,4)])
            self.assertEqual(doubts[0]['motif'],'Limite de décalage de niveau supposée')
            self.assertEqual(proposer_limites(walls,texts,[],self.config)[0],[])
            self.assertEqual(len(proposer_limites(walls,texts,[],self.config)[1]),1)

    def test_configuration_obligatoire(self):
        self.source.write_bytes(dxf(line('A',(0,0),(3,0))+line('B',(0,.2),(3,.2))))
        with contextlib.redirect_stderr(io.StringIO()) as errors:
            self.assertEqual(main(['analyser',str(self.source),'--sortie',str(self.output)]),2)
        self.assertIn('calque_structure',errors.getvalue()); self.assertIn('calques_complementaires',errors.getvalue())
        with self.assertRaises(ValueError): configuration()
        self.cfg.write_text('{"calque_structure":"SYN_STRUCTURE"}',encoding='utf-8')
        with self.assertRaises(ValueError): configuration(self.cfg)

    def test_commande_config_etage_facultatif_et_cas_vides(self):
        self.source.write_bytes(dxf(line('A',(0,0),(3,0))+line('B',(0,.2),(3,.2))))
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(main(['analyser',str(self.source),'--sortie',str(self.output),
                                   '--config',str(self.cfg)]),0)
        result=json.loads((self.output/'fiche_brouillon.json').read_text(encoding='utf-8'))
        self.assertIsNone(result['etage'])
        self.assertEqual(result['cages'],[]); self.assertEqual(result['limites_niveau'],[])
        self.assertEqual(fusionner_baies([],[],self.config),([],[]))
        self.assertEqual(proposer_cages([],[],[],[],self.config),([],[]))
        self.assertEqual(proposer_limites([],[],[],self.config),([],[]))
        self.assertEqual(enrichir_joints([],[]),[])

    def test_joint_voiles_paralleles_et_identifiants_apres_fusion(self):
        walls=anneau(10,6)+[voile('P',(4,0),(4,6)),voile('Q',(6,0),(6,6))]
        walls[-1]['epaisseur']=.16
        joint={'id':'J0001','position':(5,3),'handles_sources':['JD']}
        joints=enrichir_joints(walls,[joint])
        self.assertIsNotNone(joints[0]['trace'])
        self.assertEqual(joints[0]['voiles_joint_proposes'],['P','Q'])
        for p in joints[0]['trace']: self.assertAlmostEqual(p[0],4)
        penetrating=copy.deepcopy(walls)
        for w in penetrating[-2:]:
            w['axe']=[(w['axe'][0][0],-.05),(w['axe'][1][0],6.05)]
        bounded=enrichir_joints(penetrating,[joint])[0]
        self.assertFalse(bounded['trace_non_bornee'])
        self.assertEqual(bounded['voiles_coupes'],['V0','V2'])
        # Une fusion indépendante change le numéro de plusieurs voiles.
        walls+=[voile('X',(-8,9),(-6,9)),voile('Y',(-4,9),(-2,9))]
        merged,_=fusionner_baies(walls,joints,self.config)
        updated=actualiser_joints(merged,joints,walls)
        expected=[w['id'] for w in merged if w['handles_sources'] in (['V0'],['V2'])]
        self.assertEqual(updated[0]['voiles_coupes'],sorted(expected))
        self.assertEqual(updated[0]['trace'],joints[0]['trace'])
        self.assertEqual(updated[0]['voiles_joint_proposes'],sorted(w['id'] for w in merged if w['handles_sources'] in (['P'],['Q'])))
        self.assertEqual([w['id'] for w in merged],[f'V{i:04d}' for i in range(1,len(merged)+1)])
        unresolved=enrichir_joints([],[joint])
        self.assertIsNone(unresolved[0]['trace'])

    def test_joint_local_dans_batiment_en_u(self):
        # Deux ailes verticales reliées en bas ; le JD traverse l'aile gauche.
        axes=[((0,0),(12,0)),((12,0),(12,12)),((12,12),(8,12)),((8,12),(8,4)),
              ((8,4),(4,4)),((4,4),(4,12)),((4,12),(0,12)),((0,12),(0,0))]
        walls=[voile(f'U{i}',a,b) for i,(a,b) in enumerate(axes)]
        walls += [voile('P',(0,6),(4,6)),voile('Q',(0,7.4),(4,7.4))]
        joint=enrichir_joints(walls,[{'id':'J','position':(2,6.7),'handles_sources':['JD']}])[0]
        self.assertEqual(joint['voiles_joint_proposes'],['P','Q'])
        self.assertEqual(joint['voiles_coupes'],['U5','U7'])
        self.assertFalse(joint['trace_non_bornee'])
        self.assertLess(max(p[0] for p in joint['trace']),4.2)
        self.assertNotIn('U1',joint['voiles_coupes']); self.assertNotIn('U3',joint['voiles_coupes'])
        self.assertEqual(joint,enrichir_joints(list(reversed(walls)),
                         [{'id':'J','position':(2,6.7),'handles_sources':['JD']}])[0])

    def test_joint_un_cote_non_borne_et_about_non_traverse(self):
        walls=[voile('P',(0,0),(0,5)),voile('Q',(2,0),(2,5)),
               voile('B',(-2,0),(2,0)),voile('T',(0,5),(2,5)),
               voile('LOIN',(-2,40),(2,40))]
        joint=enrichir_joints(walls,[{'id':'J','position':(1,2),'handles_sources':['JD']}])[0]
        self.assertTrue(joint['trace_non_bornee'])
        self.assertEqual(joint['voiles_coupes'],['B'])
        self.assertAlmostEqual(max(p[1] for p in joint['trace']),35)

    def test_joint_voile_unique_long_et_facades(self):
        walls=[voile('LONG',(0,0),(15,0)),voile('GAUCHE',(-1,-4),(-1,4)),
               voile('DROITE',(16,-4),(16,4))]
        joint=enrichir_joints(walls,[{'id':'J','position':(7.5,1),'handles_sources':['JD']}])[0]
        self.assertEqual(joint['voiles_joint_proposes'],['LONG'])
        self.assertEqual(joint['trace'],[(-1,0),(16,0)])
        self.assertEqual(joint['voiles_coupes'],['DROITE','GAUCHE'])
        self.assertFalse(joint['trace_non_bornee'])

    def test_joint_reperes_reunis_et_garde_baie(self):
        walls=[voile('LONG',(0,3),(15,3)),voile('A',(0,2),(3,2)),voile('B',(5,2),(8,2))]
        markers=[{'id':'J0002','position':(4,2),'handles_sources':['T2']},
                 {'id':'J0001','position':(14,3.5),'handles_sources':['T1']}]
        original=copy.deepcopy((walls,markers))
        joints=enrichir_joints(walls,markers)
        self.assertEqual(len(joints),1); joint=joints[0]
        self.assertEqual(joint['id'],'J0001')
        self.assertEqual(joint['handles_sources'],['T1','T2'])
        self.assertEqual(joint['reperes'],[
            {'position':(4,2),'handles_sources':['T2']},
            {'position':(14,3.5),'handles_sources':['T1']}])
        self.assertEqual(joints,enrichir_joints(list(reversed(walls)),list(reversed(markers))))
        self.assertEqual((walls,markers),original)
        merged,_=fusionner_baies(walls,joints,self.config)
        self.assertEqual(len(merged),3)

    def test_joint_reperes_aux_bouts_et_fusion_transitive(self):
        walls=[voile('W',(0,0),(15,0))]
        markers=[{'id':'J2','position':(15,1),'handles_sources':['T2']},
                 {'id':'J1','position':(0,1),'handles_sources':['T1']}]
        joint=enrichir_joints(walls,markers)[0]
        self.assertEqual(joint['id'],'J1'); self.assertEqual(len(joint['reperes']),2)
        self.assertEqual(joint['voiles_joint_proposes'],['W'])
        walls=[voile('A',(0,0),(2,0)),voile('B',(4,0),(6,0)),voile('C',(8,0),(10,0))]
        markers=[{'id':f'J{i}','position':(x,0),'handles_sources':[f'T{i}']} for i,x in enumerate((1,3,7,9),1)]
        joints=enrichir_joints(walls,markers)
        self.assertEqual(len(joints),1)
        self.assertEqual(joints[0]['voiles_joint_proposes'],['A','B','C'])
        self.assertEqual(len(joints[0]['reperes']),4)

    def test_joint_distance_longueur_et_angle(self):
        walls=[voile('LONG',(0,0),(15,0)),voile('COURT',(2,1),(2.9,1)),
               voile('OBLIQUE',(4,.3),(7,.3+3*math.tan(math.radians(1.9)))),
               voile('AUTRE',(4,.2),(7,.2+3*math.tan(math.radians(2.1))))]
        marker={'id':'J','position':(5,1.5),'handles_sources':['JD']}
        joint=enrichir_joints(walls,[marker])[0]
        self.assertEqual(joint['voiles_joint_proposes'],['LONG','OBLIQUE'])
        distant={'id':'J','position':(5,1.51),'handles_sources':['JD']}
        self.assertEqual(enrichir_joints(walls[:1],[distant])[0]['voiles_joint_proposes'],[])
        self.assertIsNone(enrichir_joints(walls[:1],[distant])[0]['trace'])
        self.assertEqual(enrichir_joints(walls[:1],[distant],{'distance_joint':2})[0]['voiles_joint_proposes'],['LONG'])
        self.assertEqual(enrichir_joints([walls[1]],[{'id':'J','position':(2,1),'handles_sources':['JD']}])[0]['voiles_joint_proposes'],[])
        self.assertEqual(enrichir_joints([voile('M',(0,0),(1,0))],
                         [{'id':'J','position':(.5,1),'handles_sources':['JD']}])[0]['voiles_joint_proposes'],['M'])

    def test_joints_reunis_exports_et_absence_voile_proche(self):
        entities=line('A',(0,0),(15,0))+line('B',(0,.2),(15,.2))
        entities+=entity('TEXT','T1',[(10,0),(20,1.1),(1,'JD')])
        entities+=entity('TEXT','T2',[(10,15),(20,1.1),(1,'JD')])
        self.source.write_bytes(dxf(entities))
        fiche=analyser(self.source,self.output,self.cfg)
        self.assertEqual(len(fiche['voiles']),1)
        self.assertEqual(fiche['voiles'][0]['longueur'],15)
        self.assertEqual(len(fiche['joints']),1)
        self.assertEqual(fiche['joints'][0]['voiles_joint_proposes'],['V0001'])
        self.assertEqual(len(fiche['joints'][0]['reperes']),2)
        with (self.output/'liste_verification.csv').open(encoding='utf-8-sig',newline='') as stream:
            rows=list(csv.DictReader(stream,delimiter=';'))
        self.assertEqual([r['id'] for r in rows if r['type']=='joint'],['J0001'])
        checked=lire_dxf(self.output/'verification.dxf')
        self.assertEqual(sum(t['texte']=='J0001' for t in checked['textes']),2)
        self.assertEqual(sum(s['calque']=='JOINT_TRACE' for s in checked['segments']),1)
        before={p.name:p.read_bytes() for p in self.output.iterdir()}
        analyser(self.source,self.output,self.cfg)
        self.assertEqual(before,{p.name:p.read_bytes() for p in self.output.iterdir()})
        self.source.write_bytes(dxf(line('A',(0,0),(15,0))+line('B',(0,.2),(15,.2))+
                                   entity('TEXT','T',[(10,5),(20,2),(1,'JD')])))
        fiche=analyser(self.source,self.output,self.cfg)
        self.assertIsNone(fiche['joints'][0]['trace'])
        self.assertEqual(fiche['joints'][0]['voiles_joint_proposes'],[])
        self.assertEqual(sum(d['motif']=='Tracé du joint non déduit' for d in fiche['doutes']),1)
        self.cfg.write_text(json.dumps({**TEST_CONFIG,'distance_joint':2}),encoding='utf-8')
        self.assertEqual(analyser(self.source,self.output,self.cfg)['joints'][0]['voiles_joint_proposes'],['V0001'])
        for value in (-1,0,float('nan')):
            self.cfg.write_text(json.dumps({**TEST_CONFIG,'distance_joint':value}),encoding='utf-8')
            with self.assertRaises(ValueError): configuration(self.cfg)

    def test_exports_cage_et_limite(self):
        entities=[]
        for w in anneau():
            a,b=w['axe']; length=math.dist(a,b); n=(-(b[1]-a[1])/length,(b[0]-a[0])/length)
            for side in (-1,1):
                entities+=line(w['id']+str(side),tuple(a[k]+side*.1*n[k] for k in (0,1)),
                               tuple(b[k]+side*.1*n[k] for k in (0,1)))
        entities+=entity('TEXT','T',[(10,1),(20,1),(1,'ASC')])
        self.source.write_bytes(dxf(entities))
        result=analyser(self.source,self.output,self.cfg)
        self.assertEqual(len(result['cages']),1)
        self.assertTrue(all(w['classement']=='cage' for w in result['voiles']))
        with (self.output/'liste_verification.csv').open(encoding='utf-8-sig',newline='') as stream:
            rows=list(csv.DictReader(stream,delimiter=';'))
        self.assertEqual(sum(r['type']=='voile' and r['classement']=='cage' for r in rows),4)
        self.assertTrue(any(r['type']=='groupe' and r['motif']=='Cage supposée : à confirmer' for r in rows))
        self.assertIn(b'POLYLINE\n', (self.output/'verification.dxf').read_bytes())
        entities=[]
        for i,y in enumerate((0,.2,4,4.2)): entities+=line(str(i),(0,y),(4,y))
        entities+=line('L',(2,.1),(2,4.1))
        entities+=entity('TEXT','T',[(10,1.8),(20,2),(1,'+1,75')])
        self.source.write_bytes(dxf(entities))
        result=analyser(self.source,self.output,self.cfg)
        self.assertEqual(len(result['limites_niveau']),1)
        self.assertEqual(result['limites_niveau'][0]['cote'],1.75)
        segments=lire_dxf(self.output/'verification.dxf')['segments']
        self.assertEqual(sum(s['calque']=='LIMITE_NIVEAU' for s in segments),1)

    def test_positions_blocs_imbriques(self):
        blocks=[(0,'BLOCK'),(2,'ASC'),(10,0),(20,0),(0,'ENDBLK'),
                (0,'BLOCK'),(2,'CONTENEUR'),(10,0),(20,0)]
        blocks+=entity('INSERT','I',[(2,'ASC'),(10,1),(20,1)],'0')+[(0,'ENDBLK')]
        entities=entity('INSERT','E',[(2,'CONTENEUR'),(10,10),(20,20),(41,2),(42,2)])
        plan=lire_dxf(dxf(entities,blocks=blocks))
        self.assertEqual([(b['nom'],b['position']) for b in plan['blocs']],
                         [('CONTENEUR',(10,20)),('ASC',(12,22))])

    def test_fiche_generique_csv_dxf_determinisme(self):
        entities=line('A',(0,0),(3,0))+line('B',(0,.2),(3,.2))
        entities+=line('C',(5,0),(8,0))+line('D',(5,.2),(8,.2))
        self.source.write_bytes(dxf(entities))
        result=analyser(self.source,self.output,self.cfg,etage='Mezzanine libre')
        self.assertEqual(result['version_fiche'],2); self.assertEqual(result['etage'],'Mezzanine libre')
        for key in ('sols','niveaux','aretes_non_recalees'): self.assertNotIn(key,result)
        self.assertNotIn('sols_ignores_petits',result['resume'])
        self.assertEqual(len(result['voiles']),1)
        files={p.name:p.read_bytes() for p in self.output.iterdir()}
        analyser(self.source,self.output,self.cfg,etage='Mezzanine libre')
        self.assertEqual(files,{p.name:p.read_bytes() for p in self.output.iterdir()})
        for layer in ('CAGE','JOINT_TRACE','LIMITE_NIVEAU'):
            self.assertIn(('\n'+layer+'\n').encode('ascii'),files['verification.dxf'])
        self.assertNotIn(b'\nSOL\n',files['verification.dxf'])
        from lecture_plan.outil import bilan
        self.assertEqual(bilan(self.output/'liste_verification.csv')['voiles_retenus'],1)

    def test_groupes_motifs_fixes(self):
        doubts=[{'id':f'D{i}','motif':motif} for i,motif in enumerate(
            ('Cage supposée : à confirmer','Baie supposée : voiles alignés réunis',
             'Baie supposée : voiles alignés réunis','Tracé du joint non déduit'))]
        groups=grouper_doutes(doubts)
        self.assertEqual([g['nombre'] for g in groups],[2,1,1])
        self.assertEqual(groups[0]['decision_possible'],'confirmer_voile')
        self.assertEqual(groups[0]['ids'],['D1','D2'])
        self.assertEqual([g['motif'] for g in groups[1:]],
                         ['Cage supposée : à confirmer','Tracé du joint non déduit'])
        self.assertTrue(all(g['decision_possible']=='a_trancher_un_par_un' for g in groups[1:]))
