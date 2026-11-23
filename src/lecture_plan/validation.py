"""Décisions humaines, fiche validée et contrôle d'intégrité (bibliothèque standard)."""
import csv
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import re
import stat

from .outil import COLUMNS, DEFAULT, arrondir, lire_dxf
from .sols import (aire, cross, dedans, distance_segment, intersection, nettoyer_texte,
                   sub, paralleles_joint, reperes_joint, tracer_joint)

RACINE_DEPOT = Path(__file__).resolve().parents[2]
EPS = 1e-8
CLASSES = ('exterieur', 'interieur', 'joint', 'cage')
LOTS = ('voiles-essai', 'voiles-reste', 'joints', 'cages')
TYPES_DECISIONS = {'voile', 'cage', 'joint', 'doute', 'groupe', 'niveau', 'dalle',
                  'type', 'sol', 'classe_defaut', 'voiles_sans_verdict', 'essai'}


def exiger(condition, message):
    if not condition:
        raise ValueError(message)


def texte(value, label):
    exiger(isinstance(value, str) and value.strip() and not any(ord(c)<32 for c in value),
           label+ ' : texte non vide attendu.')
    return value.strip()


def nombre(value, label, csv_value=False):
    if csv_value:
        exiger(isinstance(value,str) and re.fullmatch(r'[+−-]?\d+(?:[.,]\d+)?',value.strip()),
               label+' : nombre décimal fini attendu.')
        value=float(value.strip().replace(',','.').replace('−','-'))
    exiger(type(value) in (int,float) and math.isfinite(value),label+' : nombre fini attendu.')
    return value


def point(value, label):
    exiger(isinstance(value,(list,tuple)) and len(value)==2,label+' : point XY attendu.')
    return tuple(nombre(v,label) for v in value)


def segment(a,b,label,minimum=EPS):
    a,b=point(a,label),point(b,label)
    exiger(math.dist(a,b)>=minimum-EPS and math.dist(a,b)>EPS,label+' : segment trop court.')
    return a,b


def objets_uniques(items,label):
    exiger(isinstance(items,list),label+' : liste attendue.')
    result={}
    for item in items:
        exiger(isinstance(item,dict),label+' : objet attendu.')
        ident=texte(item.get('id'),label+' id')
        exiger(ident not in result,label+' : identifiant dupliqué '+ident)
        result[ident]=item
    return result


def json_lire(data):
    def pairs(items):
        result={}
        for key,value in items:
            exiger(key not in result,'Clé JSON dupliquée : '+key)
            result[key]=value
        return result
    def constante(value):
        raise ValueError('Constante JSON non finie : '+value)
    try:
        return json.loads(data.decode('utf-8-sig'),object_pairs_hook=pairs,parse_constant=constante)
    except (UnicodeError,json.JSONDecodeError) as exc:
        raise ValueError('JSON illisible : '+str(exc)) from exc


def polygone(values,label):
    exiger(isinstance(values,list),label+' : contour attendu.')
    points=[point(p,label) for p in values]
    if len(points)>1 and math.dist(points[0],points[-1])<=EPS: points.pop()
    exiger(len(points)>=3 and len(set(points))==len(points),label+' : contour dégénéré.')
    edges=list(zip(points,points[1:]+points[:1]))
    for i,(a,b) in enumerate(edges):
        segment(a,b,label)
        for j,(c,d) in enumerate(edges):
            if j<=i or j==i+1 or (i==0 and j==len(edges)-1): continue
            hit=intersection(a,b,c,d)
            touch=hit is not None and distance_segment(hit,a,b)<=EPS and distance_segment(hit,c,d)<=EPS
            touch=touch or any(distance_segment(p,c,d)<=EPS for p in (a,b)) or any(distance_segment(p,a,b)<=EPS for p in (c,d))
            exiger(not touch,label+' : contour croisé ou auto-tangent.')
    exiger(abs(aire(points))>EPS,label+' : contour de surface nulle.')
    if aire(points)<0: points.reverse()
    start=min(range(len(points)),key=lambda i:points[i])
    return points[start:]+points[:start]


def dans_zone(p,contour):
    return dedans(p,contour) or any(distance_segment(p,a,b)<=EPS for a,b in zip(contour,contour[1:]+contour[:1]))


def decalage_zone(a,b,zones):
    middle=tuple((a[k]+b[k])/2 for k in (0,1))
    matches=[z for z in zones if dans_zone(middle,z['contour'])]
    exiger(len({z['decalage_m'] for z in matches})<=1,
           'Zones de décalages différents au même milieu de voile : '+', '.join(z['id'] for z in matches))
    return matches[0]['decalage_m'] if matches else 0


def verifier_geometrie_csv(row,wall):
    """Comparer les cinq valeurs de la liste, avant toute exclusion de voile."""
    ident=wall['id']; values={}
    for key in ('x1','y1','x2','y2','epaisseur'):
        try: value=float(row[key].strip().replace(',','.').replace('−','-'))
        except ValueError as exc:
            raise ValueError(ident+' : géométrie CSV manquante ou invalide ('+key+').') from exc
        values[key]=nombre(value,ident+' '+key)
    exiger(isinstance(wall.get('axe'),list) and len(wall['axe'])==2,ident+' : axe du brouillon invalide.')
    a,b=point(wall['axe'][0],ident),point(wall['axe'][1],ident)
    c,d=(values['x1'],values['y1']),(values['x2'],values['y2'])
    close=lambda p,q:all(abs(p[k]-q[k])<=.001+EPS for k in (0,1))
    exiger(((close(a,c) and close(b,d)) or (close(a,d) and close(b,c)))
           and abs(values['epaisseur']-nombre(wall.get('epaisseur'),ident+' épaisseur'))<=.001+EPS,
           ident+' : géométrie CSV différente du brouillon ; reprendre la liste de la dernière analyse.')


def decisions_lire(path,draft,draft_hash):
    known={key:objets_uniques(draft.get(plural,[]),plural) for key,plural in
           (('voile','voiles'),('cage','cages'),('joint','joints'),('doute','doutes'))}
    known['groupe']={f'G{i:04d}':g for i,g in enumerate(draft.get('groupes_doutes',[]),1)}
    rows={}; recorded=[]
    with Path(path).open(encoding='utf-8-sig',newline='') as stream:
        reader=csv.DictReader(stream,delimiter=';')
        exiger(reader.fieldnames is not None and len(set(reader.fieldnames))==len(reader.fieldnames)
               and set(COLUMNS).issubset(reader.fieldnames),'CSV : conserver les colonnes de la liste de vérification.')
        entries=list(reader)
        for number,row in enumerate(entries,2):
            exiger(None not in row and all(v is not None for v in row.values()),f'CSV ligne {number} : colonnes incohérentes.')
        stamps=[r for r in entries if r['type'].strip().lower()=='empreinte_brouillon']
        message='Empreinte du brouillon absente, dupliquée ou différente : reprendre la liste de la dernière analyse.'
        exiger(len(stamps)==1,message)
        exiger(stamps[0]['id'].strip()==draft_hash and
               all(not v.strip() for k,v in stamps[0].items() if k not in ('type','id')),message)
        for number,row in enumerate(entries,2):
            if not any(v.strip() for v in row.values()): continue
            kind=row['type'].strip().lower(); ident=row['id'].strip(); verdict=row['verdict'].strip().lower()
            if kind=='empreinte_brouillon': continue
            if kind=='limite':
                raise ValueError('Ligne limite refusée : tracer une polyligne fermée et sa cote sur LIMITE_NIVEAU, puis fournir --verification.')
            exiger(kind in TYPES_DECISIONS,f'CSV ligne {number} : type inconnu {kind}.')
            texte(ident,f'CSV ligne {number} id')
            key=(kind,ident)
            if kind=='type':
                exiger(ident=='voile','Type attendu : type;voile;<épaisseur en m>;<nom du type> (x1, y1 ; classe facultative en x2).')
                thickness=nombre(row['x1'],'type épaisseur',csv_value=True)
                exiger(thickness>0,'Type : épaisseur non positive.')
                classe=row['x2'].strip().lower()
                exiger(not classe or classe in CLASSES,'Type : classe inconnue '+classe)
                texte(row['y1'],'type Revit')
                key=(kind,str(float(thickness))+':'+classe)
            exiger(key not in rows,f'Décision dupliquée : {kind} {ident}.')
            manuelle=kind=='cage' and ident not in known['cage']
            if manuelle:
                exiger(re.fullmatch(r'CM\d{4}',ident) is not None,
                       f'cage inconnue : {ident} ; une cage déclarée à la main porte un identifiant CM0001, CM0002…')
                exiger(verdict=='oui',ident+' : une cage déclarée à la main exige le verdict oui.')
                for col in ('x1','y1'): nombre(row[col],ident+' '+col,csv_value=True)
                texte(row['x2'],ident+' : voiles de bord (colonne x2)')
            elif kind in known: exiger(ident in known[kind],f'{kind} inconnu : {ident}.')
            if kind=='voile':
                verifier_geometrie_csv(row,known['voile'][ident])
                exiger(verdict in ('','oui','non')+CLASSES,f'{ident} : verdict de voile inconnu.')
            if kind=='cage': exiger(verdict in ('','oui','non'),f'{ident} : verdict de cage inconnu.')
            valid_ids={'niveau':{'bas','haut'},'dalle':{'superieure'},
                       'classe_defaut':{'a_confirmer'},'voiles_sans_verdict':{'oui','non'}}
            if kind in valid_ids: exiger(ident in valid_ids[kind],f'{kind} : identifiant inconnu {ident}.')
            if kind=='voiles_sans_verdict':
                exiger(not any(k[0]==kind for k in rows),'Une seule règle voiles_sans_verdict est permise.')
            clean={'type':kind,'id':ident,'verdict':verdict}
            if kind in ('niveau','dalle','type','classe_defaut','sol'): clean['x1']=row['x1'].strip()
            if kind in ('sol','type'): clean.update(y1=row['y1'].strip(),x2=row['x2'].strip())
            if kind=='type': clean['x2']=classe
            if manuelle: clean.update(x1=row['x1'].strip(),y1=row['y1'].strip(),x2=row['x2'].strip())
            if row['remarque'].strip(): clean['remarque']=row['remarque'].strip()
            rows[key]=clean; recorded.append(clean)
    return rows,sorted(recorded,key=lambda r:(r['type'],r['id'],r.get('x1',''),r.get('x2','')))


def choisir_type(types,wall):
    """Priorité à la classe, puis à l'épaisseur la plus proche (2 mm)."""
    matches=[t for t in types if abs(t['epaisseur']-wall['epaisseur'])<=.002+EPS
             and t['classe'] in (None,wall['classement'])]
    label=f"{wall['id']} : épaisseur {wall['epaisseur']:g} m"
    exiger(matches,label+' sans type ; renseigner type;voile;<épaisseur>;<nom>.')
    specific=[t for t in matches if t['classe']==wall['classement']]
    matches=specific or matches
    delta=min(abs(t['epaisseur']-wall['epaisseur']) for t in matches)
    names={t['type'] for t in matches if abs(abs(t['epaisseur']-wall['epaisseur'])-delta)<=EPS}
    exiger(len(names)==1,label+' : choix de type ambigu.')
    return sorted(names)[0]


def _entites_verification(data,section_cible='ENTITIES'):
    """Métadonnées absentes de lire_dxf : calque des textes et fermeture.

    La syntaxe DXF est vérifiée auparavant par lire_dxf. Les coordonnées,
    normales, textes et segments sont toujours décodés par ce même lecteur.
    """
    try: raw=data.decode('utf-8-sig')
    except UnicodeDecodeError: raw=data.decode('cp1252')
    lines=re.split(r'\r\n|\n|\r',raw)
    if lines[-1]=='': lines.pop()
    pairs=[(int(lines[i].strip()),lines[i+1]) for i in range(0,len(lines),2)]
    section=None; records=[]; active=None
    for i,(code,value) in enumerate(pairs):
        tag=value.strip()
        if code==0 and tag=='SECTION': section=pairs[i+1][1].strip()
        elif code==0 and tag=='ENDSEC': section=None; active=None
        elif section==section_cible:
            if code==0:
                active=[tag,[]]; records.append(active)
            elif active is not None: active[1].append((code,value))
    return records


def refuser_zones_dans_blocs(data,records):
    """Parcourir les définitions atteintes par les INSERT, même imbriqués."""
    def value(record,code,default=None):
        return next((v.strip() for c,v in record[1] if c==code),default)
    definitions={}; active=None
    for record in _entites_verification(data,'BLOCKS'):
        if record[0]=='BLOCK':
            active=value(record,2); definitions[active]=[]
        elif record[0]=='ENDBLK': active=None
        elif active is not None: definitions[active].append(record)
    pending=[(value(r,2),value(r,8,'0')) for r in records if r[0]=='INSERT']
    seen=set()
    while pending:
        name,inherited=pending.pop()
        if (name,inherited) in seen: continue
        seen.add((name,inherited))
        for record in definitions.get(name,[]):
            layer=value(record,8,'0')
            if layer=='0': layer=inherited
            if layer=='LIMITE_NIVEAU':
                raise ValueError('Zone dessinée dans un bloc : redessinez-la directement dans le dessin, sur le calque LIMITE_NIVEAU.')
            if record[0]=='INSERT': pending.append((value(record,2),layer))


def zones_lire(path):
    if path is None: return []
    data=Path(path).read_bytes()
    cfg={**DEFAULT,'calque_structure':'LIMITE_NIVEAU'}
    plan=lire_dxf(data,cfg)
    exiger(plan['unite']==6,'DXF de vérification : unité mètre explicite requise.')
    records=_entites_verification(data); polygons=[]; texts=[]
    refuser_zones_dans_blocs(data,records)
    def value(record,code,default=None):
        return next((v.strip() for c,v in record[1] if c==code),default)
    def decode(record):
        pairs=[(0,'SECTION'),(2,'HEADER'),(9,'$INSUNITS'),(70,6),(0,'ENDSEC'),
               (0,'SECTION'),(2,'ENTITIES'),(0,record[0])]+record[1]+[(0,'ENDSEC'),(0,'EOF')]
        result=lire_dxf(('\n'.join(str(v) for p in pairs for v in p)+'\n').encode('utf-8'),cfg)
        exiger(not result['doutes'] and not result['ignores'],
               'Zone '+value(record,5,'sans handle')+' : géométrie non plane ou courbe non prise en charge.')
        return result
    i=0
    while i<len(records):
        record=records[i]; i+=1
        kind=record[0]; layer=value(record,8,'0')
        if value(record,67,'0')=='1' or value(record,410,'Model') not in ('Model','MODEL',''): continue
        if layer!='LIMITE_NIVEAU': continue
        ident=value(record,5,f'entite-{i}')
        if kind=='INSERT': raise ValueError(ident+' : décomposer les zones insérées sur LIMITE_NIVEAU.')
        if kind in ('TEXT','MTEXT'):
            parsed=decode(record)['textes']
            exiger(len(parsed)==1,ident+' : texte de zone illisible.')
            texts.append((ident,parsed[0])); continue
        if kind not in ('LWPOLYLINE','POLYLINE'): continue  # LINE : aide au tracé, pas une zone.
        flags=int(value(record,70,'0'))
        exiger(flags & 1,ident+' : polyligne de zone ouverte sur LIMITE_NIVEAU.')
        if kind=='POLYLINE':
            exiger(not flags & (2|4|8|16|64),ident+' : polyligne de zone 2D à côtés droits requise.')
            vertices=[]
            while i<len(records) and records[i][0]=='VERTEX':
                vertex=records[i]; i+=1
                exiger(abs(float(value(vertex,30,'0')))<.001,ident+' : sommet de zone hors du plan XY.')
                vertices.extend((c,v) for c,v in vertex[1] if c in (10,20,42))
            exiger(i<len(records) and records[i][0]=='SEQEND',ident+' : fin de polyligne absente.')
            i+=1
            metadata=[(c,v) for c,v in record[1] if c in (5,8,210,220,230)]
            metadata += [(38,value(record,30,'0')),(70,1),(90,sum(c==10 for c,v in vertices))]
            record=['LWPOLYLINE',metadata+vertices]
        decoded=decode(record)['segments']
        exiger(len(decoded)>=3,ident+' : contour de zone incomplet.')
        # Chaque arête du lecteur est triée ; retrouver l'ordre par connexions.
        edges=[(s['a'],s['b']) for s in sorted(decoded,key=lambda s:s['segment'])]
        start=next((p for p in edges[0] if p in edges[-1]),None)
        exiger(start is not None,ident+' : contour de zone non fermé.')
        points=[start]; current=start
        for a,b in edges:
            exiger(current in (a,b),ident+' : segments de zone non chaînés.')
            current=b if current==a else a; points.append(current)
        exiger(current==start,ident+' : contour de zone non fermé.')
        polygons.append((ident,polygone(points,ident)))
    zones=[]; used_text=set(); ids=set()
    for ident,contour in sorted(polygons):
        exiger(ident not in ids,ident+' : identifiant de zone dupliqué.'); ids.add(ident)
        inside=[(tid,t) for tid,t in texts if dedans(t['position'],contour)]
        exiger(len(inside)==1,ident+' : un seul texte de décalage doit être à l’intérieur de la zone.')
        tid,t=inside[0]
        exiger(tid not in used_text,ident+' : texte partagé entre plusieurs zones.'); used_text.add(tid)
        content=nettoyer_texte(t['texte'])
        exiger(re.fullmatch(r'[+−-]\d+(?:[.,]\d+)?',content) is not None,ident+' : cote signée requise.')
        zones.append({'id':ident,'contour':contour,'decalage_m':nombre(content,ident,csv_value=True),'source':'trace'})
    return zones


def classe_proposee(value):
    mapping={'extérieur':'exterieur','intérieur':'interieur','à confirmer':'a_confirmer'}
    result=mapping.get(value,value)
    exiger(result in CLASSES+('a_confirmer',),'Classe proposée inconnue : '+str(value))
    return result


def suffixe(index):
    result=''; index+=1
    while index:
        index,remainder=divmod(index-1,26); result=chr(97+remainder)+result
    return result


# En mètres : marge ajoutée à la demi-épaisseur d'un voile pour dire que son axe est
# sur le bord d'une cage (D-074). Le contour d'une cage proposée est au nu intérieur
# (axe des voiles de bord à une demi-épaisseur), celui d'une cage déclarée à la main
# suit les axes ; 1 cm absorbe les arrondis du dessin sans atteindre un voile voisin.
TOLERANCE_BORD_CAGE = 0.01


def parties_cage(a,b,epaisseur,cages):
    """Découper l'axe a-b en parties dans ou hors des cages confirmées (D-074).

    Renvoie [(début, fin, dans_cage)] en abscisses le long de l'axe, parties voisines
    de même nature réunies. Une partie est dans une cage si elle suit une portion de
    bord, si elle est dans le contour, ou si son milieu est à moins d'une
    demi-épaisseur plus TOLERANCE_BORD_CAGE du contour. Les coupes sont aux
    croisements du contour, aux bouts des portions de bord alignées et au pied des
    sommets du contour proches de l'axe. Une partie de moins de 0,30 m au bout de
    l'axe (prolongement au-delà du bord) est rattachée à sa voisine.
    """
    length=math.dist(a,b); u=tuple(v/length for v in sub(b,a))
    if not cages: return [(0.,length,False)]
    marge=epaisseur/2+TOLERANCE_BORD_CAGE
    project=lambda p:sum(x*y for x,y in zip(sub(p,a),u))
    ecart=lambda p:abs(cross(u,sub(p,a)))
    cuts={0.,length}; suivies=[]
    for cage in cages:
        contour=cage['contour']
        for c,d in zip(contour,contour[1:]+contour[:1]):
            hit=intersection(a,b,c,d)
            if hit is not None and distance_segment(hit,a,b)<=1e-6 and distance_segment(hit,c,d)<=1e-6:
                cuts.add(project(hit))
        for v in contour:
            if ecart(v)<=marge: cuts.add(project(v))
        for p in cage['portions_bord']:
            c,d=p['debut'],p['fin']
            if max(ecart(c),ecart(d))<=1e-6:  # Portion alignée sur l'axe : coupe à ses bouts.
                lo,hi=sorted((project(c),project(d))); cuts.update((lo,hi)); suivies.append((lo,hi))
    positions=sorted(t for t in cuts if -EPS<=t<=length+EPS)
    positions=[max(0.,min(length,t)) for t in positions]
    def dans(t):
        p=tuple(a[k]+t*u[k] for k in (0,1))
        if any(lo-EPS<=t<=hi+EPS for lo,hi in suivies): return True
        return any(dedans(p,c['contour']) or
                   min(distance_segment(p,q,r) for q,r in zip(c['contour'],c['contour'][1:]+c['contour'][:1]))<=marge
                   for c in cages)
    runs=[]
    for start,end in zip(positions,positions[1:]):
        if end-start<=EPS: continue
        flag=dans((start+end)/2)
        if runs and runs[-1][2]==flag: runs[-1]=(runs[-1][0],end,flag)
        else: runs.append((start,end,flag))
    def reunir(runs):
        result=[]
        for run in runs:
            if result and result[-1][2]==run[2]: result[-1]=(result[-1][0],run[1],run[2])
            else: result.append(run)
        return result
    # Bouts de moins de 0,30 m créés par la coupe de cage : rattachés au morceau voisin.
    while len(runs)>1 and runs[0][1]-runs[0][0]<.30-EPS:
        runs=reunir([(runs[0][0],runs[1][1],runs[1][2])]+runs[2:])
    while len(runs)>1 and runs[-1][1]-runs[-1][0]<.30-EPS:
        runs=reunir(runs[:-2]+[(runs[-2][0],runs[-1][1],runs[-2][2])])
    return runs or [(0.,length,False)]


def cages_geometrie(cages):
    """Contours validés et portions de bord des cages, pour parties_cage."""
    return [{'contour':polygone(c['contour'],c['id']),
             'portions_bord':[{'debut':point(p['debut'],c['id']),'fin':point(p['fin'],c['id'])}
                              for p in c['portions_bord']]} for c in cages]


def couper_voile(wall,classe,joints,cages=()):
    """Coupes des joints confirmés, puis coupe d'un voile intérieur au bord des cages (D-074)."""
    ident=wall['id']; a,b=segment(*wall['axe'],ident,minimum=.30)
    length=math.dist(a,b); u=tuple(v/length for v in sub(b,a)); cuts=[]
    for joint in sorted(joints,key=lambda j:j['id']):
        if ident not in joint.get('voiles_coupes',[]): continue
        trace=joint.get('trace')
        exiger(isinstance(trace,list) and len(trace)==2,ident+' : joint '+joint['id']+' sans trace exploitable.')
        c,d=segment(*trace,joint['id'])
        hit=intersection(a,b,c,d)
        exiger(hit is not None and distance_segment(hit,a,b)<=EPS and distance_segment(hit,c,d)<=EPS,
               ident+' : trace locale du joint '+joint['id']+' ne traverse pas son axe.')
        t=sum(x*y for x,y in zip(sub(hit,a),u))
        exiger(EPS<t<length-EPS,ident+' : coupe du joint en extrémité, morceau de moins de 0,30 m.')
        cuts.append(t)
    runs=parties_cage(a,b,wall['epaisseur'],cages) if classe=='interieur' else [(0.,length,False)]
    cuts+=[end for _,end,_ in runs[:-1]]
    positions=[0.]
    for t in sorted(cuts):
        if t-positions[-1]>EPS and length-t>EPS: positions.append(t)
    positions.append(length)
    parts=[]
    for i,(start,end) in enumerate(zip(positions,positions[1:])):
        child=ident+suffixe(i) if len(positions)>2 else ident
        exiger(end-start>=.30-EPS,child+' : voile de moins de 0,30 m après coupe.')
        middle=(start+end)/2
        cage=any(lo<=middle<=hi and flag for lo,hi,flag in runs)
        parts.append({'id':child,'classement':'cage' if cage else classe,'debut':tuple(a[k]+start*u[k] for k in (0,1)),
                      'fin':tuple(a[k]+end*u[k] for k in (0,1)),
                      'epaisseur':wall['epaisseur']})
    return parts


def cages_finales(cages,children):
    result=[]
    for cage in sorted(cages,key=lambda c:c['id']):
        ident=cage['id']; portions=[]
        for source in cage['voiles_bord']:
            exiger(source in children,ident+' : voile de bord exclu '+source)
        for p in cage['portions_bord']:
            exiger(p['id'] in children,ident+' : portion de voile exclu '+p['id'])
            c,d=segment(p['debut'],p['fin'],ident)
            for w in children[p['id']]:
                a,b=w['debut'],w['fin']; length=math.dist(a,b); u=tuple(v/length for v in sub(b,a))
                exiger(max(abs(cross(u,sub(v,a))) for v in (c,d))<=1e-6,ident+' : portion hors axe '+p['id'])
                lo,hi=sorted(sum(x*y for x,y in zip(sub(v,a),u)) for v in (c,d))
                lo,hi=max(0,lo),min(length,hi)
                if hi-lo<=EPS: continue
                ends=sorted(tuple(a[k]+t*u[k] for k in (0,1)) for t in (lo,hi))
                portions.append({'id':w['id'],'debut':ends[0],'fin':ends[1]})
        portions.sort(key=lambda p:(p['id'],p['debut'],p['fin']))
        exiger(portions,ident+' : cage sans portion de voile conservée.')
        for source in cage['voiles_bord']:
            exiger(any(p['id'] in {w['id'] for w in children[source]} for p in portions),
                   ident+' : aucune portion conservée pour '+source)
        result.append({'id':ident,'voiles':sorted({p['id'] for p in portions}),
                       'portions_bord':portions,'contour':polygone(cage['contour'],ident)})
    return result


# Même limite de prolongement que le calcul des sols (D-069) : 1,75 fois l'épaisseur.
FACTEUR_PROLONGEMENT_CAGE = 1.75


def cage_manuelle(row,kept):
    """Cage absente du brouillon : plus petit anneau des voiles listés autour du point (D-070).

    Les axes sont prolongés de 1,75 fois leur épaisseur pour se rejoindre ; les bouts
    pendants sont retirés. Les voiles intérieurs sont ensuite reclassés ou coupés au
    bord de la cage par couper_voile (D-074).
    """
    ident=row['id']
    p=(nombre(row['x1'],ident+' x1',csv_value=True),nombre(row['y1'],ident+' y1',csv_value=True))
    ids=[i for i in re.split(r'[\s,]+',row['x2'].strip()) if i]
    exiger(len(ids)>=2 and len(ids)==len(set(ids)),ident+' : au moins deux voiles de bord distincts attendus.')
    walls=[]
    for i in ids:
        exiger(i in kept,ident+' : voile de bord inconnu ou exclu '+i)
        walls.append(kept[i])
    nodes=[]
    def node(q):
        for k,r in enumerate(nodes):
            if math.dist(q,r)<=1e-6: return k
        nodes.append(q); return len(nodes)-1
    segs=[]
    for w in walls:
        a,b=(tuple(v) for v in w['axe']); length=math.dist(a,b); u=tuple(v/length for v in sub(b,a))
        e=FACTEUR_PROLONGEMENT_CAGE*nombre(w['epaisseur'],w['id']+' épaisseur')
        segs.append((w['id'],tuple(a[k]-e*u[k] for k in (0,1)),tuple(b[k]+e*u[k] for k in (0,1))))
    def param(q,a,b):
        v=sub(b,a); return sum(x*y for x,y in zip(sub(q,a),v))/sum(x*x for x in v)
    edges={}
    for i,(wid,a,b) in enumerate(segs):
        cuts=[a,b]
        for j,(_,c,d) in enumerate(segs):
            if i==j: continue
            hit=intersection(a,b,c,d)
            if hit is not None:
                if distance_segment(hit,a,b)<=1e-6 and distance_segment(hit,c,d)<=1e-6: cuts.append(hit)
            else:  # Axes parallèles : seuls les axes confondus se coupent.
                cuts += [q for q in (c,d) if distance_segment(q,a,b)<=1e-6]
        ordered=sorted({node(q) for q in cuts},key=lambda k:param(nodes[k],a,b))
        for m,n in zip(ordered,ordered[1:]):
            if m!=n: edges.setdefault(frozenset((m,n)),set()).add(wid)
    neighbours={}
    for key in edges:
        m,n=tuple(key); neighbours.setdefault(m,set()).add(n); neighbours.setdefault(n,set()).add(m)
    pending=[k for k,v in neighbours.items() if len(v)<2]
    while pending:  # Retirer les bouts pendants, prolongements compris.
        k=pending.pop()
        for n in neighbours.pop(k,set()):
            edges.pop(frozenset((k,n)),None)
            if n in neighbours:
                neighbours[n].discard(k)
                if len(neighbours[n])<2: pending.append(n)
    angle=lambda m,n:math.atan2(nodes[n][1]-nodes[m][1],nodes[n][0]-nodes[m][0])
    order={k:sorted(v,key=lambda n:angle(k,n)) for k,v in neighbours.items()}
    seen=set(); faces=[]
    for m in order:
        for n in order[m]:
            if (m,n) in seen: continue
            face=[]; start=(m,n)
            while (m,n) not in seen:
                seen.add((m,n)); face.append(m)
                around=order[n]; m,n=n,around[(around.index(m)-1)%len(around)]
            m,n=start
            poly=[nodes[k] for k in face]
            if aire(poly)>EPS and dedans(p,poly): faces.append((aire(poly),face))
    exiger(faces,ident+" : le point n'est dans aucun anneau fermé formé par les voiles listés.")
    face=min(faces)[1]
    portions=[]; bords=set()
    for m,n in zip(face,face[1:]+face[:1]):
        for wid in sorted(edges[frozenset((m,n))]):
            portions.append({'id':wid,'debut':nodes[m],'fin':nodes[n]}); bords.add(wid)
    exiger(bords==set(ids),ident+" : voiles listés hors de l'anneau : "+', '.join(sorted(set(ids)-bords)))
    return {'id':ident,'voiles_bord':sorted(ids),'portions_bord':portions,'contour':[nodes[k] for k in face]}


def voisins_joint(first,second):
    """Axes parallèles, recouvrement positif, écart inférieur à 1,50 m."""
    if not paralleles_joint(first,second): return False
    a,b=first['axe']; c,d=second['axe']
    length=math.dist(a,b); u=tuple(v/length for v in sub(b,a)); n=(-u[1],u[0])
    project=lambda p:sum(x*y for x,y in zip(sub(p,a),u))
    start,end=sorted((project(c),project(d)))
    lo,hi=max(0,start),min(length,end)
    if hi-lo<=EPS: return False
    for t in (lo,hi):
        p=tuple(a[k]+t*u[k] for k in (0,1))
        q=intersection(p,tuple(p[k]+n[k] for k in (0,1)),c,d)
        if q is None or math.dist(p,q)>=1.50: return False
    return True


# En mètres : écart maximal dans l'axe entre deux voiles de joint alignés bout à
# bout, séparés par une ouverture que la ligne du joint franchit (D-072).
ECART_MAX_JOINT_ALIGNE = 3.0
# En mètres : marge sur l'écart en travers de deux voiles de joint alignés. Un voile
# décalé d'exactement son épaisseur (faces alignées) dépasse souvent cette épaisseur
# de quelques dixièmes de millimètre dans le plan.
TOLERANCE_JOINT_ALIGNE = 0.01


def alignes_joint(first,second):
    """Axes parallèles à 2° près, bout à bout : écart en travers au plus égal à la
    plus grande épaisseur des deux plus TOLERANCE_JOINT_ALIGNE, écart dans l'axe
    d'au plus ECART_MAX_JOINT_ALIGNE."""
    if not paralleles_joint(first,second): return False
    a,b=first['axe']; c,d=second['axe']
    length=math.dist(a,b); u=tuple(v/length for v in sub(b,a)); n=(-u[1],u[0])
    largest=max(first['epaisseur'],second['epaisseur'])
    if max(abs(sum(x*y for x,y in zip(sub(p,a),n))) for p in (c,d))>largest+TOLERANCE_JOINT_ALIGNE+EPS: return False
    start,end=sorted(sum(x*y for x,y in zip(sub(p,a),u)) for p in (c,d))
    return max(0,start-length,-end)<=ECART_MAX_JOINT_ALIGNE+EPS


def joints_confirmes(kept):
    """Groupes connexes des seuls voiles ayant reçu le verdict joint."""
    pending=sorted((w for w in kept if w['classement']=='joint'),key=lambda w:w['id'])
    result=[]
    while pending:
        group=[pending.pop(0)]; changed=True
        while changed:
            changed=False
            for other in pending[:]:
                if any(voisins_joint(w,other) or alignes_joint(w,other) or alignes_joint(other,w)
                       for w in group):
                    group.append(other); pending.remove(other); changed=True
        ident=f'JC{len(result)+1:04d}'
        reference=min(group,key=lambda w:(-math.dist(*w['axe']),w['id']))
        a,b=sorted(tuple(p) for p in reference['axe'])
        length=math.dist(a,b); u=tuple(v/length for v in sub(b,a)); n=(-u[1],u[0])
        vertices=[p for w in group for p in w['axe']]
        along=[sum(x*y for x,y in zip(sub(p,a),u)) for p in vertices]
        across=[sum(x*y for x,y in zip(sub(p,a),n)) for p in vertices]
        middle=(min(across)+max(across))/2
        axis=[tuple(a[k]+t*u[k]+middle*n[k] for k in (0,1)) for t in (min(along),max(along))]
        ids=sorted(w['id'] for w in group)
        trace,cuts,unbounded,linked=tracer_joint(kept,axis,ids,raccorder=True)
        exiger(not unbounded,ident+' : Tracé du joint non borné à 30 m.')
        segment(*trace,ident)
        result.append({'id':ident,'voiles':ids,'trace':trace,'voiles_coupes':cuts,'voiles_raccordes':linked})
    return result


def joints_finales(joints,children):
    """Référencer les morceaux effectivement présents dans la fiche validée."""
    result=[]
    for joint in joints:
        trace=joint['trace']
        cuts=sorted(w['id'] for ident in joint['voiles_coupes'] for w in children[ident]
                    if any(distance_segment(p,*trace)<=EPS for p in (w['debut'],w['fin'])))
        item={'id':joint['id'],'trace':trace,'voiles_coupes':cuts,
              'voiles':sorted(w['id'] for ident in joint['voiles'] for w in children[ident])}
        # Voiles terminaux raccordés : le morceau qui touche un bout du tracé.
        linked=sorted(w['id'] for ident in joint.get('voiles_raccordes',[]) for w in children[ident]
                      if any(raccord_joint(p,w['debut'],w['fin'],w['epaisseur']) for p in trace))
        if linked: item['voiles_raccordes']=linked
        result.append(item)
    return result


def raccord_joint(p,a,b,epaisseur,tolerance=EPS):
    """Bout de tracé sur la droite de l'axe a-b, à au plus une demi-épaisseur du segment."""
    length=math.dist(a,b)
    if length<=EPS: return False
    u=tuple(v/length for v in sub(b,a))
    return abs(cross(u,sub(p,a)))<=tolerance and distance_segment(p,a,b)<=epaisseur/2+tolerance


def construire(draft,rows,decisions,nom,draft_hash,zones):
    exiger(isinstance(draft,dict) and draft.get('version_fiche')==2 and draft.get('statut')=='brouillon',
           'Une fiche brouillon version 2 est requise.')
    units=draft.get('unites')
    exiger(isinstance(units,dict) and units.get('coordonnees')=='mètres','Unités du brouillon non confirmées en mètres.')
    exiger(not any(d.get('gravite')=='bloquant' for d in draft.get('doutes',[])),
           'Le brouillon comporte des doutes bloquants.')
    walls=objets_uniques(draft.get('voiles'), 'voiles')
    markers=objets_uniques(draft.get('joints',[]),'joints proposés')
    cages=objets_uniques(draft.get('cages',[]),'cages')
    def cellule(kind,ident,required=True):
        row=rows.get((kind,ident))
        if row is None:
            exiger(not required,f'Ligne obligatoire absente : {kind} {ident}.')
            return None
        return texte(row.get('x1'),f'{kind} {ident}')
    niveaux={k:cellule('niveau',k) for k in ('bas','haut')}
    dalle=cellule('dalle','superieure',False)
    if dalle is not None:
        dalle=nombre(dalle,'dalle superieure',csv_value=True); exiger(dalle>0,'Épaisseur de dalle non positive.')
    default=cellule('classe_defaut','a_confirmer',False)
    exiger(default is None or default in ('interieur','exterieur'),'classe_defaut : interieur ou exterieur attendu.')
    garder_vides=('voiles_sans_verdict','oui') in rows
    confirmed=[c for ident,c in sorted(cages.items()) if rows.get(('cage',ident),{}).get('verdict')=='oui']
    manuelles=[r for (kind,ident),r in sorted(rows.items()) if kind=='cage' and ident not in cages]
    confirmed_ids={v for c in confirmed for v in c['voiles_bord']}
    ouverts=[]; kept=[]
    for ident,w in sorted(walls.items()):
        proposed=classe_proposee(w.get('classement'))
        verdict=rows.get(('voile',ident),{}).get('verdict','')
        if verdict=='non': continue
        if not verdict:
            if not garder_vides:
                ouverts.append({'type':'voile','id':ident,'motif':'Voile sans verdict : exclu.'}); continue
            verdict='oui'
        selected=proposed if verdict=='oui' else verdict
        exiger(selected!='joint' or verdict=='joint',ident+' : verdict joint explicite obligatoire.')
        if selected=='a_confirmer':
            exiger(default is not None,ident+' : classe à confirmer, préciser une classe ou classe_defaut.')
            selected=default
        if verdict=='oui' and selected=='cage' and ident not in confirmed_ids:
            ouverts.append({'type':'voile','id':ident,'motif':'Voile de cage proposée non confirmée : exclu.'}); continue
        exiger(selected in CLASSES,ident+' : classe de voile invalide.')
        exiger(isinstance(w.get('axe'),list) and len(w['axe'])==2,ident+' : axe absent.')
        exiger(nombre(w.get('epaisseur'),ident+' épaisseur')>0,ident+' : épaisseur non positive.')
        a,b=segment(*w['axe'],ident,minimum=.30)
        kept.append(dict(w,axe=[a,b],classement=selected))
    kept_by_id={w['id']:w for w in kept}
    confirmed=confirmed+[cage_manuelle(r,kept_by_id) for r in manuelles]
    joints=joints_confirmes(kept)
    joint_walls=[w for w in kept if w['classement']=='joint']
    for ident,marker in sorted(markers.items()):
        positions=[point(r.get('position'),ident+' repère JD') for r in reperes_joint(marker)]
        if any(not any(distance_segment(p,*w['axe'])<3 for w in joint_walls) for p in positions):
            ouverts.append({'type':'joint','id':ident,'motif':'Repère JD sans voile de joint confirmé'})
    # Voiles intérieurs dans une cage confirmée ou sur son bord : classe cage, coupés au bord (D-074).
    geometrie=cages_geometrie(confirmed)
    children={w['id']:couper_voile(w,w['classement'],joints,geometrie) for w in kept}
    final_walls=sorted((w for parts in children.values() for w in parts),key=lambda w:w['id'])
    by_id=objets_uniques(final_walls,'voiles après coupe')
    for w in final_walls: w['decalage_bas_m']=decalage_zone(w['debut'],w['fin'],zones)
    selected_classes={w['classement'] for w in final_walls}
    exiger('interieur' not in selected_classes or dalle is not None,'Ligne dalle superieure obligatoire pour les voiles intérieurs.')
    types=sorted(({'epaisseur':nombre(row['x1'],'type épaisseur',csv_value=True),
                   'type':texte(row['y1'],'type Revit'),'classe':row['x2'] or None}
                  for (kind,_),row in rows.items() if kind=='type'),
                 key=lambda t:(t['epaisseur'],t['classe'] or '',t['type']))
    for w in final_walls: w['type']=choisir_type(types,w)
    sols=[]
    for (kind,ident),row in sorted(rows.items()):
        if kind!='sol': continue
        exiger(ident.startswith('sols-') and len(ident)>5,'Nom de lot de sol attendu : sols-…')
        sols.append({'lot':ident,'niveau':texte(row['x1'],ident+' niveau'),
                     'type':texte(row['y1'],ident+' type'),'decalage_m':nombre(row['x2'],ident,csv_value=True)})
    exiger(sols,'Au moins une ligne sol est obligatoire.')
    essais=[]
    requested=[ident for kind,ident in sorted(rows) if kind=='essai']
    if requested:
        exiger(len(requested)<=5,'Au plus cinq voiles d’essai.')
        for ident in requested:
            parts=children.get(ident) or ([by_id[ident]] if ident in by_id else [])
            exiger(parts,'Essai : voile inconnu ou exclu '+ident)
            exiger(all(w['classement'] in ('exterieur','interieur') for w in parts),ident+' : les joints et cages gardent leur lot.')
            essais.extend(w['id'] for w in parts)
        exiger(len(essais)==len(set(essais)) and len(essais)<=5,'Au plus cinq voiles d’essai distincts, après coupe.')
    else:
        essais=[w['id'] for w in sorted(final_walls,key=lambda w:(-math.dist(w['debut'],w['fin']),w['id']))
                if w['classement']=='exterieur'][:5]
    lots={lot:[] for lot in LOTS}
    lots.update({s['lot']:[] for s in sols})
    for w in final_walls:
        lot='joints' if w['classement']=='joint' else 'cages' if w['classement']=='cage' else 'voiles-essai' if w['id'] in essais else 'voiles-reste'
        w['lot']=lot; lots[lot].append(w['id'])
    for i,g in enumerate(draft.get('groupes_doutes',[]),1):
        ident=f'G{i:04d}'
        if not rows.get(('groupe',ident),{}).get('verdict'):
            ouverts.append({'type':'groupe','id':ident,'motif':texte(g.get('motif'),ident)})
    for ident in sorted(cages):
        if not rows.get(('cage',ident),{}).get('verdict'):
            ouverts.append({'type':'cage','id':ident,'motif':'Cage proposée sans confirmation.'})
    fiche={'version_fiche':2,'statut':'validee','nom':nom,'date':datetime.now(timezone.utc).isoformat(timespec='seconds'),
           'source':draft.get('source'),'fiche_brouillon_sha256':draft_hash,'etage':draft.get('etage'),
           'niveaux':niveaux,'dalle_superieure_m':dalle,'types':types,'voiles':final_walls,
           'cages':cages_finales(confirmed,children),'joints':joints_finales(joints,children),
           'zones':zones,'sols':sols,'lots':lots,
           'doutes_ouverts':sorted(ouverts,key=lambda d:(d['type'],d['id'])),'decisions':decisions}
    return arrondir(fiche)


def nom_valide(nom):
    exiger(isinstance(nom,str) and re.fullmatch(r'[A-Za-z0-9_-]{1,64}',nom) is not None,
           'Nom : 1 à 64 lettres ASCII, chiffres, tirets ou caractères soulignés, sans extension.')
    exiger(nom.upper() not in {'CON','PRN','AUX','NUL'} | {p+str(i) for p in ('COM','LPT') for i in range(1,10)},
           'Nom réservé par Windows.')


def cles(obj,expected,label):
    exiger(isinstance(obj,dict) and set(obj)==set(expected),label+' : champs absents ou inattendus.')


def empreinte_forme(value,label):
    exiger(isinstance(value,str) and re.fullmatch(r'[0-9a-f]{64}',value) is not None,label+' : SHA-256 invalide.')


def verifier_joints(fiche,walls):
    used=set()
    for ident,joint in objets_uniques(fiche['joints'],'joints confirmés').items():
        # « voiles_raccordes » est facultatif : absent quand aucun bout n'est raccordé.
        expected=('id','voiles','trace','voiles_coupes')
        cles(joint,expected+(('voiles_raccordes',) if 'voiles_raccordes' in joint else ()),ident)
        exiger(isinstance(joint['trace'],list) and len(joint['trace'])==2,ident+' : trace invalide.')
        a,b=segment(*joint['trace'],ident)
        linked=joint.get('voiles_raccordes',[])
        exiger(isinstance(linked,list) and ('voiles_raccordes' not in joint or linked),
               ident+' : voiles raccordés invalides.')
        for key in ('voiles','voiles_coupes','voiles_raccordes'):
            if key not in joint: continue
            ids=joint[key]
            exiger(isinstance(ids,list) and all(isinstance(i,str) and i in walls for i in ids)
                   and len(ids)==len(set(ids)),ident+' : références de voiles invalides.')
        exiger(joint['voiles'] and not used.intersection(joint['voiles']),ident+' : groupe vide ou voile déjà affecté.')
        used.update(joint['voiles'])
        for source in joint['voiles']:
            exiger(walls[source]['classement']=='joint',ident+' : voile non confirmé joint '+source)
        for source in joint['voiles_coupes']:
            w=walls[source]; axis={'axe':[w['debut'],w['fin']]}
            exiger(source not in joint['voiles'] and not paralleles_joint({'axe':[a,b]},axis)
                   and any(distance_segment(p,a,b)<=1e-6 for p in axis['axe']),
                   ident+' : morceau incohérent avec la coupe '+source)
        for source in linked:
            w=walls[source]; axis={'axe':[w['debut'],w['fin']]}
            exiger(source not in joint['voiles'] and source not in joint['voiles_coupes']
                   and not paralleles_joint({'axe':[a,b]},axis)
                   and any(raccord_joint(p,w['debut'],w['fin'],w['epaisseur'],1e-6) for p in (a,b)),
                   ident+' : voile raccordé incohérent '+source)
        for p in (a,b):
            exiger(any(distance_segment(p,walls[i]['debut'],walls[i]['fin'])<=1e-6
                       for i in joint['voiles_coupes']) or
                   any(raccord_joint(p,walls[i]['debut'],walls[i]['fin'],walls[i]['epaisseur'],1e-6)
                       for i in linked),ident+' : trace sans voile terminal.')
    exiger(used=={i for i,w in walls.items() if w['classement']=='joint'},'Groupes de joints incomplets.')
    decisions=[d for d in fiche['decisions'] if d['type']=='voile']
    for ident in sorted(used):
        matches=[d for d in decisions if ident==d['id'] or re.fullmatch(re.escape(d['id'])+r'[a-z]+',ident)]
        decision=max(matches,key=lambda d:len(d['id'])) if matches else None
        exiger(decision is not None and decision['verdict']=='joint',ident+' : verdict joint explicite absent.')


def verifier_format(fiche):
    cles(fiche,('version_fiche','statut','nom','date','source','fiche_brouillon_sha256','etage','niveaux',
                'dalle_superieure_m','types','voiles','cages','joints','zones','sols','lots','doutes_ouverts','decisions'),'Fiche')
    exiger(type(fiche['version_fiche']) is int and fiche['version_fiche']==2 and fiche['statut']=='validee',
           'Fiche validée version 2 requise.')
    nom_valide(fiche['nom'])
    try: date=datetime.fromisoformat(fiche['date'])
    except (ValueError,TypeError) as exc: raise ValueError('Date ISO UTC invalide.') from exc
    exiger(date.utcoffset() is not None and date.utcoffset().total_seconds()==0,'Date ISO UTC requise.')
    cles(fiche['source'],('fichier','sha256'),'source')
    texte(fiche['source']['fichier'],'source fichier'); empreinte_forme(fiche['source']['sha256'],'source')
    empreinte_forme(fiche['fiche_brouillon_sha256'],'brouillon')
    exiger(fiche['etage'] is None or isinstance(fiche['etage'],str),'Étiquette étage invalide.')
    cles(fiche['niveaux'],('bas','haut'),'niveaux')
    for value in fiche['niveaux'].values(): texte(value,'niveau')
    if fiche['dalle_superieure_m'] is not None:
        exiger(nombre(fiche['dalle_superieure_m'],'dalle')>0,'Épaisseur de dalle non positive.')
    types=fiche['types']
    exiger(isinstance(types,list),'Table des types par épaisseur attendue.')
    seen_types=set()
    for t in types:
        cles(t,('epaisseur','type','classe'),'type')
        exiger(nombre(t['epaisseur'],'type épaisseur')>0,'Type : épaisseur non positive.')
        texte(t['type'],'type Revit')
        exiger(t['classe'] is None or t['classe'] in CLASSES,'Type : classe invalide.')
        key=(t['epaisseur'],t['classe'])
        exiger(key not in seen_types,'Type dupliqué.'); seen_types.add(key)
    zones=objets_uniques(fiche['zones'],'zones')
    for ident,z in zones.items():
        cles(z,('id','contour','decalage_m','source'),ident)
        polygone(z['contour'],ident); nombre(z['decalage_m'],ident)
        exiger(z['source']=='trace',ident+' : une zone doit venir du tracé utilisateur.')
    walls=objets_uniques(fiche['voiles'],'voiles')
    for ident,w in walls.items():
        cles(w,('id','classement','debut','fin','epaisseur','type','decalage_bas_m','lot'),ident)
        a,b=segment(w['debut'],w['fin'],ident,minimum=.30)
        exiger(w['classement'] in CLASSES,ident+' : classement invalide.')
        exiger(nombre(w['epaisseur'],ident)>0,ident+' : épaisseur non positive.')
        exiger(w['type']==choisir_type(types,w),ident+' : type Revit incohérent avec son épaisseur et sa classe.')
        offset=nombre(w['decalage_bas_m'],ident)
        exiger(abs(offset-decalage_zone(a,b,list(zones.values())))<=EPS,ident+' : décalage incohérent avec les zones.')
        if w['classement']=='interieur': exiger(fiche['dalle_superieure_m'] is not None,'Dalle supérieure requise pour les voiles intérieurs.')
    exiger(isinstance(fiche['sols'],list) and fiche['sols'],'Au moins un sol sans contour est requis.')
    sol_lots=set()
    for s in fiche['sols']:
        cles(s,('lot','niveau','type','decalage_m'),'sol')
        lot=texte(s['lot'],'lot sol')
        exiger(lot.startswith('sols-') and len(lot)>5 and lot not in sol_lots,'Lot de sol invalide ou dupliqué.')
        sol_lots.add(lot); texte(s['niveau'],'niveau sol'); texte(s['type'],'type sol'); nombre(s['decalage_m'],'décalage sol')
    lots=fiche['lots']
    cles(lots,set(LOTS)|sol_lots,'lots')
    seen=set()
    for lot,ids in sorted(lots.items()):
        exiger(isinstance(ids,list) and all(isinstance(i,str) for i in ids),lot+' : liste d’identifiants attendue.')
        if lot in sol_lots: exiger(not ids,lot+' : un lot de sols ne contient pas de voiles.')
        if lot=='voiles-essai': exiger(len(ids)<=5,'Au plus cinq voiles d’essai.')
        for ident in ids:
            exiger(ident in walls and ident not in seen,lot+' : voile absent ou affecté plusieurs fois '+ident)
            seen.add(ident); w=walls[ident]
            exiger(w['lot']==lot,ident+' : lot incohérent.')
            allowed=('joint',) if lot=='joints' else ('cage',) if lot=='cages' else ('exterieur','interieur')
            exiger(w['classement'] in allowed,ident+' : classe incompatible avec son lot.')
    exiger(seen==set(walls),'Des voiles ne figurent dans aucun lot.')
    for ident,cage in objets_uniques(fiche['cages'],'cages').items():
        cles(cage,('id','voiles','portions_bord','contour'),ident)
        polygone(cage['contour'],ident)
        ids=cage['voiles']
        exiger(isinstance(ids,list) and all(isinstance(i,str) for i in ids) and len(ids)==len(set(ids)) and set(ids)<=set(walls),ident+' : voiles de cage invalides.')
        exiger(isinstance(cage['portions_bord'],list) and cage['portions_bord'],ident+' : portions de bord absentes.')
        used=set()
        for p in cage['portions_bord']:
            cles(p,('id','debut','fin'),ident+' portion')
            exiger(p['id'] in walls,ident+' : portion sans voile.')
            a,b=segment(p['debut'],p['fin'],ident); w=walls[p['id']]
            exiger(max(distance_segment(v,w['debut'],w['fin']) for v in (a,b))<=1e-6,ident+' : portion hors axe du voile.')
            used.add(p['id'])
        exiger(used==set(ids),ident+' : portions et liste de voiles différentes.')
    # Classe des voiles par rapport aux cages confirmées, même règle que la validation (D-074).
    geometrie=cages_geometrie(list(objets_uniques(fiche['cages'],'cages').values()))
    for ident,w in walls.items():
        if w['classement'] not in ('cage','interieur'): continue
        runs=parties_cage(tuple(w['debut']),tuple(w['fin']),w['epaisseur'],geometrie)
        if w['classement']=='cage':
            exiger(any(flag for *_,flag in runs),ident+' : voile de cage hors de toute cage confirmée.')
        else:
            exiger(not any(flag for *_,flag in runs),ident+' : voile intérieur dans une cage confirmée, classe cage attendue.')
    for key in ('decisions','doutes_ouverts'):
        exiger(isinstance(fiche[key],list),key+' : liste attendue.')
        seen=set()
        for item in fiche[key]:
            exiger(isinstance(item,dict) and all(isinstance(v,str) for v in item.values()),key+' : objet textuel attendu.')
            kind=item.get('type'); ident=texte(item.get('id'),key+' id')
            decision_key=(kind,ident)
            if kind=='type':
                exiger(ident=='voile','Type attendu : type;voile;<épaisseur>;<nom>.')
                thickness=nombre(item.get('x1'),'type épaisseur',csv_value=True)
                classe=item.get('x2','')
                exiger(thickness>0 and (not classe or classe in CLASSES),'Décision type invalide.')
                texte(item.get('y1'),'type Revit')
                decision_key=(kind,str(float(thickness))+':'+classe)
            exiger(kind in TYPES_DECISIONS and decision_key not in seen,key+' : type inconnu ou entrée dupliquée.')
            seen.add(decision_key)
            if key=='decisions':
                exiger('verdict' in item and set(item)<={'type','id','verdict','x1','y1','x2','remarque'},'Décision mal formée.')
            else: cles(item,('type','id','motif'),'doute ouvert')
    verifier_joints(fiche,walls)
    return {lot:len(ids) for lot,ids in sorted(lots.items())}


def destination(sortie):
    if sortie is None:
        local=os.environ.get('LOCALAPPDATA')
        exiger(bool(local),'LOCALAPPDATA absent : préciser --sortie hors du dépôt.')
        sortie=Path(local)/'ChatoufRevit'/'fiches'
    result=Path(sortie).expanduser().resolve()
    exiger(result!=RACINE_DEPOT and RACINE_DEPOT not in result.parents,'Sortie sous le dépôt refusée.')
    return result


def publier(fiche,folder):
    data=(json.dumps(fiche,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False)+'\n').encode('utf-8')
    digest=hashlib.sha256(data).hexdigest()
    target=folder/(fiche['nom']+'.json'); sidecar=folder/(fiche['nom']+'.sha256')
    exiger(not any(p.exists() or p.is_symlink() for p in (target,sidecar)),
           'Nom déjà présent : '+fiche['nom']+'. Aucun fichier ne sera remplacé.')
    folder.mkdir(parents=True,exist_ok=True)
    created=[]
    try:
        for path,content in ((target,data),(sidecar,(digest+'\n').encode('ascii'))):
            fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|getattr(os,'O_BINARY',0),0o600)
            created.append(path)
            with os.fdopen(fd,'wb') as stream:
                stream.write(content); stream.flush(); os.fsync(stream.fileno())
        os.chmod(target,stat.S_IRUSR|stat.S_IRGRP|stat.S_IROTH)
    except OSError as exc:
        failures=[]
        for path in reversed(created):
            try:
                if not path.stat().st_mode & stat.S_IWUSR: os.chmod(path,stat.S_IRUSR|stat.S_IWUSR)
                path.unlink()
            except OSError: failures.append(str(path))
        message='Publication annulée : '+str(exc)
        if failures: message+=' ; fichiers à retirer manuellement : '+', '.join(failures)
        raise ValueError(message) from exc


def valider(brouillon,decisions,nom,verification=None,sortie=None):
    nom_valide(nom)
    folder=destination(sortie)
    data=Path(brouillon).read_bytes(); draft=json_lire(data)
    exiger(isinstance(draft,dict),'Brouillon : objet JSON attendu.')
    groups=draft.get('groupes_doutes',[])
    exiger(isinstance(groups,list) and all(isinstance(g,dict) for g in groups),'Groupes de doutes invalides.')
    draft_hash=hashlib.sha256(data).hexdigest()
    rows,recorded=decisions_lire(decisions,draft,draft_hash)
    zones=zones_lire(verification)
    fiche=construire(draft,rows,recorded,nom,draft_hash,zones)
    verifier_format(fiche)
    publier(fiche,folder)
    return fiche


def verifier_fiche(path):
    path=Path(path)
    exiger(path.suffix.lower()=='.json','Fichier .json attendu.')
    data=path.read_bytes(); expected=path.with_suffix('.sha256').read_text(encoding='ascii').strip()
    empreinte_forme(expected,'fichier .sha256')
    digest=hashlib.sha256(data).hexdigest()
    exiger(digest==expected,'Fiche modifiée ou empreinte inexacte.')
    fiche=json_lire(data); counts=verifier_format(fiche)
    exiger(fiche['nom']==path.stem,'Nom de fiche différent du nom du fichier.')
    return {'nom':fiche['nom'],'sha256':digest,'comptages':counts}
