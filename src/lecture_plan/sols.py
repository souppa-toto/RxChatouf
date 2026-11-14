"""Géométrie des joints, baies, cages et limites ; aucun calcul de sol."""
import copy
import math
import re
import unicodedata

EPS = 1e-8


def signal(motif,points=(),handles=()):
    result={'motif':motif,'gravite':'à vérifier','position':points[0] if points else None,
            'handles_sources':sorted(set(handles))}
    if len(points)>1: result['portion']=[points[0],points[-1]]
    return result


def cle_voile(w):
    return tuple(tuple(p) for p in w['axe']),w['epaisseur'],w['handles_sources']


def croise(a,b,c,d):
    p=intersection(a,b,c,d)
    if p is not None:
        return distance_segment(p,a,b)<=EPS and distance_segment(p,c,d)<=EPS and min(math.dist(p,a),math.dist(p,b))>EPS
    length=math.dist(a,b)
    if length<=EPS: return False
    u=tuple(v/length for v in sub(b,a))
    if max(abs(cross(u,sub(p,a))) for p in (c,d))>EPS: return False
    lo,hi=sorted(sum(x*y for x,y in zip(sub(p,a),u)) for p in (c,d))
    return min(length,hi)-max(0,lo)>EPS


def fusionner_baies(voiles,joints,config):
    """Fusion prudente après la lecture historique ; aucune mutation d'entrée."""
    pending=sorted(copy.deepcopy(voiles),key=cle_voile)
    origins={id(w):list(w['axe']) for w in pending}
    maximum=config['longueur_max_baie']
    changed=True
    while changed and maximum>0:
        changed=False
        for i,first in enumerate(pending):
            for j in range(i+1,len(pending)):
                second=pending[j]
                if abs(first['epaisseur']-second['epaisseur'])>.002+EPS: continue
                a,b=first['axe']; c,d=second['axe']; length=math.dist(a,b); other=math.dist(c,d)
                if min(length,other)<=EPS: continue
                u=tuple(v/length for v in sub(b,a))
                if abs(cross(u,sub(d,c)))/other>math.sin(math.radians(.2))+EPS: continue
                allpoints=origins[id(first)]+origins[id(second)]
                if max(abs(cross(u,sub(p,a))) for p in allpoints)>.01+EPS: continue
                project=lambda p:sum(x*y for x,y in zip(sub(p,a),u))
                lo,hi=sorted((project(c),project(d)))
                if lo>length+EPS: start,end=length,lo
                elif hi < -EPS: start,end=hi,0
                else: continue
                # Les raccords de 1 cm ou moins appartiennent à la fusion du
                # lot 1. Ne pas annuler ses refus par une autre tolérance.
                if end-start<=.01+EPS or end-start>maximum+EPS: continue
                gap=[tuple(a[k]+t*u[k] for k in (0,1)) for t in (start,end)]
                clearance=max(.50,first['epaisseur'],second['epaisseur'])
                if any(joint.get('position') is not None and
                       distance_segment(joint['position'],*gap)<clearance for joint in joints): continue
                if any(joint.get('trace') and croise(*gap,*joint['trace']) for joint in joints): continue
                if any(croise(*gap,*w['axe']) for k,w in enumerate(pending) if k not in (i,j)): continue
                ends=[tuple(a[k]+t*u[k] for k in (0,1)) for t in (min(0,lo),max(length,hi))]
                merged=copy.deepcopy(first)
                merged.update(axe=ends,longueur=math.dist(*ends),confiance='faible')
                if first['classement']!=second['classement']: merged['classement']='à confirmer'
                merged['handles_sources']=sorted(set(first['handles_sources']+second['handles_sources']))
                merged['sources']=first.get('sources',[])+[s for s in second.get('sources',[]) if s not in first.get('sources',[])]
                merged['baies']=sorted(first.get('baies',[])+second.get('baies',[])+[{'debut':gap[0],'fin':gap[1]}],
                                       key=lambda v:(tuple(v['debut']),tuple(v['fin'])))
                merged['motif']=first['motif']+' Baie supposée : voiles alignés réunis.'
                origins[id(merged)]=allpoints
                pending=[w for k,w in enumerate(pending) if k not in (i,j)]+[merged]
                pending.sort(key=cle_voile); changed=True; break
            if changed: break
    doubts=[]
    for i,w in enumerate(pending,1):
        w['id']=f'V{i:04d}'
        for gap in w.get('baies',[]):
            doubts.append(signal('Baie supposée : voiles alignés réunis',[gap['debut'],gap['fin']],w['handles_sources']))
    return pending,doubts


def normaliser(texte):
    return ''.join(c for c in unicodedata.normalize('NFKD',texte) if not unicodedata.combining(c)).upper()


def correspond(texte,motifs):
    return any(re.search(''.join(c for c in unicodedata.normalize('NFKD',m) if not unicodedata.combining(c)),
                         normaliser(texte),re.I) for m in motifs)


def actualiser_joints(voiles,joints):
    """Conserver les traces calculées avant fusion, réaffecter les nouveaux IDs."""
    result=[]
    for joint in joints:
        cuts=[]
        if joint.get('trace'):
            for w in voiles:
                a,b=w['axe']; p=intersection(*joint['trace'],a,b)
                if p is not None and distance_segment(p,a,b)<=EPS and min(math.dist(p,a),math.dist(p,b))>.30+EPS:
                    cuts.append(w['id'])
        result.append(dict(joint,voiles_coupes=sorted(cuts),
                           voiles_proches=[w['id'] for w in voiles if distance_segment(joint['position'],*w['axe'])<2]))
    return result


def anneaux_voiles(voiles):
    """Faces bornées du graphe des axes ; raccords limités aux demi-épaisseurs."""
    walls=sorted(voiles,key=cle_voile)
    cuts=[[tuple(p) for p in w['axe']] for w in walls]
    for i,w in enumerate(walls):
        for j in range(i+1,len(walls)):
            other=walls[j]; hit=intersection(*w['axe'],*other['axe'])
            if hit is not None and distance_segment(hit,*w['axe'])<=w['epaisseur']/2+EPS and distance_segment(hit,*other['axe'])<=other['epaisseur']/2+EPS:
                cuts[i].append(hit); cuts[j].append(hit)
    nodes=[]; edges={}
    def node(p,tolerance):
        matches=[(math.dist(p,q),i) for i,(q,t) in enumerate(nodes) if math.dist(p,q)<=max(t,tolerance)+EPS]
        if matches: return min(matches)[1]
        nodes.append((p,tolerance)); return len(nodes)-1
    for w,points in zip(walls,cuts):
        a,b=w['axe']; u=sub(b,a)
        points=sorted(set(points),key=lambda p:(sum(x*y for x,y in zip(sub(p,a),u)),p))
        ids=[]
        for p in points:
            ident=node(p,w['epaisseur']/2)
            if not ids or ident!=ids[-1]: ids.append(ident)
        for start,end in zip(ids,ids[1:]):
            if start==end: continue
            key=tuple(sorted((start,end)))
            edges.setdefault(key,w)
    neighbors={i:[] for i in range(len(nodes))}
    for a,b in sorted(edges): neighbors[a].append(b); neighbors[b].append(a)
    for a in sorted(neighbors):
        p=nodes[a][0]
        neighbors[a].sort(key=lambda b:(math.atan2(nodes[b][0][1]-p[1],nodes[b][0][0]-p[0]),b))
    seen=set(); rings=[]
    for a,b in sorted((a,b) for a in sorted(neighbors) for b in neighbors[a]):
        if (a,b) in seen: continue
        start=(a,b); walk=[]
        while (a,b) not in seen:
            seen.add((a,b)); walk.append((a,b))
            adj=neighbors[b]
            following=adj[(adj.index(a)-1)%len(adj)]
            a,b=b,following
        if (a,b)!=start or len(walk)<3: continue
        poly=[nodes[a][0] for a,b in walk]
        if aire(poly)<=EPS or len(set(a for a,b in walk))!=len(walk): continue
        shifted=[]; border=[]; portions=[]
        for a,b in walk:
            w=edges[tuple(sorted((a,b)))]; border.append(w['id'])
            p,q=nodes[a][0],nodes[b][0]; length=math.dist(p,q)
            # Conserver les portions d'axe avant le décalage des faces et la
            # simplification des coins. Borner les raccords à l'axe source.
            origin,end=w['axe']; axis=sub(end,origin); axis_length=math.hypot(*axis)
            unit=tuple(v/axis_length for v in axis)
            lo,hi=sorted(max(0,min(axis_length,sum(x*y for x,y in zip(sub(v,origin),unit)))) for v in (p,q))
            if hi-lo>EPS:
                ends=sorted(tuple(origin[k]+t*unit[k] for k in (0,1)) for t in (lo,hi))
                portions.append({'id':w['id'],'debut':ends[0],'fin':ends[1]})
            n=(-(q[1]-p[1])/length,(q[0]-p[0])/length)
            shifted.append([tuple(v[k]+n[k]*w['epaisseur']/2 for k in (0,1)) for v in (p,q)])
        # Un côté peut appartenir à plusieurs voiles : leurs faces alignées
        # forment une droite unique, pas un coin à intersecter avec lui-même.
        changed=True
        while changed and len(shifted)>3:
            changed=False
            for i,current in enumerate(shifted):
                previous=shifted[i-1]
                u,v=sub(previous[1],previous[0]),sub(current[1],current[0])
                length=math.hypot(*u); other=math.hypot(*v)
                if (abs(cross(u,v))<=EPS*length*other and
                        sum(x*y for x,y in zip(u,v))>0 and
                        abs(cross(u,sub(current[0],previous[0])))<=EPS*length):
                    shifted[i-1]=[previous[0],current[1]]
                    shifted.pop(i); changed=True; break
        inner=[intersection(*shifted[i-1],*shifted[i]) for i in range(len(shifted))]
        if any(p is None for p in inner): continue
        if aire(inner)<=EPS or not all(dedans(p,poly) for p in inner): continue
        first=min(range(len(inner)),key=lambda i:inner[i]); inner=inner[first:]+inner[:first]
        portions.sort(key=lambda p:(p['id'],p['debut'],p['fin']))
        rings.append((inner,sorted(set(border)),portions))
    return sorted(rings,key=lambda r:(r[0],r[1]))


def dessin_escalier(poly,structure):
    lines=[s for s in structure if math.dist(s['a'],s['b'])>EPS and dedans(s['a'],poly) and dedans(s['b'],poly)]
    for reference in lines:
        a,b=reference['a'],reference['b']; length=math.dist(a,b); u=tuple(v/length for v in sub(b,a)); n=(-u[1],u[0])
        ordinates=[]
        for s in lines:
            c,d=s['a'],s['b']; size=math.dist(c,d)
            if abs(size-length)>.1*length or abs(cross(u,sub(d,c)))/size>math.sin(math.radians(2)): continue
            lo,hi=sorted(sum(x*y for x,y in zip(sub(p,a),u)) for p in (c,d))
            if min(length,hi)-max(0,lo)<.8*length: continue
            ordinates.append(sum(x*y for x,y in zip(sub(c,a),n)))
        positions=sorted(set(ordinates))
        for start in range(len(positions)-4):
            gaps=[positions[i+1]-positions[i] for i in range(start,start+4)]
            if all(.20-EPS<=g<=.35+EPS for g in gaps) and max(gaps)-min(gaps)<=.02+EPS: return True
    return False


def ouvertures_anneau(poly,ids,by_id):
    """Baies déjà fusionnées qui appartiennent effectivement au bord examiné."""
    result=set()
    for ident in ids:
        wall=by_id[ident]
        for gap in wall.get('baies',[]):
            c,d=tuple(gap['debut']),tuple(gap['fin']); size=math.dist(c,d)
            if size<=EPS: continue
            for a,b in zip(poly,poly[1:]+poly[:1]):
                length=math.dist(a,b)
                if length<=EPS: continue
                u=tuple(v/length for v in sub(b,a))
                if abs(cross(u,sub(d,c)))/size>math.sin(math.radians(.2))+EPS: continue
                if max(abs(cross(u,sub(p,a))) for p in (c,d))>wall['epaisseur']/2+.05+EPS: continue
                lo,hi=sorted(sum(x*y for x,y in zip(sub(p,a),u)) for p in (c,d))
                if min(length,hi)-max(0,lo)>EPS:
                    result.add(tuple(sorted((c,d)))); break
    return result


def anneaux_cages(voiles,maximum):
    """Examiner le graphe intact puis une seule fermeture virtuelle à la fois.

    Le raccord suit un côté existant et ne crée aucun voile dans la fiche.
    Les baies déjà fusionnées comptent aussi dans le quota d'une ouverture.
    """
    walls=sorted(voiles,key=cle_voile); by_id={w['id']:w for w in walls}
    candidates={}
    for support in walls:
        length=math.dist(*support['axe'])
        if length<=EPS: continue
        for start,inside in (support['axe'],list(reversed(support['axe']))):
            # Prolonger le côté, jamais tracer une diagonale entre deux bouts.
            a=tuple(start); u=tuple(v/length for v in sub(start,inside))
            for other in walls:
                if other is support: continue
                c,d=other['axe']; size=math.dist(c,d)
                if size<=EPS: continue
                parallel=abs(cross(u,sub(d,c)))/size<=math.sin(math.radians(.2))+EPS
                for endpoint in (c,d):
                    if math.dist(a,endpoint)>maximum+other['epaisseur']/2+EPS: continue
                    if parallel:
                        if abs(cross(u,sub(endpoint,a)))>.01+EPS: continue
                        t=sum(x*y for x,y in zip(sub(endpoint,a),u))
                        b=tuple(a[k]+t*u[k] for k in (0,1))
                    else:
                        b=intersection(*support['axe'],c,d)
                        if b is None or math.dist(b,endpoint)>other['epaisseur']/2+EPS: continue
                        t=sum(x*y for x,y in zip(sub(b,a),u))
                    if not EPS<t<=maximum+EPS: continue
                    if any(croise(a,b,*w['axe']) for w in walls): continue
                    ends=tuple(sorted((a,b)))
                    candidates.setdefault(ends,{'id':'_OUVERTURE_CAGE','axe':list(ends),
                                               'epaisseur':support['epaisseur'],'handles_sources':[]})
    result={}
    def retenir(poly,ids,portions,virtual=None):
        real_ids=sorted(ident for ident in ids if ident in by_id)
        gaps=ouvertures_anneau(poly,real_ids,by_id)
        if virtual is not None: gaps.add(tuple(sorted(virtual['axe'])))
        if len(gaps)>1 or any(math.dist(a,b)>maximum+EPS for a,b in gaps): return
        openings=[{'debut':a,'fin':b} for a,b in sorted(gaps)]
        key=(tuple(poly),tuple(real_ids),tuple(sorted(gaps)))
        real_portions=[p for p in portions if p['id'] in by_id]
        result[key]=(poly,real_ids,openings,real_portions)
    for poly,ids,portions in anneaux_voiles(walls): retenir(poly,ids,portions)
    for key in sorted(candidates):
        virtual=candidates[key]
        for poly,ids,portions in anneaux_voiles(walls+[virtual]):
            if virtual['id'] in ids: retenir(poly,ids,portions,virtual)
    return [result[key] for key in sorted(result)]


def nettoyer_texte(texte):
    """Retirer la mise en forme MTEXT usuelle sans en garder les paramètres."""
    texte=re.sub(r'\\(?:[ACFHQTWacfhqtw]|p)[^;]*;','',texte)
    texte=re.sub(r'\\[LlOoKk]','',texte)
    return texte.replace('\\P',' ').replace('\\~',' ').replace('{','').replace('}','').strip()


def marches_numerotees(textes):
    numbers={}
    for t in textes:
        content=nettoyer_texte(t['texte'])
        if not re.fullmatch(r'[0-9]+',content): continue
        try: number=int(content)
        except ValueError: continue
        numbers.setdefault(number,set()).add(tuple(t['position']))
    def aligne(points):
        center=tuple(sum(p[k] for p in points)/len(points) for k in (0,1))
        offsets=[sub(p,center) for p in points]
        xx=sum(p[0]*p[0] for p in offsets); yy=sum(p[1]*p[1] for p in offsets)
        xy=sum(p[0]*p[1] for p in offsets)
        angle=.5*math.atan2(2*xy,xx-yy)
        u=(math.cos(angle),math.sin(angle))
        if max(abs(cross(u,p)) for p in offsets)>=.30: return False
        positions=[sum(x*y for x,y in zip(p,u)) for p in offsets]
        if positions[-1]<positions[0]: positions=[-x for x in positions]
        return all(.20-EPS<=b-a<=.40+EPS for a,b in zip(positions,positions[1:]))
    def suite(number,points):
        if len(points)==5: return aligne(points)
        for p in sorted(numbers.get(number+1,())):
            if .20-EPS<=math.dist(points[-1],p)<=.40+EPS and suite(number+1,points+[p]): return True
        return False
    for number in sorted(numbers):
        if not all(number+i in numbers for i in range(1,5)): continue
        for p in sorted(numbers[number]):
            if suite(number,[p]): return True
    return False


def proposer_cages(voiles,textes,structure,blocs,config):
    cages=[]; doubts=[]; by_id={w['id']:w for w in voiles}
    for poly,ids,openings,portions in anneaux_cages(voiles,config['ouverture_max_cage']):
        area=aire(poly)
        if not config['aire_min_cage']-EPS<=area<=config['aire_max_cage']+EPS: continue
        indices=[]
        def proche(p):
            return dedans(p,poly) or min(distance_segment(p,a,b) for a,b in zip(poly,poly[1:]+poly[:1]))<=1+EPS
        near_texts=[t for t in textes if proche(t['position'])]
        if any(correspond(nettoyer_texte(t['texte']),config['motifs_texte_cage']) for t in near_texts): indices.append('texte')
        if any(proche(b['position']) and any(normaliser(m) in normaliser(b['nom']) for m in config['motifs_bloc_cage']) for b in blocs):
            indices.append('bloc')
        if dessin_escalier(poly,structure) or marches_numerotees(near_texts):
            indices.append('dessin_escalier')
        motif='Cage supposée : à confirmer' if indices else 'Cage supposée : indice unique'
        handles=sorted({h for ident in ids for h in by_id[ident]['handles_sources']})
        cages.append({'id':f'C{len(cages)+1:04d}','contour':poly,'surface_m2':area,'voiles_bord':ids,'portions_bord':portions,
                      'indices':indices,'ouvertures':openings,'classement':'cage' if indices else 'à confirmer',
                      'motif':motif,'handles_sources':handles})
        doubts.append(signal(motif,poly[:1],handles))
    return cages,doubts


def proposer_limites(voiles,textes,structure,config):
    limits=[]; doubts=[]
    pattern=r'(?<![\w.,])([+−-]\d+(?:[.,]\d+)?)(?![\w.,])'
    def source_key(s):
        return s.get('handle'),tuple(s.get('insertions',[])),s.get('segment',0)
    used={source_key(s) for w in voiles for s in w.get('sources',[])}
    for text in sorted(textes,key=lambda t:(t['position'],t['texte'],t.get('handles_sources',[]))):
        content=re.sub(r'\\[Pp]',' ',text['texte'])
        for match in re.finditer(pattern,content):
            candidates=[]; p=text['position']
            cote=float(match[1].replace(',','.').replace('−','-'))
            if not math.isfinite(cote):
                doubts.append(signal('Limite de décalage de niveau supposée',[p],text.get('handles_sources',[])))
                continue
            for s in structure:
                a,b=s['a'],s['b']
                if source_key(s) in used or math.dist(a,b)<=EPS: continue
                distance=distance_segment(p,a,b)
                if distance>3: continue
                left=[w['id'] for w in voiles if distance_segment(a,*w['axe'])<=w['epaisseur']/2+.05+EPS]
                right=[w['id'] for w in voiles if distance_segment(b,*w['axe'])<=w['epaisseur']/2+.05+EPS]
                if any(i!=j for i in left for j in right):
                    candidates.append((distance,tuple(a),tuple(b),s.get('handle') or ''))
            handles=list(text.get('handles_sources',[]))
            if candidates:
                _,a,b,handle=min(candidates)
                if handle: handles.append(handle)
                limits.append({'id':f'L{len(limits)+1:04d}','trace':[a,b],'texte':text['texte'],
                               'cote':cote})
                points=[a,b]
            else: points=[p]
            doubts.append(signal('Limite de décalage de niveau supposée',points,handles))
    return limits,doubts

def sub(a, b):
    return (a[0]-b[0], a[1]-b[1])


def cross(a, b):
    return a[0]*b[1]-a[1]*b[0]


def intersection(a, b, c, d):
    u, v = sub(b, a), sub(d, c)
    den = cross(u, v)
    if abs(den) <= EPS:
        return None
    t = cross(sub(c, a), v)/den
    return (a[0]+t*u[0], a[1]+t*u[1])


def distance_segment(p, a, b):
    u = sub(b, a)
    den = sum(x*x for x in u)
    if den <= EPS*EPS:
        return math.dist(p, a)
    t = max(0, min(1, sum(x*y for x,y in zip(sub(p,a),u))/den))
    return math.dist(p, (a[0]+t*u[0], a[1]+t*u[1]))


def aire(points):
    return sum(cross(a,b) for a,b in zip(points,points[1:]+points[:1]))/2


def dedans(p, poly):
    if len(poly)<3:
        return False
    inside = False
    for a,b in zip(poly,poly[1:]+poly[:1]):
        if distance_segment(p,a,b)<EPS:
            return False  # Appartenance strictement intérieure à l'anneau.
        if (a[1]>p[1]) != (b[1]>p[1]):
            if p[0] < a[0]+(p[1]-a[1])*(b[0]-a[0])/(b[1]-a[1]):
                inside = not inside
    return inside


def faces_voiles(voiles):
    """Les deux faces longitudinales exactes, indépendamment du classement."""
    result=[]
    for w in sorted(voiles,key=lambda w:w['id']):
        a,b=w['axe']; length=math.dist(a,b)
        if length<=EPS: continue
        n=(-(b[1]-a[1])/length,(b[0]-a[0])/length)
        for sign in (-1,1):
            result.append((tuple(a[k]+sign*n[k]*w['epaisseur']/2 for k in (0,1)),
                           tuple(b[k]+sign*n[k]*w['epaisseur']/2 for k in (0,1)),w['id']))
    return result


def paire_joint(voiles,p):
    """Choisir la paire de voiles qui délimite le joint près du repère."""
    nearby=sorted((w for w in voiles if distance_segment(p,*w['axe'])<3),key=lambda w:w['id'])
    options=[]
    for i,w in enumerate(nearby):
        a,b=w['axe']; length=math.dist(a,b)
        if length<=EPS: continue
        u=tuple(x/length for x in sub(b,a)); n=(-u[1],u[0])
        for other in nearby[i+1:]:
            c,d=other['axe']; other_length=math.dist(c,d)
            if other_length<=EPS or abs(cross(u,sub(d,c)))/other_length>math.sin(math.radians(2)): continue
            left,right=sorted(sum(x*y for x,y in zip(sub(q,a),u)) for q in (c,d))
            lo,hi=max(0,left),min(length,right)
            if hi-lo<.30: continue
            def ordinate(t):
                q=intersection(tuple(a[k]+t*u[k] for k in (0,1)),
                               tuple(a[k]+t*u[k]+n[k] for k in (0,1)),c,d)
                return sum(x*y for x,y in zip(sub(q,a),n))
            offsets=[ordinate(t) for t in (lo,hi)]
            gaps=[abs(v)-(w['epaisseur']+other['epaisseur'])/2 for v in offsets]
            if offsets[0]*offsets[1]<=0 or not all(.005-EPS<=g<=.08+EPS for g in gaps): continue
            sign=1 if offsets[0]>0 else -1
            median=[tuple(a[k]+t*u[k]+n[k]*(v/2+sign*(w['epaisseur']-other['epaisseur'])/4)
                          for k in (0,1)) for t,v in zip((lo,hi),offsets)]
            options.append((distance_segment(p,*median),-(hi-lo),w['id'],other['id'],median))
    if not options: return None
    _,_,first,second,median=min(options)
    return {'median':median,'ids':[first,second]}


def enrichir_joints(voiles,joints):
    """Paire de faces en regard, puis repli historique ; aucune mutation."""
    border=[(a,b) for a,b,_ in faces_voiles(voiles)]
    result=[]
    for joint in joints:
        p=joint['position']; origin=p; trace=None; direction=None
        pair=paire_joint(voiles,p)
        nearby=sorted((w for w in voiles if distance_segment(p,*w['axe'])<3),key=lambda w:w['id'])
        if pair:
            median=pair['median']; origin=median[0]; direction=sub(median[1],median[0])
        else:
            old=sorted((w for w in nearby if w['classement']!='extérieur' and distance_segment(p,*w['axe'])<2),
                       key=lambda w:(distance_segment(p,*w['axe']),w['id']))
            if old: direction=sub(old[0]['axe'][1],old[0]['axe'][0])
            else:
                others=sorted((j for j in joints if j['id']!=joint['id'] and math.dist(p,j['position'])>EPS),
                              key=lambda j:(math.dist(p,j['position']),j['id']))
                if others: direction=sub(others[0]['position'],p)
        cuts=[]
        if direction and math.hypot(*direction)>EPS:
            q=tuple(origin[k]+direction[k] for k in (0,1)); hits=[]
            for a,b in border:
                hit=intersection(origin,q,a,b)
                if hit is not None and distance_segment(hit,a,b)<=EPS:
                    if all(math.dist(hit,h)>EPS for h in hits): hits.append(hit)
            if len(hits)>=2:
                hits.sort(key=lambda h:sum(x*y for x,y in zip(sub(h,origin),direction)))
                trace=[hits[0],hits[-1]]
            if trace:
                for w in voiles:
                    a,b=w['axe']; hit=intersection(*trace,a,b)
                    if hit is not None and distance_segment(hit,a,b)<EPS and min(math.dist(hit,a),math.dist(hit,b))>.30+EPS:
                        cuts.append(w['id'])
        result.append(dict(joint,trace=trace,voiles_coupes=sorted(cuts)))
    return result


