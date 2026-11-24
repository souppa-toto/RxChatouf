"""Validation de fiches fictives ; aucune donnée ni exécution de projet."""
import contextlib
import copy
import csv
import hashlib
import io
import json
import math
import os
from pathlib import Path
import stat
import tempfile
import unittest
from unittest import mock

from lecture_plan.outil import COLUMNS, main, analyser
from lecture_plan.validation import (valider, verifier_fiche, verifier_format, voisins_joint, joints_confirmes,
                                     RACINE_DEPOT)
from test_lecture_plan import dxf, entity, line, TEST_CONFIG


def mur(ident, a, b, classement='extérieur'):
    return {'id':ident,'axe':[a,b],'epaisseur':.2,'classement':classement}


class ValidationTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.root=Path(self.temp.name)
        self.addCleanup(self.nettoyer)
        self.draft=self.root/'brouillon.json'; self.csv=self.root/'decisions.csv'
        self.output=self.root/'fiches'; self.verification=self.root/'verification.dxf'
        self.plan={'version_fiche':2,'statut':'brouillon','etage':'Etage libre',
                   'source':{'fichier':'dessin.dxf','sha256':'a'*64},
                   'unites':{'insunits':6,'coordonnees':'mètres'},
                   'voiles':[mur('V0001',[0,0],[10,0]),mur('V0002',[0,3],[6,3],'à confirmer')],
                   'joints':[],'cages':[],'limites_niveau':[],'doutes':[],
                   'groupes_doutes':[{'motif':'Question synthétique','nombre':1,'ids':['D1'],
                                     'decision_possible':'a_trancher_un_par_un'}]}
        self.rows=[{'type':'voile','id':'V0001','verdict':'oui'},
                   {'type':'voile','id':'V0002','verdict':'interieur'},
                   {'type':'niveau','id':'bas','x1':'Niveau A'},
                   {'type':'niveau','id':'haut','x1':'Niveau B'},
                   {'type':'dalle','id':'superieure','x1':'0.20'},
                   {'type':'type','id':'voile','x1':'0.20','y1':'TYPE_MUR_20'},
                   {'type':'sol','id':'sols-a','x1':'Niveau A','y1':'TYPE_DALLE','x2':'0'}]

    def nettoyer(self):
        for p in self.root.rglob('*'):
            if p.is_file(): p.chmod(stat.S_IREAD|stat.S_IWRITE)
        self.temp.cleanup()

    def ecrire(self):
        self.draft.write_text(json.dumps(self.plan,ensure_ascii=False),encoding='utf-8')
        walls={w['id']:w for w in self.plan['voiles']}
        rows=copy.deepcopy(self.rows)
        for row in rows:
            if row['type']=='voile' and row['id'] in walls:
                w=walls[row['id']]
                for key,value in zip(('x1','y1','x2','y2'),w['axe'][0]+w['axe'][1]): row.setdefault(key,value)
                row.setdefault('epaisseur',w['epaisseur'])
        rows.append({'type':'empreinte_brouillon','id':hashlib.sha256(self.draft.read_bytes()).hexdigest()})
        self.ecrire_csv(rows)

    def ecrire_csv(self,rows):
        with self.csv.open('w',encoding='utf-8-sig',newline='') as stream:
            writer=csv.DictWriter(stream,fieldnames=COLUMNS,delimiter=';')
            writer.writeheader(); writer.writerows(rows)

    def produire(self, nom='fiche_test', verification=None, sortie=None):
        self.ecrire()
        return valider(self.draft,self.csv,nom,verification=verification,sortie=sortie or self.output)

    def zone(self, closed=True, texts=('+0,30',), classic=False):
        layer='LIMITE_NIVEAU'
        vertices=[(-1,-1),(11,-1),(11,1),(-1,1)]
        if classic:
            entities=entity('POLYLINE','ZONE1',[(66,1),(70,int(closed)),(10,0),(20,0)],layer)
            for i,(x,y) in enumerate(vertices): entities+=entity('VERTEX',f'P{i}',[(10,x),(20,y),(30,0)],layer)
            entities+=entity('SEQEND','FIN',[],layer)
        else:
            values=[(90,4),(70,int(closed))]+[item for x,y in vertices for item in ((10,x),(20,y))]
            entities=entity('LWPOLYLINE','ZONE1',values,layer)
        for i,txt in enumerate(texts):
            entities+=entity('MTEXT',f'T{i}',[(10,1+i),(20,.5),(1,txt)],layer)
        self.verification.write_bytes(dxf(entities))
        return self.verification

    def test_validation_complete_lots_et_empreinte(self):
        fiche=self.produire()
        self.assertEqual(fiche['statut'],'validee'); self.assertEqual(fiche['niveaux'],{'bas':'Niveau A','haut':'Niveau B'})
        self.assertEqual(fiche['lots'],{'voiles-essai':['V0001'],'voiles-reste':['V0002'],'joints':[],'cages':[],'sols-a':[]})
        self.assertEqual(fiche['types'],[{'epaisseur':.2,'type':'TYPE_MUR_20','classe':None}])
        self.assertTrue(all(w['type']=='TYPE_MUR_20' for w in fiche['voiles']))
        self.assertTrue(any(d['type']=='groupe' and d['id']=='G0001' for d in fiche['doutes_ouverts']))
        target=self.output/'fiche_test.json'
        self.assertEqual((self.output/'fiche_test.sha256').read_text().strip(),hashlib.sha256(target.read_bytes()).hexdigest())
        self.assertEqual(fiche['fiche_brouillon_sha256'],hashlib.sha256(self.draft.read_bytes()).hexdigest())
        self.assertFalse(target.stat().st_mode & stat.S_IWUSR)
        self.assertEqual(verifier_fiche(target)['comptages']['voiles-essai'],1)
        self.assertNotIn('contour',fiche['sols'][0])

    def test_liste_liee_au_brouillon_et_geometrie(self):
        self.ecrire()
        initial=self.draft.read_bytes()
        with self.csv.open(encoding='utf-8-sig',newline='') as stream:
            rows=list(csv.DictReader(stream,delimiter=';'))
        # Même identifiant, autre axe ; l'ancienne liste doit être refusée.
        self.plan['voiles'][0]['axe']=[[0,1],[10,1]]
        self.draft.write_text(json.dumps(self.plan,ensure_ascii=False),encoding='utf-8')
        with self.assertRaisesRegex(ValueError,'dernière analyse'):
            valider(self.draft,self.csv,'perime',sortie=self.output)
        # Même une empreinte actualisée ne masque pas les coordonnées périmées.
        changed=copy.deepcopy(rows)
        changed[-1]['id']=hashlib.sha256(self.draft.read_bytes()).hexdigest()
        self.ecrire_csv(changed)
        with self.assertRaisesRegex(ValueError,'V0001'):
            valider(self.draft,self.csv,'geometrie',sortie=self.output)
        self.assertFalse(self.output.exists())
        self.draft.write_bytes(initial)
        for altered in (rows[:-1],rows+[rows[-1]],rows[:-1]+[dict(rows[-1],id='0'*64)]):
            self.ecrire_csv(altered)
            with self.assertRaisesRegex(ValueError,'dernière analyse'):
                valider(self.draft,self.csv,'empreinte',sortie=self.output)

    def test_geometrie_csv_sens_tolerance_et_exclusion(self):
        self.rows[0].update(x1='10.001',y1='0',x2='1e-9',y2='0',epaisseur='0,201')
        self.produire(nom='inverse')
        self.rows[0]['verdict']='non'
        for key,value in (('x1','10.002'),('y1','0.002'),('x2','0.002'),
                          ('y2','0.002'),('epaisseur','0.202'),('epaisseur',''),('x1','NaN')):
            with self.subTest(key=key,value=value):
                original=self.rows[0].copy(); self.rows[0][key]=value
                with self.assertRaisesRegex(ValueError,'V0001'): self.produire(nom='ecart')
                self.rows[0]=original

    def test_analyse_puis_validation_avec_sa_liste(self):
        source=self.root/'entree'/'dessin.dxf'; source.parent.mkdir()
        source.write_bytes(dxf(line('A',(0,0),(10,0))+line('B',(0,.2),(10,.2))))
        config=self.root/'config.json'; config.write_text(json.dumps(TEST_CONFIG),encoding='utf-8')
        folder=self.root/'analyse'; analyser(source,folder,config)
        with (folder/'liste_verification.csv').open(encoding='utf-8-sig',newline='') as stream:
            rows=list(csv.DictReader(stream,delimiter=';'))
        for row in rows:
            if row['type']=='voile': row['verdict']='interieur'
        rows += [row for row in self.rows if row['type']!='voile']
        self.ecrire_csv(rows)
        fiche=valider(folder/'fiche_brouillon.json',self.csv,'analyse',sortie=self.output)
        self.assertEqual(len(fiche['voiles']),1)
        self.assertEqual(verifier_fiche(self.output/'analyse.json')['comptages']['voiles-reste'],1)

    def test_niveau_type_dalle_et_sol_manquants(self):
        original=copy.deepcopy(self.rows)
        for kind,ident in (('niveau','haut'),('type','voile'),('dalle','superieure'),('sol','sols-a')):
            with self.subTest(kind=kind):
                self.rows=[r for r in original if (r['type'],r['id'])!=(kind,ident)]
                with self.assertRaises(ValueError): self.produire()
                self.assertFalse(self.output.exists())

    def test_classe_a_confirmer_et_classe_defaut(self):
        self.rows[1]['verdict']='oui'
        with self.assertRaisesRegex(ValueError,'V0002'): self.produire()
        self.rows.append({'type':'classe_defaut','id':'a_confirmer','x1':'interieur'})
        self.assertEqual(self.produire()['voiles'][1]['classement'],'interieur')

    def test_voiles_sans_verdict(self):
        self.rows[0]['verdict']=''
        fiche=self.produire(nom='exclusion')
        self.assertEqual([w['id'] for w in fiche['voiles']],['V0002'])
        self.assertTrue(any(d['id']=='V0001' for d in fiche['doutes_ouverts']))
        self.rows.append({'type':'voiles_sans_verdict','id':'oui'})
        self.assertEqual(len(self.produire(nom='inclusion')['voiles']),2)

    def ajouter_voile_joint(self,ident='V0003',x=4):
        self.plan['voiles'][1]['axe']=[[0,3],[10,3]]
        wall=mur(ident,[x,.5],[x,2.5])
        self.plan['voiles'].append(wall)
        self.rows.append({'type':'voile','id':ident,'verdict':'joint'})
        return wall

    def test_coupe_joint_et_morceau_trop_court(self):
        wall=self.ajouter_voile_joint()
        self.plan['voiles'].append(mur('LOIN',[0,6],[10,6]))
        self.rows.append({'type':'voile','id':'LOIN','verdict':'oui'})
        fiche=self.produire()
        pieces=[w for w in fiche['voiles'] if w['id'].startswith('V0001')]
        self.assertEqual([w['id'] for w in pieces],['V0001a','V0001b'])
        self.assertAlmostEqual(pieces[0]['fin'][0],4,delta=.001)
        self.assertEqual(pieces[0]['fin'],pieces[1]['debut'])
        self.assertTrue(all(w['classement']=='exterieur' for w in pieces))
        self.assertEqual(fiche['joints'],[{'id':'JC0001','voiles':['V0003'],
                         'trace':[[4,0],[4,3]],'voiles_coupes':['V0001a','V0001b','V0002a','V0002b']}])
        self.assertEqual(next(w for w in fiche['voiles'] if w['id']=='LOIN')['fin'],[10,6])
        for x in (.1,9.9):
            wall['axe']=[[x,.5],[x,2.5]]
            with self.assertRaisesRegex(ValueError,'V0001'): self.produire(nom='court')

    def test_coupes_multiples_et_essai_explicit(self):
        self.ajouter_voile_joint('V0003',3)
        second=self.ajouter_voile_joint('V0004',7)
        self.rows.append({'type':'essai','id':'V0002'})
        fiche=self.produire()
        self.assertEqual(fiche['lots']['voiles-essai'],['V0002a','V0002b','V0002c'])
        self.assertEqual(fiche['lots']['voiles-reste'],['V0001a','V0001b','V0001c'])
        pieces=[w for w in fiche['voiles'] if w['id'].startswith('V0001')]
        self.assertEqual([w['debut'][0] for w in pieces],[0,3,7])
        self.assertEqual([w['fin'][0] for w in pieces],[3,7,10])
        self.plan['voiles'].reverse(); self.rows.reverse()
        again=self.produire(nom='ordre_inverse')
        self.assertEqual(again['voiles'],fiche['voiles'])
        second['axe']=[[3.1+.5*1.6/3,.5],[3.1+2.5*1.6/3,2.5]]
        with self.assertRaisesRegex(ValueError,'V0001b.*0,30'):
            self.produire(nom='entre_deux_joints')

    def test_propositions_et_coupes_brouillon_sans_effet(self):
        self.plan['joints']=[{'id':'J1','position':[4,1],
                             'voiles_joint_proposes':['V0001'],
                             'trace':[[4,-1],[4,4]],'voiles_coupes':['V0001','V0002']}]
        self.rows.append({'type':'joint','id':'J1','verdict':'oui'})
        fiche=self.produire()
        self.assertEqual(fiche['joints'],[]); self.assertEqual(fiche['lots']['joints'],[])
        self.assertEqual([w['id'] for w in fiche['voiles']],['V0001','V0002'])
        self.assertEqual(fiche['voiles'][0]['classement'],'exterieur')
        self.assertIn({'type':'joint','id':'J1','motif':'Repère JD sans voile de joint confirmé'},fiche['doutes_ouverts'])

    def test_types_par_epaisseur_priorite_et_refus(self):
        self.plan['voiles'][0]['epaisseur']=.16
        with self.assertRaisesRegex(ValueError,r'V0001.*0\.16'): self.produire()
        self.rows.append({'type':'type','id':'voile','x1':'0,16','y1':'TYPE_MUR_16'})
        fiche=self.produire(nom='epaisseurs')
        self.assertEqual([w['type'] for w in fiche['voiles']],['TYPE_MUR_16','TYPE_MUR_20'])
        self.rows.append({'type':'type','id':'voile','x1':'0.20','y1':'TYPE_MUR_INT','x2':'interieur'})
        self.plan['voiles'][1]['epaisseur']=.2019
        fiche=self.produire(nom='priorite')
        self.assertEqual(fiche['voiles'][1]['type'],'TYPE_MUR_INT')
        self.plan['voiles'][1]['epaisseur']=.202
        self.assertEqual(self.produire(nom='tolerance')['voiles'][1]['type'],'TYPE_MUR_INT')
        self.plan['voiles'][1]['epaisseur']=.203
        with self.assertRaisesRegex(ValueError,r'V0002.*0\.203'): self.produire(nom='absent')

    def test_ancienne_forme_type_et_doublon_refuses(self):
        self.rows.append({'type':'type','id':'voile_exterieur','x1':'ANCIEN_TYPE'})
        with self.assertRaisesRegex(ValueError,'type;voile;'): self.produire()
        self.rows[-1]={'type':'type','id':'voile','x1':'0,20','y1':'AUTRE_TYPE'}
        with self.assertRaisesRegex(ValueError,'dupliqu'): self.produire()

    def test_joint_confirme_prioritaire_sur_decision_repere(self):
        self.ajouter_voile_joint()
        self.plan['joints']=[{'id':'J1','position':[4,1],'voiles_joint_proposes':['V0001'],
                             'trace':None,'voiles_coupes':[]}]
        self.rows.append({'type':'joint','id':'J1','verdict':'non'})
        fiche=self.produire()
        self.assertEqual(fiche['lots']['joints'],['V0003'])
        self.assertFalse(any(d['type']=='joint' for d in fiche['doutes_ouverts']))

    def test_joint_parallele_trace_mediane(self):
        self.ajouter_voile_joint('V0003',4)
        self.ajouter_voile_joint('V0004',4.4)
        fiche=self.produire()
        self.assertEqual(fiche['lots']['joints'],['V0003','V0004'])
        self.assertEqual(len(fiche['joints']),1)
        self.assertEqual(fiche['joints'][0]['voiles'],['V0003','V0004'])
        self.assertEqual(fiche['joints'][0]['trace'],[[4.2,0],[4.2,3]])
        self.plan['voiles'].reverse(); self.rows.reverse()
        self.assertEqual(self.produire(nom='inverse')['joints'],fiche['joints'])

    def test_regroupement_joint_distance_et_recouvrement(self):
        a=mur('A',[0,0],[0,4])
        self.assertTrue(voisins_joint(a,mur('B',[.4,1],[.4,5])))
        self.assertTrue(voisins_joint(a,mur('B',[.4,5],[.4,1])))
        self.assertFalse(voisins_joint(a,mur('B',[1.5,0],[1.5,4])))
        self.assertFalse(voisins_joint(a,mur('B',[.4,4],[.4,8])))
        self.assertFalse(voisins_joint(a,mur('B',[.4,0],[1,4])))

    def test_format_joints_confirmes_et_verdict_obligatoire(self):
        self.ajouter_voile_joint()
        fiche=self.produire()
        for change in ('reference','trace','verdict'):
            altered=copy.deepcopy(fiche)
            if change=='reference': altered['joints'][0]['voiles_coupes'].append('ABSENT')
            elif change=='trace': altered['joints'][0]['trace'][1]=[4,2]
            else: next(d for d in altered['decisions'] if d['type']=='voile' and d['id']=='V0003')['verdict']='oui'
            with self.assertRaises(ValueError): verifier_format(altered)

    def test_joint_non_borne_et_facade_exclue(self):
        self.ajouter_voile_joint()
        self.rows[1]['verdict']='non'
        with self.assertRaisesRegex(ValueError,'JC0001.*non borné'): self.produire()
        self.rows[1]['verdict']='interieur'
        self.plan['voiles'][1]['axe']=[[0,35],[10,35]]
        with self.assertRaisesRegex(ValueError,'JC0001.*non borné'): self.produire()

    def test_reperes_reunis_examines_individuellement(self):
        self.ajouter_voile_joint()
        self.plan['joints']=[{'id':'J1','position':[4,1],'reperes':[
            {'position':[4,1],'handles_sources':['A']},
            {'position':[20,1],'handles_sources':['B']}]}]
        fiche=self.produire()
        self.assertIn({'type':'joint','id':'J1','motif':'Repère JD sans voile de joint confirmé'},fiche['doutes_ouverts'])

    def plan_joint(self,voiles):
        """Remplacer les voiles du plan : (identifiant, a, b, verdict)."""
        self.plan['voiles']=[mur(ident,a,b) for ident,a,b,_ in voiles]
        self.rows=[r for r in self.rows if r['type']!='voile']+[
            {'type':'voile','id':ident,'verdict':verdict} for ident,_,_,verdict in voiles]

    def voiles_ouverture(self,decalage=.15,ecart=1.5):
        # Façades en y=0 et y=10 ; deux voiles de joint alignés en x≈6, décalés en
        # travers, séparés dans l'axe par une ouverture qu'un intérieur traverse.
        haut=4+ecart
        return [('V0001',[0,0],[12,0],'oui'),('V0002',[0,10],[12,10],'oui'),
                ('V0003',[6,0],[6,4],'joint'),('V0004',[6+decalage,haut],[6+decalage,10],'joint'),
                ('V0005',[2,4+ecart/2],[10,4+ecart/2],'interieur')]

    def test_joint_aligne_franchit_ouverture(self):
        self.plan_joint(self.voiles_ouverture())
        fiche=self.produire()
        self.assertEqual(len(fiche['joints']),1)
        joint=fiche['joints'][0]
        self.assertEqual(joint['voiles'],['V0003','V0004'])
        self.assertEqual(joint['trace'],[[6.075,0],[6.075,10]])
        self.assertEqual(joint['voiles_coupes'],['V0001a','V0001b','V0002a','V0002b','V0005a','V0005b'])
        self.assertNotIn('voiles_raccordes',joint)
        pieces=[w for w in fiche['voiles'] if w['id'].startswith('V0005')]
        self.assertEqual(len(pieces),2); self.assertEqual(pieces[0]['fin'],[6.075,4.75])
        self.assertEqual(verifier_fiche(self.output/'fiche_test.json')['comptages']['joints'],2)

    def test_joint_raccorde_au_coin_de_redent(self):
        # Le bout bas du tracé x=6 passe à 5 cm au-delà de l'about de la façade V0001.
        self.plan_joint([('V0001',[0,0],[5.95,0],'oui'),('V0002',[5.95,0],[5.95,-3],'oui'),
                         ('V0003',[5.95,-3],[12,-3],'oui'),('V0004',[0,10],[12,10],'oui'),
                         ('V0005',[6,0],[6,10],'joint')])
        fiche=self.produire()
        joint=fiche['joints'][0]
        self.assertEqual(joint['trace'],[[6,0],[6,10]])
        self.assertEqual(joint['voiles_raccordes'],['V0001'])
        self.assertEqual(joint['voiles_coupes'],['V0004a','V0004b'])
        self.assertIn('V0001',[w['id'] for w in fiche['voiles']])
        self.assertIn('V0003',[w['id'] for w in fiche['voiles']])
        verifier_fiche(self.output/'fiche_test.json')
        for change in ('absent','coupe','loin'):
            altered=copy.deepcopy(fiche)
            if change=='absent': del altered['joints'][0]['voiles_raccordes']
            elif change=='coupe': altered['joints'][0]['voiles_raccordes']=['V0004a']
            else: altered['joints'][0]['voiles_raccordes']=['V0003']
            with self.assertRaises(ValueError): verifier_format(altered)
        # En deçà de l'about, à moins d'une demi-épaisseur : raccord, pas de morceau court.
        self.plan['voiles'][0]['axe']=[[0,0],[6.05,0]]
        self.plan['voiles'][1]['axe']=[[6.05,0],[6.05,-3]]
        self.plan['voiles'][2]['axe']=[[6.05,-3],[12,-3]]
        joint=self.produire(nom='en_deca')['joints'][0]
        self.assertEqual(joint['voiles_raccordes'],['V0001'])

    def test_joint_aligne_refus_gardes(self):
        voiles=self.voiles_ouverture()
        voiles[1]=voiles[1][:3]+('non',)
        self.plan_joint(voiles)
        with self.assertRaisesRegex(ValueError,'JC0001.*non borné'): self.produire()
        # Écart dans l'axe au-delà du seuil : deux joints, chacun borné par l'intérieur.
        self.plan_joint(self.voiles_ouverture(decalage=0,ecart=3.5))
        fiche=self.produire(nom='deux_joints')
        self.assertEqual([j['voiles'] for j in fiche['joints']],[['V0003'],['V0004']])
        self.assertEqual(fiche['joints'][0]['trace'],[[6,0],[6,5.75]])
        self.assertEqual(fiche['joints'][1]['trace'],[[6,5.75],[6,10]])
        # Décalage en travers supérieur à la plus grande épaisseur : pas de réunion.
        self.plan_joint(self.voiles_ouverture(decalage=.35))
        self.assertEqual(len(self.produire(nom='decales')['joints']),2)

    def test_joint_aligne_decale_d_une_epaisseur(self):
        # Faces alignées : décalage d'une épaisseur plus 0,3 mm, ouverture traversée.
        self.plan_joint(self.voiles_ouverture(decalage=.2003))
        fiche=self.produire()
        self.assertEqual(len(fiche['joints']),1)
        joint=fiche['joints'][0]
        self.assertEqual(joint['voiles'],['V0003','V0004'])
        self.assertEqual(joint['trace'],[[6.10015,0],[6.10015,10]])
        self.assertEqual([i for i in joint['voiles_coupes'] if i.startswith('V0005')],['V0005a','V0005b'])
        self.assertEqual([w['id'] for w in fiche['voiles'] if w['id'].startswith('V0005')],['V0005a','V0005b'])
        verifier_fiche(self.output/'fiche_test.json')
        # Une épaisseur plus 2 cm : deux joints, qui coupent l'intérieur à 0,22 m d'intervalle.
        voiles=self.voiles_ouverture(decalage=.22)
        kept=[dict(mur(i,a,b),classement='joint' if v=='joint' else 'exterieur') for i,a,b,v in voiles]
        self.assertEqual([j['voiles'] for j in joints_confirmes(kept)],[['V0003'],['V0004']])
        self.plan_joint(voiles)
        with self.assertRaisesRegex(ValueError,'V0005b.*0,30'): self.produire(nom='plus_deux_cm')

    def test_lot_joints_et_limite_essai(self):
        self.ajouter_voile_joint()
        self.rows += [{'type':'type','id':'voile','x1':'0.20','y1':'TYPE_JOINT','x2':'joint'},
                      {'type':'groupe','id':'G0001','verdict':'ignorer'}]
        fiche=self.produire(nom='joint')
        self.assertEqual(fiche['lots']['joints'],['V0003'])
        self.assertFalse(any(d['type']=='groupe' for d in fiche['doutes_ouverts']))
        for i in range(4,10):
            ident=f'V{i:04d}'
            self.plan['voiles'].append(mur(ident,[i,10],[i,12]))
            self.rows += [{'type':'voile','id':ident,'verdict':'oui'},{'type':'essai','id':ident}]
        with self.assertRaisesRegex(ValueError,'cinq'): self.produire(nom='trop')

    def test_zone_tracee_et_polyligne_classique(self):
        for classic in (False,True):
            fiche=self.produire(nom='zone_'+str(classic),verification=self.zone(classic=classic))
            self.assertEqual([w['decalage_bas_m'] for w in fiche['voiles']],[.3,0])
            self.assertEqual(fiche['zones'][0]['source'],'trace')
            self.assertEqual(fiche['zones'][0]['decalage_m'],.3)

    def test_zone_dans_bloc_direct_ou_imbrique_refusee(self):
        layer='LIMITE_NIVEAU'
        values=[(90,4),(70,1),(10,-1),(20,-1),(10,11),(20,-1),
                (10,11),(20,1),(10,-1),(20,1)]
        zone=entity('LWPOLYLINE','Z',values,layer)+entity('TEXT','T',[(10,1),(20,0),(1,'+0.30')],layer)
        blocks=[(0,'BLOCK'),(2,'ZONE'),(10,0),(20,0)]+zone+[(0,'ENDBLK')]
        for nested in (False,True):
            definitions=list(blocks); name='ZONE'
            if nested:
                definitions += [(0,'BLOCK'),(2,'CONTENEUR'),(10,0),(20,0)]
                definitions += entity('INSERT','I2',[(2,'ZONE'),(10,0),(20,0)],'ANNOTATIONS')+[(0,'ENDBLK')]
                name='CONTENEUR'
            self.verification.write_bytes(dxf(entity('INSERT','I1',[(2,name),(10,0),(20,0)],'0'),blocks=definitions))
            with self.assertRaisesRegex(ValueError,'Zone dessinée dans un bloc : redessinez-la directement dans le dessin, sur le calque LIMITE_NIVEAU.'):
                self.produire(verification=self.verification)
        # Une définition non insérée ne représente pas une zone dans le dessin.
        self.verification.write_bytes(dxf([],blocks=blocks))
        self.assertEqual(self.produire(nom='non_insere',verification=self.verification)['zones'],[])

    def test_zone_ouverte_sans_texte_ou_ambigue(self):
        for closed,texts in ((False,('+0.30',)),(True,()),(True,('+0.30','+0.40')),(True,('0.30',))):
            with self.subTest(closed=closed,texts=texts):
                with self.assertRaisesRegex(ValueError,'ZONE1'):
                    self.produire(verification=self.zone(closed,texts))

    def test_zone_mtext_formate_et_texte_autre_calque_refuse(self):
        self.produire(nom='format',verification=self.zone(texts=('\\pxqr;+0,30',)))
        self.zone()
        data=self.verification.read_bytes().replace(b'8\nLIMITE_NIVEAU\n10\n1\n',b'8\nANNOTATIONS\n10\n1\n')
        self.verification.write_bytes(data)
        with self.assertRaisesRegex(ValueError,'ZONE1'): self.produire(nom='autre',verification=self.verification)

    def test_ligne_limite_csv_refusee_et_propositions_ignorees(self):
        self.plan['limites_niveau']=[{'id':'L1','trace':[[2,0],[2,4]],'texte':'-0.65','cote':-.65}]
        self.assertEqual(self.produire()['zones'],[])
        self.rows.append({'type':'limite','id':'L1','x1':'+0.30'})
        with self.assertRaisesRegex(ValueError,'LIMITE_NIVEAU'): self.produire(nom='refus')

    def ajouter_cage(self):
        pts=[[20,20],[23,20],[23,22.5],[20,22.5]]
        walls=[mur(f'CVO{i}',p,pts[(i+1)%4],'cage') for i,p in enumerate(pts)]
        self.plan['voiles']+=walls
        self.plan['cages']=[{'id':'C1','classement':'cage','voiles_bord':[w['id'] for w in walls],
                             'portions_bord':[{'id':w['id'],'debut':w['axe'][0],'fin':w['axe'][1]} for w in walls],
                             'contour':[[20.1,20.1],[22.9,20.1],[22.9,22.4],[20.1,22.4]],'indices':['bloc']}]
        self.rows += [{'type':'voile','id':w['id'],'verdict':'oui'} for w in walls]
        self.rows.append({'type':'type','id':'voile','x1':'0.20','y1':'TYPE_CAGE','x2':'cage'})

    def test_cage_confirmee_ou_ecartee(self):
        self.ajouter_cage()
        self.rows.append({'type':'cage','id':'C1','verdict':'oui'})
        fiche=self.produire(nom='avec_cage')
        self.assertEqual(len(fiche['cages']),1); self.assertEqual(len(fiche['lots']['cages']),4)
        self.assertEqual(fiche['cages'][0]['voiles'],['CVO0','CVO1','CVO2','CVO3'])
        self.rows[-1]['verdict']='non'
        fiche=self.produire(nom='sans_cage')
        self.assertEqual(fiche['cages'],[]); self.assertEqual(fiche['lots']['cages'],[])

    def ajouter_cage_manuelle(self):
        """Cage absente du brouillon : façade, deux voiles mixtes et un retour intérieur (D-070)."""
        self.plan['voiles']+=[mur('F001',[20,20],[30,20]),
                              mur('M001',[21,20],[21,26],'à confirmer'),
                              mur('M002',[24,20],[24,22.5],'à confirmer'),
                              mur('M003',[21,22.5],[26,22.5],'à confirmer'),
                              mur('M004',[22,21],[22,22],'à confirmer')]
        self.rows += [{'type':'voile','id':'F001','verdict':'exterieur'}]
        self.rows += [{'type':'voile','id':i,'verdict':'interieur'} for i in ('M001','M002','M003','M004')]
        self.rows.append({'type':'cage','id':'CM0001','x1':'22,5','y1':'21.2','x2':'F001 M001, M002 M003','verdict':'oui'})

    def test_cage_manuelle_voiles_mixtes(self):
        """Voiles intérieurs de la cage à la hauteur du niveau, coupés au bord (D-074)."""
        self.ajouter_cage_manuelle()
        fiche=self.produire(nom='cage_manuelle')
        self.assertEqual(len(fiche['cages']),1); cage=fiche['cages'][0]
        self.assertEqual(cage['id'],'CM0001'); self.assertEqual(cage['voiles'],['F001','M001a','M002','M003a'])
        self.assertEqual(sorted(map(tuple,cage['contour'])),[(21,20),(21,22.5),(24,20),(24,22.5)])
        portions={p['id']:sorted((tuple(p['debut']),tuple(p['fin']))) for p in cage['portions_bord']}
        self.assertEqual(portions,{'F001':[(21,20),(24,20)],'M001a':[(21,20),(21,22.5)],
                                   'M002':[(24,20),(24,22.5)],'M003a':[(21,22.5),(24,22.5)]})
        voiles={w['id']:w for w in fiche['voiles']}
        self.assertEqual({i:w['classement'] for i,w in voiles.items() if i[0] in 'FM'},
                         {'F001':'exterieur','M001a':'cage','M001b':'interieur','M002':'cage',
                          'M003a':'cage','M003b':'interieur','M004':'cage'})
        # Les morceaux se suivent au bord de la cage, sans écart.
        self.assertEqual((voiles['M001a']['fin'],voiles['M001b']['debut']),([21,22.5],[21,22.5]))
        self.assertEqual((voiles['M003a']['fin'],voiles['M003b']['debut']),([24,22.5],[24,22.5]))
        self.assertEqual(voiles['M001b']['fin'],[21,26]); self.assertEqual(voiles['M003b']['fin'],[26,22.5])
        self.assertEqual(fiche['lots']['cages'],['M001a','M002','M003a','M004'])
        self.assertEqual(fiche['lots']['voiles-reste'],['M001b','M003b','V0002'])
        self.assertEqual(fiche['lots']['voiles-essai'],['F001','V0001'])
        self.assertTrue(any(d['type']=='cage' and d['id']=='CM0001' and d['x2']=='F001 M001, M002 M003'
                            for d in fiche['decisions']))
        self.assertEqual(verifier_fiche(self.output/'cage_manuelle.json')['comptages']['cages'],4)

    def test_cage_prolongement_court_rattache(self):
        """Un bout de moins de 0,30 m au-delà du bord de la cage reste dans le morceau de cage."""
        self.ajouter_cage_manuelle()
        self.plan['voiles'][-2]=mur('M003',[21,22.5],[24.25,22.5],'à confirmer')
        fiche=self.produire(nom='prolongement')
        voiles={w['id']:w for w in fiche['voiles']}
        self.assertNotIn('M003a',voiles); self.assertNotIn('M003b',voiles)
        self.assertEqual((voiles['M003']['classement'],voiles['M003']['fin']),('cage',[24.25,22.5]))
        self.assertIn('M003',fiche['lots']['cages']); self.assertIn('M003',fiche['cages'][0]['voiles'])
        self.assertEqual(verifier_fiche(self.output/'prolongement.json')['nom'],'prolongement')

    def test_cage_et_joint_coupent_le_meme_voile(self):
        self.ajouter_cage_manuelle()
        self.plan['voiles'].append(mur('J001',[25,20.5],[25,22],'à confirmer'))
        self.rows.append({'type':'voile','id':'J001','verdict':'joint'})
        fiche=self.produire(nom='cage_joint')
        voiles={w['id']:w for w in fiche['voiles']}
        morceaux=[(i,w['classement'],w['debut'][0],w['fin'][0]) for i,w in sorted(voiles.items()) if i.startswith('M003')]
        self.assertEqual(morceaux,[('M003a','cage',21,24),('M003b','interieur',24,25),('M003c','interieur',25,26)])
        self.assertTrue(all(math.dist(w['debut'],w['fin'])>=.30 for w in voiles.values()))
        self.assertEqual(fiche['joints'][0]['voiles_coupes'],['F001a','F001b','M003b','M003c'])
        self.assertEqual(fiche['cages'][0]['voiles'],['F001a','M001a','M002','M003a'])
        self.assertEqual(fiche['lots']['cages'],['M001a','M002','M003a','M004'])
        self.assertEqual(verifier_fiche(self.output/'cage_joint.json')['nom'],'cage_joint')

    def test_cage_proposee_au_nu_interieur(self):
        """Contour d'une cage proposée au nu intérieur : coupe à l'axe du voile de bord."""
        self.ajouter_cage()
        # Le côté haut est porté par un voile intérieur qui continue au-delà de la cage.
        self.plan['voiles'][-2]=mur('I001',[26,22.5],[20,22.5],'intérieur')
        self.plan['voiles'].append(mur('I002',[21,20],[21,21.5],'intérieur'))
        cage=self.plan['cages'][0]
        cage['voiles_bord'][2]='I001'; cage['portions_bord'][2]={'id':'I001','debut':[23,22.5],'fin':[20,22.5]}
        self.rows=[r for r in self.rows if r['id']!='CVO2']
        self.rows += [{'type':'voile','id':'I001','verdict':'oui'},{'type':'voile','id':'I002','verdict':'oui'},
                      {'type':'cage','id':'C1','verdict':'oui'}]
        fiche=self.produire(nom='cage_proposee')
        voiles={w['id']:w for w in fiche['voiles']}
        self.assertEqual([(i,voiles[i]['classement'],voiles[i]['debut'],voiles[i]['fin']) for i in ('I001a','I001b')],
                         [('I001a','interieur',[26,22.5],[23,22.5]),('I001b','cage',[23,22.5],[20,22.5])])
        self.assertEqual(voiles['I002']['classement'],'cage')
        self.assertEqual(fiche['lots']['cages'],['CVO0','CVO1','CVO3','I001b','I002'])
        self.assertEqual(fiche['cages'][0]['voiles'],['CVO0','CVO1','CVO3','I001b'])
        self.assertEqual(verifier_fiche(self.output/'cage_proposee.json')['nom'],'cage_proposee')

    def test_sans_cage_classes_inchangees(self):
        self.plan['voiles'].append(mur('V0003',[2,0],[2,3],'intérieur'))
        self.rows.append({'type':'voile','id':'V0003','verdict':'oui'})
        fiche=self.produire(nom='sans_cage')
        self.assertEqual([(w['id'],w['classement'],w['debut'],w['fin']) for w in fiche['voiles']],
                         [('V0001','exterieur',[0,0],[10,0]),('V0002','interieur',[0,3],[6,3]),
                          ('V0003','interieur',[2,0],[2,3])])
        self.assertEqual(fiche['cages'],[]); self.assertEqual(fiche['lots']['cages'],[])
        # Une classe cage choisie sans cage confirmée est refusée (D-074).
        self.rows[-1]['verdict']='cage'
        with self.assertRaisesRegex(ValueError,'V0003 : voile de cage hors de toute cage'): self.produire(nom='cage_seule')

    def reecrire_fiche(self,nom,fiche):
        target=self.output/(nom+'.json')
        target.chmod(stat.S_IREAD|stat.S_IWRITE)
        target.write_text(json.dumps(fiche,ensure_ascii=False),encoding='utf-8')
        target.with_suffix('.sha256').write_text(hashlib.sha256(target.read_bytes()).hexdigest(),encoding='ascii')
        return target

    def test_verifier_fiche_refuse_classe_de_cage_incoherente(self):
        fiche=self.produire()
        changee=copy.deepcopy(fiche)
        wall=next(w for w in changee['voiles'] if w['id']=='V0002')
        wall.update(classement='cage',lot='cages')
        changee['lots']['voiles-reste'].remove('V0002'); changee['lots']['cages'].append('V0002')
        with self.assertRaisesRegex(ValueError,'V0002 : voile de cage hors de toute cage'):
            verifier_fiche(self.reecrire_fiche('fiche_test',changee))
        self.ajouter_cage_manuelle()
        fiche=self.produire(nom='cage_modifiee')
        wall=next(w for w in fiche['voiles'] if w['id']=='M004')
        wall.update(classement='interieur',lot='voiles-reste')
        fiche['lots']['cages'].remove('M004'); fiche['lots']['voiles-reste'].append('M004')
        with self.assertRaisesRegex(ValueError,'M004 : voile intérieur dans une cage'):
            verifier_fiche(self.reecrire_fiche('cage_modifiee',fiche))

    def test_cage_manuelle_refus(self):
        cas=[('inconnu',{'x2':'F001 M001 M002 X999'},'X999'),
             ('dehors',{'x1':'50','y1':'50'},'aucun anneau'),
             ('liste',{'x2':'F001 M001 M002 M003 M004'},'M004'),
             ('verdict',{'verdict':'non'},'verdict oui'),
             ('identifiant',{'id':'C9'},'cage inconnue')]
        for nom,changement,message in cas:
            with self.subTest(nom=nom):
                self.rows=self.rows[:7]; self.plan['voiles']=self.plan['voiles'][:2]
                self.ajouter_cage_manuelle(); self.rows[-1].update(changement)
                with self.assertRaisesRegex(ValueError,message): self.produire(nom='refus_'+nom)
        with self.subTest(nom='ouvert'):
            self.rows=self.rows[:7]; self.plan['voiles']=self.plan['voiles'][:2]
            self.ajouter_cage_manuelle()
            # M002 s'arrête à 1 m de M003 : au-delà de 1,75 fois l'épaisseur, rien n'est refermé.
            self.plan['voiles'][-3]=mur('M002',[24,20],[24,21.5],'à confirmer')
            with self.assertRaisesRegex(ValueError,'aucun anneau'): self.produire(nom='refus_ouvert')
        with self.subTest(nom='double'):
            self.rows=self.rows[:7]; self.plan['voiles']=self.plan['voiles'][:2]
            self.ajouter_cage_manuelle(); self.rows.append(dict(self.rows[-1]))
            with self.assertRaisesRegex(ValueError,'dupliquée'): self.produire(nom='refus_double')

    def test_raccord_axe_coupes_joint_et_cage_memes_classes(self):
        """D-075 : voiles du lecteur prolongés d'axe à axe, coupés au joint et au bord d'une cage
        déclarée à la main : mêmes classes qu'avec des voiles arrêtés au nu, aucun morceau court."""
        import lecture_plan.outil as outil
        entities=line('F0',(0,0),(12,0))+line('F1',(0,.2),(12,.2))
        entities+=line('M10',(2.9,.2),(2.9,6))+line('M11',(3.1,.2),(3.1,6))
        entities+=line('M20',(5.9,.2),(5.9,2.4))+line('M21',(6.1,.2),(6.1,2.4))
        entities+=line('M30',(3.1,2.4),(9,2.4))+line('M31',(3.1,2.6),(9,2.6))
        entities+=line('J0',(7.9,.2),(7.9,2.4))+line('J1',(8.1,.2),(8.1,2.4))
        source=self.root/'entree'/'dessin.dxf'; source.parent.mkdir(); source.write_bytes(dxf(entities))
        config=self.root/'config.json'; config.write_text(json.dumps(TEST_CONFIG),encoding='utf-8')
        verdicts={'F0':'exterieur','M10':'interieur','M20':'interieur','M30':'interieur','J0':'joint'}
        def produire(nom,regle):
            folder=self.root/('analyse-'+nom)
            if regle: draft=analyser(source,folder,config)
            else:
                with mock.patch.object(outil,'raccorder_axes',lambda walls,cfg:[]): draft=analyser(source,folder,config)
            ids={h:w['id'] for w in draft['voiles'] for h in verdicts if h in w['handles_sources']}
            self.assertEqual(len(ids),5)
            with (folder/'liste_verification.csv').open(encoding='utf-8-sig',newline='') as stream:
                rows=list(csv.DictReader(stream,delimiter=';'))
            by_id={v:k for k,v in ids.items()}
            for row in rows:
                if row['type']=='voile': row['verdict']=verdicts[by_id[row['id']]]
            rows+=[row for row in self.rows if row['type']!='voile']
            rows.append({'type':'cage','id':'CM0001','x1':'4.5','y1':'1.2','verdict':'oui',
                         'x2':' '.join(ids[h] for h in ('F0','M10','M20','M30'))})
            self.ecrire_csv(rows)
            fiche=valider(folder/'fiche_brouillon.json',self.csv,nom,sortie=self.output)
            self.assertEqual(verifier_fiche(self.output/(nom+'.json'))['nom'],nom)
            self.assertTrue(all(math.dist(w['debut'],w['fin'])>=.30 for w in fiche['voiles']))
            # Classes des morceaux, nommés par la source et leur suffixe de coupe.
            names={v:k for k,v in ids.items()}
            classes={names[w['id'].rstrip('abc')]+w['id'][len(w['id'].rstrip('abc')):]:w['classement'] for w in fiche['voiles']}
            return draft,fiche,ids,classes
        draft,fiche,ids,classes=produire('axe',True)
        _,fiche_nu,_,classes_nu=produire('nu',False)
        self.assertEqual(classes,classes_nu)
        self.assertEqual(classes,{'F0a':'exterieur','F0b':'exterieur','M10a':'cage','M10b':'interieur','M20':'cage',
                                  'M30a':'cage','M30b':'interieur','M30c':'interieur','J0':'joint'})
        # Les axes du brouillon sont prolongés jusqu'aux axes rencontrés.
        axes={h:sorted(w['axe']) for w in draft['voiles'] for h in ids if h in w['handles_sources']}
        self.assertEqual(axes['M10'],[[3,.1],[3,6]]); self.assertEqual(axes['M20'],[[6,.1],[6,2.5]])
        self.assertEqual(axes['M30'],[[3,2.5],[9,2.5]]); self.assertEqual(axes['J0'],[[8,.1],[8,2.5]])
        self.assertEqual(fiche['joints'][0]['trace'],fiche_nu['joints'][0]['trace'])
        self.assertEqual(fiche['cages'][0]['contour'],fiche_nu['cages'][0]['contour'])

    def test_nom_existant_et_sortie_depot_refuses(self):
        self.produire()
        before={p.name:p.read_bytes() for p in self.output.iterdir()}
        with self.assertRaises(ValueError): self.produire()
        self.assertEqual(before,{p.name:p.read_bytes() for p in self.output.iterdir()})
        with self.assertRaisesRegex(ValueError,'dépôt'): self.produire(nom='autre',sortie=RACINE_DEPOT/'sorties'/'interdit')
        for nom in ('../escape','a.json','', 'a'*65):
            with self.assertRaises(ValueError): self.produire(nom=nom)

    def test_sortie_par_defaut(self):
        self.ecrire()
        with mock.patch.dict(os.environ,{'LOCALAPPDATA':str(self.root/'local')}):
            valider(self.draft,self.csv,'defaut')
        self.assertTrue((self.root/'local'/'ChatoufRevit'/'fiches'/'defaut.json').is_file())

    def test_commandes_et_modification_octet(self):
        self.ecrire()
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(main(['valider',str(self.draft),str(self.csv),'--nom','cli','--sortie',str(self.output)]),0)
            target=self.output/'cli.json'
            self.assertEqual(main(['verifier-fiche',str(target)]),0)
        target.chmod(stat.S_IREAD|stat.S_IWRITE)
        target.write_bytes(target.read_bytes().replace(b'TYPE_MUR_20',b'TYPE_MUR_21',1))
        with contextlib.redirect_stderr(io.StringIO()),contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(main(['verifier-fiche',str(target)]),2)

    def test_format_invalide_meme_avec_empreinte_recalculee(self):
        fiche=self.produire()
        target=self.output/'fiche_test.json'
        fiche['lots']['voiles-reste'].append('INCONNU')
        target.chmod(stat.S_IREAD|stat.S_IWRITE)
        target.write_text(json.dumps(fiche),encoding='utf-8')
        target.with_suffix('.sha256').write_text(hashlib.sha256(target.read_bytes()).hexdigest(),encoding='ascii')
        with self.assertRaises(ValueError): verifier_fiche(target)

    def test_type_incoherent_meme_avec_empreinte_recalculee(self):
        fiche=self.produire()
        target=self.output/'fiche_test.json'
        fiche['voiles'][0]['type']='AUTRE_TYPE'
        target.chmod(stat.S_IREAD|stat.S_IWRITE)
        target.write_text(json.dumps(fiche),encoding='utf-8')
        target.with_suffix('.sha256').write_text(hashlib.sha256(target.read_bytes()).hexdigest(),encoding='ascii')
        with self.assertRaisesRegex(ValueError,'type Revit incohérent'): verifier_fiche(target)

    def test_determinisme_hors_date(self):
        first=self.produire(sortie=self.root/'un')
        second=self.produire(sortie=self.root/'deux')
        first.pop('date'); second.pop('date')
        self.assertEqual(first,second)

    def test_decisions_inconnues_doublons_et_nombre_non_fini(self):
        original=copy.deepcopy(self.rows)
        for row in ({'type':'voile','id':'ABSENT','verdict':'oui'},
                    {'type':'niveau','id':'bas','x1':'Autre'},
                    {'type':'inconnu','id':'X'},
                    {'type':'sol','id':'sols-b','x1':'Niveau B','y1':'TYPE_DALLE','x2':'NaN'}):
            self.rows=original+[row]
            with self.assertRaises(ValueError): self.produire()

    def test_publication_echec_ne_remplace_ni_ne_laisse_de_json(self):
        self.ecrire(); self.output.mkdir()
        (self.output/'prise.sha256').write_text('reserve',encoding='ascii')
        with self.assertRaises(ValueError): valider(self.draft,self.csv,'prise',sortie=self.output)
        self.assertFalse((self.output/'prise.json').exists())
        with mock.patch('lecture_plan.validation.os.chmod',side_effect=OSError('échec simulé')):
            with self.assertRaises((ValueError,OSError)): valider(self.draft,self.csv,'panne',sortie=self.output)
        self.assertFalse((self.output/'panne.json').exists())
        self.assertFalse((self.output/'panne.sha256').exists())
