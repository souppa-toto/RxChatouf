"""Lecture ASCII, géométrie plane et rapports déterministes du lot 1."""

import argparse
import collections
import csv
import hashlib
import io
import json
import math
import os
from pathlib import Path
import re
import sys
import tempfile
from .sols import enrichir_joints, actualiser_joints, fusionner_baies, proposer_cages, proposer_limites, reperes_joint, intersection, croise


def grouper_doutes(doutes):
    groupes = {}
    for d in doutes:
        groupes.setdefault(d['motif'], []).append(d['id'])
    result = []
    for motif, ids in sorted(groupes.items(), key=lambda item: (-len(item[1]), item[0])):
        decision = 'a_trancher_un_par_un'
        if motif.startswith(('Face libre', 'Portion de structure', 'Voile potentiel', 'Écart non admis', 'Reliquat de voile', 'Baie supposée')):
            decision = 'confirmer_voile'
        elif 'écarté' in motif or 'écartée' in motif or 'projection' in motif:
            decision = 'ignorer'
        result.append({'motif': motif, 'nombre': len(ids), 'ids': sorted(ids), 'decision_possible': decision})
    return result

DEFAULT = {
    "epaisseurs": [0.16, 0.18, 0.20], "tolerance_epaisseur": 0.008,
    "tolerance_parallelisme_deg": 0.2,
    "tolerance_superposition": 0.012, "tolerance_fusion": 0.005,
    "recouvrement_minimal": 0.30, "longueur_minimale_segment": 0.30,
    "zone_utile": [-1e9, 1e9, -1e9, 1e9],
    "longueur_max_baie": 3.50,
    "distance_joint": 1.50,
    "aire_min_cage": 2., "aire_max_cage": 30.,
    "ouverture_max_cage": 1.30,
    "motifs_texte_cage": ["ASC", "ESC", "ESCALIER", "ASCENSEUR"],
    "motifs_bloc_cage": ["ASC", "ESC", "ESCALIER", "ASCENSEUR"],
}
EPS = 1e-8
IDENTITY = (1, 0, 0, 1, 0, 0)


def nombre(value):
    """Refuser aussi NaN et les infinis, invalides pour une géométrie."""
    n = float(value)
    if not math.isfinite(n):
        raise ValueError("Nombre non fini dans la géométrie ou la configuration.")
    return n


def configuration(path=None):
    required={'calque_structure','calques_complementaires'}
    if not path:
        raise ValueError('Configuration obligatoire : --config doit désigner un JSON renseignant calque_structure et calques_complementaires (liste, éventuellement vide).')
    config = json.loads(json.dumps(DEFAULT))
    data = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    if not isinstance(data,dict) or not required.issubset(data):
        raise ValueError('Renseigner calque_structure et calques_complementaires dans le fichier --config.')
    if set(data)-(set(config)|required):
        raise ValueError('Configuration inconnue : utiliser les clés documentées.')
    config.update(data)
    if not isinstance(config["calque_structure"], str) or not config["calque_structure"]:
        raise ValueError("Calque de structure invalide.")
    layers = config["calques_complementaires"]
    if not isinstance(layers, list) or not all(isinstance(s, str) and s for s in layers):
        raise ValueError("Liste des calques complémentaires invalide.")
    for key in ("tolerance_epaisseur", "tolerance_parallelisme_deg", "tolerance_superposition", "tolerance_fusion", "recouvrement_minimal", "longueur_minimale_segment", "aire_min_cage", "aire_max_cage", "distance_joint"):
        config[key] = nombre(config[key])
        if config[key] <= 0:
            raise ValueError("Les seuils doivent être strictement positifs.")
    config['longueur_max_baie']=nombre(config['longueur_max_baie'])
    if config['longueur_max_baie']<0: raise ValueError('longueur_max_baie doit être positive ou nulle (fusion désactivée).')
    config['ouverture_max_cage']=nombre(config['ouverture_max_cage'])
    if config['ouverture_max_cage']<0: raise ValueError('ouverture_max_cage doit être positive ou nulle (fermeture désactivée).')
    if config['aire_min_cage']>config['aire_max_cage']: raise ValueError('Bornes de surface des cages inversées.')
    for key in ('motifs_texte_cage','motifs_bloc_cage'):
        if not isinstance(config[key],list) or not all(isinstance(m,str) and m for m in config[key]):
            raise ValueError('Motifs de cages : listes de chaînes attendues.')
        if key=='motifs_texte_cage':
            try:
                for motif in config[key]: re.compile(motif,re.I)
            except re.error as exc:
                raise ValueError('Expression régulière de cage invalide.') from exc
    if config["tolerance_parallelisme_deg"] >= 90:
        raise ValueError("La tolérance de parallélisme doit être inférieure à 90 degrés.")
    if not isinstance(config["epaisseurs"], list) or not config["epaisseurs"]:
        raise ValueError("Liste des épaisseurs vide ou invalide.")
    config["epaisseurs"] = sorted(set(nombre(x) for x in config["epaisseurs"]))
    if min(config["epaisseurs"]) <= 0:
        raise ValueError("Épaisseur non positive.")
    zone = config["zone_utile"]
    if not isinstance(zone, list) or len(zone) != 4:
        raise ValueError("Zone utile attendue : [xmin, xmax, ymin, ymax].")
    config["zone_utile"] = [nombre(x) for x in zone]
    zone = config["zone_utile"]
    if zone[0] >= zone[1] or zone[2] >= zone[3]:
        raise ValueError("Zone utile inversée.")
    return config


def point(matrix, p):
    a, b, c, d, x, y = matrix
    return (a*p[0]+c*p[1]+x, b*p[0]+d*p[1]+y)


def compose(m, n):
    a,b,c,d,x,y = m
    e,f,g,h,u,v = n
    return (a*e+c*f,b*e+d*f,a*g+c*h,b*g+d*h,a*u+c*v+x,b*u+d*v+y)


def value(entity, code, default=None):
    return next((v for c,v in entity[1] if c == code), default)


def number(entity, code, default=0):
    return nombre(value(entity, code, default))


def position(entity):
    if value(entity, 10) is None or value(entity, 20) is None:
        raise ValueError("Coordonnées DXF obligatoires absentes.")
    return (number(entity,10), number(entity,20))


def doute(motif, p=None, handles=(), gravite="à vérifier"):
    return {"gravite": gravite, "motif": motif, "position": list(p) if p is not None else None,
            "handles_sources": sorted(set(h for h in handles if h))}


def lire_dxf(data, config=None):
    """Lire un chemin ou des octets DXF ASCII et développer les INSERT en 2D."""
    config = config or {**DEFAULT,'calque_structure':None}
    xmin,xmax,ymin,ymax = config["zone_utile"]
    def in_zone(p):
        return xmin <= p[0] <= xmax and ymin <= p[1] <= ymax
    if not isinstance(data, bytes):
        data = Path(data).read_bytes()
    if not data or data.startswith(b"AutoCAD Binary DXF"):
        raise ValueError("Fichier DXF vide ou binaire : un DXF ASCII est requis.")
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = data.decode("cp1252")
    lines = re.split(r"\r\n|\n|\r",text)
    if lines[-1] == "": lines.pop()
    if len(lines) % 2:
        raise ValueError("DXF corrompu : paire code/valeur incomplète.")
    try:
        pairs = []
        kind = None
        for i in range(0,len(lines),2):
            code = int(lines[i].strip())
            raw = lines[i+1]  # Seule la fin de ligne a été retirée.
            if code == 0:
                kind = raw.strip()
            pairs.append((code,raw if kind in ("TEXT","MTEXT") and code in (1,3) else raw.strip()))
    except ValueError as exc:
        raise ValueError("DXF corrompu : code de groupe non entier.") from exc
    if not pairs or pairs[-1] != (0,"EOF"):
        raise ValueError("DXF corrompu : marqueur EOF absent.")
    sections = {}
    i = 0
    while i < len(pairs)-1:
        if pairs[i][0] == 999:
            i += 1
            continue
        if pairs[i] != (0,"SECTION") or i+1 >= len(pairs) or pairs[i+1][0] != 2:
            raise ValueError("DXF corrompu : début de section invalide.")
        name = pairs[i+1][1]
        start = i+2
        i = start
        while i < len(pairs) and pairs[i] != (0,"ENDSEC"):
            i += 1
        if i == len(pairs):
            raise ValueError("DXF corrompu : section non terminée.")
        sections.setdefault(name, []).extend(pairs[start:i])
        i += 1
    if "ENTITIES" not in sections:
        raise ValueError("DXF corrompu : section ENTITIES absente.")
    unit = None
    header = sections.get("HEADER", [])
    for i, pair in enumerate(header):
        if pair == (9,"$INSUNITS"):
            if i+1 >= len(header) or header[i+1][0] != 70:
                raise ValueError("Unité DXF illisible.")
            unit = int(header[i+1][1])
    def records(items):
        result = []
        for code, val in items:
            if code == 0:
                result.append((val, []))
            elif result:
                result[-1][1].append((code,val))
            elif code != 999:
                raise ValueError("Entité DXF sans type.")
        return result
    blocks = {}
    active = None
    for entity in records(sections.get("BLOCKS", [])):
        if entity[0] == "BLOCK":
            if active is not None:
                raise ValueError("Bloc DXF imbriqué incorrectement.")
            active = value(entity,2)
            if not active or active in blocks:
                raise ValueError("Nom de bloc absent ou dupliqué.")
            blocks[active] = (position(entity), [])
        elif entity[0] == "ENDBLK":
            if active is None:
                raise ValueError("Fin de bloc sans bloc.")
            active = None
        elif active is not None:
            blocks[active][1].append(entity)
    if active is not None:
        raise ValueError("Bloc DXF non terminé.")
    result = {"unite": unit, "segments": [], "textes": [], "blocs": [], "doutes": [],
              "types": collections.Counter(), "ignores": collections.Counter(), "calques": set(),
              "evenements": collections.Counter(), "z_distincts": {}}
    def develop(entities, matrix=IDENTITY, inherited="0", stack=(), insert_handles=()):
        for index, entity in enumerate(entities):
            kind = entity[0]
            if number(entity,67) == 1 or value(entity,410,"Model") not in ("Model","", "MODEL"):
                continue
            result["types"][kind] += 1
            layer = value(entity,8,"0")
            if layer == "0":
                layer = inherited
            result["calques"].add(layer)
            handle = value(entity,5)
            handles = [handle] if handle else []
            normal = (number(entity,210),number(entity,220),number(entity,230,1))
            plus = math.dist(normal,(0,0,1)) < 1e-3
            minus = math.dist(normal,(0,0,-1)) < 1e-3
            local_matrix = compose(matrix,(-1,0,0,1,0,0)) if minus and kind in ("LWPOLYLINE","ARC","CIRCLE","TEXT","MTEXT","INSERT") else matrix
            p = point(local_matrix, (number(entity,10),number(entity,20)))
            extent = [p]
            if kind == "LINE":
                extent.append(point(local_matrix,(number(entity,11),number(entity,21))))
            elif kind == "LWPOLYLINE":
                xs = [nombre(v) for c,v in entity[1] if c == 10]
                ys = [nombre(v) for c,v in entity[1] if c == 20]
                extent = [point(local_matrix,xy) for xy in zip(xs,ys)] or [p]
            elif kind in ("ARC","CIRCLE"):
                radius = abs(number(entity,40))
                dx = radius*math.hypot(local_matrix[0],local_matrix[2])
                dy = radius*math.hypot(local_matrix[1],local_matrix[3])
                extent = [(p[0]-dx,p[1]-dy),(p[0]+dx,p[1]+dy)]
            geometry_in_zone = all(in_zone(q) for q in extent)
            def report(motif, where=p):
                result["evenements"][motif] += 1
                if layer == config["calque_structure"] and geometry_in_zone and in_zone(where):
                    result["doutes"].append(doute(motif,where,handles))
            # Les repères JD doivent rester accessibles même avec une normale non plane.
            if kind in ("TEXT","MTEXT"):
                content = "".join(v for c,v in entity[1] if c in (1,3))
                result["textes"].append({"texte":content,"position":point(local_matrix,position(entity)),"handles_sources":handles})
            if not plus and not minus:
                report("Plan d'extrusion non pris en charge : entité écartée.")
                result["ignores"][kind] += 1
                continue
            if normal not in ((0,0,1),(0,0,-1)):
                result["evenements"]["Normale proche de Z normalisée."] += 1
            z_values = set(number(entity,c) for c in (30,31,38) if value(entity,c) is not None)
            if any(0 < abs(z) < .001 for z in z_values):
                result["evenements"]["Entité avec écart Z inférieur à 1 mm."] += 1
            for z in sorted(z_values):
                if abs(z) >= .001:
                    result["evenements"]["Entité avec écart Z d'au moins 1 mm."] += 1
                    if layer == config["calque_structure"] and geometry_in_zone:
                        group = result["z_distincts"].setdefault(z,{"nombre_entites":0,"position":p,"handles_sources":set()})
                        group["nombre_entites"] += 1
                        group["handles_sources"].update(handles)
            if kind == "INSERT":
                name = value(entity,2)
                if name not in blocks or name in stack or len(stack) >= 32:
                    report("Bloc absent, cyclique ou profondeur excessive : insertion écartée.")
                    result["ignores"][kind] += 1
                    continue
                if number(entity,70,1) != 1 or number(entity,71,1) != 1:
                    report("Réseau INSERT non pris en charge : insertion écartée.")
                    result["ignores"][kind] += 1
                    continue
                angle = math.radians(number(entity,50))
                sx,sy = number(entity,41,1),number(entity,42,1)
                if sx == 0 or sy == 0:
                    raise ValueError("Échelle nulle d'un bloc.")
                a,b,c,d = math.cos(angle)*sx,math.sin(angle)*sx,-math.sin(angle)*sy,math.cos(angle)*sy
                base, children = blocks[name]
                x,y = position(entity)
                transform = (a,b,c,d,x-a*base[0]-c*base[1],y-b*base[0]-d*base[1])
                result['blocs'].append({'nom':name,'position':point(local_matrix,(x,y)),'handles_sources':handles})
                develop(children,compose(local_matrix,transform),layer,stack+(name,),insert_handles+tuple(handles))
            elif kind in ("LINE","LWPOLYLINE"):
                if kind == "LINE":
                    if value(entity,11) is None or value(entity,21) is None:
                        raise ValueError("Extrémité LINE absente.")
                    vertices = [(position(entity),0),((number(entity,11),number(entity,21)),0)]
                    closed = False
                else:
                    vertices = []
                    current = None
                    for code,val in entity[1]:
                        if code == 10:
                            if current is not None:
                                if current[1] is None: raise ValueError("Sommet incomplet.")
                                vertices.append(((current[0],current[1]),current[2]))
                            current = [nombre(val),None,0]
                        elif code == 20 and current is not None: current[1] = nombre(val)
                        elif code == 42 and current is not None: current[2] = nombre(val)
                    if current is not None:
                        if current[1] is None: raise ValueError("Sommet incomplet.")
                        vertices.append(((current[0],current[1]),current[2]))
                    if int(number(entity,90,len(vertices))) != len(vertices):
                        raise ValueError("Nombre de sommets incohérent.")
                    closed = bool(int(number(entity,70)) & 1)
                    if len(vertices) < 2:
                        report("Polyligne sans segment.")
                for k in range(len(vertices) if closed else len(vertices)-1):
                    start, bulge = vertices[k]
                    end = vertices[(k+1)%len(vertices)][0]
                    start,end = point(local_matrix,start),point(local_matrix,end)
                    if bulge:
                        report("Renflement de polyligne : segment courbe écarté.",start)
                        continue
                    if math.dist(start,end) <= EPS:
                        result["evenements"]["Segment de longueur nulle écarté."] += 1
                        continue
                    start,end = sorted((start,end))
                    result["segments"].append({"a":start,"b":end,"calque":layer,"handle":handle,
                        "insertions": list(insert_handles),"segment":k})
            elif kind in ("TEXT","MTEXT"):
                pass
            else:
                result["ignores"][kind] += 1
    develop(records(sections["ENTITIES"]))
    for z,group in sorted(result["z_distincts"].items()):
        entry = doute("Coordonnée Z distincte d'au moins 1 mm : projection plane à vérifier.",group["position"],group["handles_sources"])
        entry.update(z=z,nombre_entites=group["nombre_entites"])
        result["doutes"].append(entry)
    result["segments"].sort(key=lambda s:(s["a"],s["b"],s["calque"],s["handle"] or "",s["insertions"],s["segment"]))
    return result


def dot(a,b):
    return a[0]*b[0]+a[1]*b[1]


def basis(segment):
    a,b = segment["a"],segment["b"]
    length = math.dist(a,b)
    u = ((b[0]-a[0])/length,(b[1]-a[1])/length)
    return u,(-u[1],u[0])


def parallel(a,b,tolerance):
    u,_ = basis(a)
    v,_ = basis(b)
    return abs(u[0]*v[1]-u[1]*v[0]) <= math.sin(math.radians(tolerance))+EPS


def extent(segment,u):
    return sorted(dot(segment[x],u) for x in ("a","b"))


def ordinate(segment,u,n,t):
    """Ordonnée sur la droite source à l'abscisse t du repère choisi."""
    x0,x1 = dot(segment["a"],u),dot(segment["b"],u)
    y0,y1 = dot(segment["a"],n),dot(segment["b"],n)
    return y0+(y1-y0)*(t-x0)/(x1-x0)


def face_point(segment,u,t):
    n = (-u[1],u[0])
    y = ordinate(segment,u,n,t)
    return tuple(u[k]*t+n[k]*y for k in (0,1))


def project_interval(segment,from_u,to_u,lo,hi):
    return tuple(sorted(dot(face_point(segment,from_u,t),to_u) for t in (lo,hi)))


def union_intervals(intervals):
    result = []
    for lo,hi in sorted(intervals):
        if hi-lo <= EPS: continue
        if result and lo <= result[-1][1]+EPS:
            result[-1] = (result[-1][0],max(result[-1][1],hi))
        else:
            result.append((lo,hi))
    return result


def subtract_intervals(lo,hi,occupied):
    result = []
    for start,end in union_intervals(occupied):
        if end <= lo+EPS: continue
        if start >= hi-EPS: break
        if start > lo+EPS: result.append((lo,start))
        lo = max(lo,end)
    if hi-lo > EPS: result.append((lo,hi))
    return result


def opposition(a,b,tolerance=0.2):
    if not parallel(a,b,tolerance):
        return None
    # Le repère ne dépend pas de l'ordre de parcours des paires.
    reference = max((a,b),key=lambda s:(math.dist(s["a"],s["b"]),s["a"],s["b"]))
    u,n = basis(reference)
    alo,ahi = extent(a,u); blo,bhi = extent(b,u)
    lo,hi = max(alo,blo),min(ahi,bhi)
    if hi-lo <= EPS:
        return None
    ca,cb = (ordinate(s,u,n,(lo+hi)/2) for s in (a,b))
    return u,n,lo,hi,ca,cb


def admitted(distance,config):
    return any(abs(distance-e) <= config["tolerance_epaisseur"]+EPS for e in config["epaisseurs"])


def near_segment(p,a,b):
    delta = (b[0]-a[0],b[1]-a[1])
    t = max(0,min(1,dot((p[0]-a[0],p[1]-a[1]),delta)/dot(delta,delta)))
    return math.dist(p,(a[0]+t*delta[0],a[1]+t*delta[1]))


def source_segment(s):
    return {"handle":s["handle"],"insertions":s["insertions"],"segment":s["segment"]}


def regrouper_portions(entries,config):
    """Raccorder les portions d'un même doute physique, sans combler un trou."""
    result = []
    for entry in sorted(entries,key=lambda d:(d["motif"],d["portion"],d["handles_sources"])):
        index = 0
        while index < len(result):
            old = result[index]
            if old["motif"] != entry["motif"]:
                index += 1; continue
            a = dict(zip(("a","b"),old["portion"]))
            b = dict(zip(("a","b"),entry["portion"]))
            if not parallel(a,b,config["tolerance_parallelisme_deg"]):
                index += 1; continue
            u,n = basis(a)
            lo,hi = extent(a,u); left,right = extent(b,u)
            start,end = max(lo,left),min(hi,right)
            if start-end > EPS or any(abs(ordinate(a,u,n,t)-ordinate(b,u,n,t))>config["tolerance_superposition"]+EPS for t in (start,end)):
                index += 1; continue
            endpoints = sorted(old["portion"]+entry["portion"],key=lambda p:dot(p,u))
            entry["portion"] = [endpoints[0],endpoints[-1]]
            entry["position"] = list(endpoints[0])
            entry["handles_sources"] = sorted(set(entry["handles_sources"]+old["handles_sources"]))
            entry["sources"] += [s for s in old["sources"] if s not in entry["sources"]]
            result.pop(index)
            index = 0
        result.append(entry)
    return result


def sur_voile(p,wall):
    axis = dict(zip(("a","b"),wall["axe"]))
    u,n = basis(axis)
    lo,hi = extent(axis,u)
    return lo-EPS <= dot(p,u) <= hi+EPS and abs(dot(p,n)-dot(axis["a"],n)) <= wall["epaisseur"]/2+EPS


MOTIF_RACCORD_AXE = " Raccord d'axe à axe : extrémité prolongée jusqu'à l'axe du voile rencontré."


def motif_raccord_ambigu(ident,autres):
    return ("Raccord d'axe ambigu : l'extrémité de "+ident+" est au nu de plusieurs voiles ("+
            ", ".join(autres)+") ; elle n'est pas prolongée.")


def raccorder_axes(walls,config):
    """D-075 : prolonger jusqu'à l'axe rencontré une extrémité arrêtée au nu d'un voile non parallèle.

    Toutes les extrémités sont examinées sur la géométrie d'entrée, puis déplacées
    ensemble : le résultat ne dépend pas de l'ordre des voiles, et dans un angle où
    chacun s'arrête au nu de l'autre, les deux rejoignent le croisement des axes.
    Conditions, avec la tolérance `tolerance_superposition` : extrémité à une
    demi-épaisseur de l'axe rencontré ; projection dans l'étendue de ce voile élargie
    de la demi-épaisseur du voile prolongé, hors de ses baies supposées ; prolongement vers l'avant, au plus égal
    à la demi-épaisseur rencontrée divisée par le sinus de l'angle ; segment ajouté
    sans traverser l'axe d'un autre voile. Plusieurs points de raccord distincts pour
    une même extrémité : rien n'est prolongé, l'extrémité est renvoyée comme ambiguë.
    Un voile n'est jamais raccourci ; les voiles sont modifiés sur place.
    """
    tolerance = config["tolerance_superposition"]
    angle = config["tolerance_parallelisme_deg"]
    axes = [tuple(tuple(p) for p in w["axe"]) for w in walls]
    moves = []
    ambiguous = []
    for wi,wall in enumerate(walls):
        a,b = axes[wi]
        length = math.dist(a,b)
        if length <= EPS: continue
        for end in (0,1):
            p,q = axes[wi][end],axes[wi][1-end]
            deja_raccorde = False
            for vi,(c,d) in enumerate(axes):
                size = math.dist(c,d)
                if vi == wi or size <= EPS: continue
                if parallel({"a":a,"b":b},{"a":c,"b":d},angle): continue
                ou = ((d[0]-c[0])/size,(d[1]-c[1])/size)
                delta = (p[0]-c[0],p[1]-c[1])
                if (abs(dot(delta,(-ou[1],ou[0]))) <= tolerance+EPS
                        and -EPS <= dot(delta,ou) <= size+EPS):
                    deja_raccorde = True
                    break
            if deja_raccorde: continue
            outward = ((p[0]-q[0])/length,(p[1]-q[1])/length)
            found = []
            for vi,other in enumerate(walls):
                c,d = axes[vi]
                size = math.dist(c,d)
                if vi == wi or size <= EPS: continue
                if parallel({"a":a,"b":b},{"a":c,"b":d},angle): continue
                half = other["epaisseur"]/2
                ou = ((d[0]-c[0])/size,(d[1]-c[1])/size)
                on = (-ou[1],ou[0])
                offset = dot((p[0]-c[0],p[1]-c[1]),on)
                if abs(abs(offset)-half) > tolerance+EPS: continue
                along = dot((p[0]-c[0],p[1]-c[1]),ou)
                margin = wall["epaisseur"]/2+tolerance
                # Étendue réellement dessinée : une baie réunie par la fusion reste une ouverture.
                gaps = [tuple(sorted(dot((g[k][0]-c[0],g[k][1]-c[1]),ou) for k in ("debut","fin")))
                        for g in other.get("baies",[])]
                if not any(lo-margin-EPS <= along <= hi+margin+EPS for lo,hi in subtract_intervals(0,size,gaps)): continue
                # Point calculé de la même façon pour les deux voiles d'un angle mutuel.
                first,second = sorted((axes[wi],axes[vi]))
                hit = intersection(*first,*second)
                if hit is None: continue
                forward = dot((hit[0]-p[0],hit[1]-p[1]),outward)
                if forward <= EPS: continue
                sine = abs(outward[0]*ou[1]-outward[1]*ou[0])
                if forward > half/sine+tolerance+EPS: continue
                if any(croise(p,hit,*axes[k]) for k in range(len(walls)) if k not in (wi,vi)): continue
                found.append((vi,hit))
            distinct = []
            for vi,hit in found:
                if not any(math.dist(hit,old) <= tolerance+EPS for _,old in distinct): distinct.append((vi,hit))
            if len(distinct) == 1:
                moves.append((wi,end,distinct[0][1]))
            elif distinct:
                ambiguous.append((wall,p,[walls[vi] for vi,_ in found]))
    for wi,end,hit in moves:
        wall = walls[wi]
        wall["axe"][end] = hit
        wall["longueur"] = math.dist(*wall["axe"])
        if MOTIF_RACCORD_AXE not in wall["motif"]: wall["motif"] += MOTIF_RACCORD_AXE
    return ambiguous


def geometrie(plan,config):
    doubts = list(plan["doutes"])
    structure = [s for s in plan["segments"] if s["calque"] == config["calque_structure"]]
    useful = []
    xmin,xmax,ymin,ymax = config["zone_utile"]
    for s in plan["segments"]:
        if any(not (xmin <= p[0] <= xmax and ymin <= p[1] <= ymax) for p in (s["a"],s["b"])):
            plan["evenements"]["Segment hors zone utile écarté."] += 1
        else:
            useful.append(s)
    eligible = [s for s in useful if s["calque"] == config["calque_structure"]]
    eligible_indices = {id(s):i for i,s in enumerate(eligible)}
    lengths = [math.dist(s["a"],s["b"]) for s in eligible]
    angles = [math.atan2(basis(s)[0][1],basis(s)[0][0]) % math.pi for s in eligible]
    def aligned(a,b):
        delta = abs(a-b)
        return min(delta,math.pi-delta) < math.radians(1)
    if config["calque_structure"] not in plan["calques"]:
        doubts.append(doute("Calque de structure absent.",gravite="bloquant"))
    tolerance = config["tolerance_parallelisme_deg"]
    minimum = config["recouvrement_minimal"]
    used = collections.defaultdict(list)
    portion_doubts = collections.defaultdict(list)
    def remember(target,index,u,lo,hi):
        # Chaque source garde ses intervalles dans SON repère, même en oblique.
        own_u,_ = basis(eligible[index])
        start,end = project_interval(eligible[index],u,own_u,lo,hi)
        left,right = extent(eligible[index],own_u)
        if min(end,right)-max(start,left)>EPS:
            target[index].append((max(start,left),min(end,right)))
    def report_portion(motif,index,u,lo,hi):
        own_u,_ = basis(eligible[index])
        portion_doubts[(motif,index)].append(project_interval(eligible[index],u,own_u,lo,hi))
    def occupied_in(index,u):
        own_u,_ = basis(eligible[index])
        return [project_interval(eligible[index],own_u,u,lo,hi) for lo,hi in used[index]]
    def nominal(distance):
        return min(config["epaisseurs"],key=lambda e:(abs(e-distance),e))
    def gaps(a,b,u,n,lo,hi):
        return [ordinate(b,u,n,t)-ordinate(a,u,n,t) for t in (lo,hi)]
    def pair_values(a,b,u,n,lo,hi):
        ca,cb = (ordinate(s,u,n,(lo+hi)/2) for s in (a,b))
        return u,n,lo,hi,ca,cb
    # Relations locales, sans fermeture transitive qui rapprocherait des faces
    # au-delà de la tolérance. Chaque intervalle est dans le repère de sa clé.
    copies = collections.defaultdict(dict)
    for i,a in enumerate(eligible):
        for j in range(i+1,len(eligible)):
            b = eligible[j]
            op = opposition(a,b,tolerance)
            if not op: continue
            u,n,lo,hi,_,_ = op
            if all(abs(d)<=config["tolerance_superposition"]+EPS for d in gaps(a,b,u,n,lo,hi)):
                for first,second in ((i,j),(j,i)):
                    own_u,_ = basis(eligible[first])
                    start,end = project_interval(eligible[first],u,own_u,lo,hi)
                    # Les petites différences de projection au bout de deux
                    # copies ne sont pas des prolongements de face autonomes.
                    for p in (eligible[first]["a"],eligible[first]["b"]):
                        if min(math.dist(p,q) for q in (eligible[second]["a"],eligible[second]["b"])) <= config["tolerance_superposition"]+EPS:
                            start,end = min(start,dot(p,own_u)),max(end,dot(p,own_u))
                    copies[first][second] = (start,end)
    def copy_range(i,j,u):
        own_u,_ = basis(eligible[i])
        return project_interval(eligible[i],own_u,u,*copies[i][j])
    def sharing(i,u,lo,hi):
        yield i,lo,hi
        for j in sorted(copies[i]):
            left,right = copy_range(i,j,u)
            start,end = max(lo,left),min(hi,right)
            if end-start > EPS: yield j,start,end
    def remember_shared(target,i,u,lo,hi):
        for j,start,end in sharing(i,u,lo,hi):
            remember(target,j,u,start,end)
    def indices_sources(indices):
        result = []
        for i in sorted(indices):
            source = source_segment(eligible[i])
            if source not in result: result.append(source)
        return result
    candidates = []
    lost_pairs = []
    for i,a in enumerate(eligible):
        for j in range(i+1,len(eligible)):
            b = eligible[j]
            pair = opposition(a,b,tolerance)
            if not pair: continue
            u,n,lo,hi,ca,cb = pair
            if j in copies[i]: continue
            reference = {"a":(0,0),"b":u}
            ends = gaps(a,b,u,n,lo,hi)
            distance = sum(abs(d) for d in ends)/2
            middle = tuple(u[k]*(lo+hi)/2+n[k]*(ca+cb)/2 for k in (0,1))
            handles = [a["handle"],b["handle"]]
            if ends[0]*ends[1] <= 0 or not all(admitted(abs(d),config) for d in ends):
                if max(abs(d) for d in ends) >= .10-EPS and min(abs(d) for d in ends) <= .40+EPS:
                    for index in (i,j):
                        report_portion("Écart non admis entre segments de structure.",index,u,lo,hi)
                continue
            # Un micro-vis-à-vis admis ne crée ni candidat ni lien de groupe.
            if hi-lo < .01-EPS: continue
            if hi-lo < .30-EPS:
                entry = doute("Voile potentiel très court (moins de 0,30 m).",middle,handles)
                entry["sources"] = indices_sources({k for face in (i,j) for k,_,_ in sharing(face,u,lo,hi)})
                entry["handles_sources"] = sorted({s["handle"] for s in entry["sources"] if s["handle"]})
                doubts.append(entry)
            short_source = min(lengths[i],lengths[j]) < config["longueur_minimale_segment"]-EPS
            if not all(handles):
                if not short_source and hi-lo >= minimum-EPS:
                    doubts.append(doute("Appariement écarté : handle source absent.",middle,handles))
                continue
            # Découper aux limites longitudinales ET aux intersections des faces.
            crossed = []
            for k,c in enumerate(eligible):
                if k in (i,j) or not parallel(reference,c,tolerance): continue
                clo,chi = extent(c,u)
                start,end = max(lo,clo),min(hi,chi)
                if end-start <= EPS: continue
                duplicate_parts = [copy_range(face,k,u) for face in (i,j) if k in copies[face]]
                cuts = [start,end]
                for face in (a,b):
                    d0,d1 = gaps(face,c,u,n,start,end)
                    if abs(d1-d0) > EPS:
                        for boundary in (-EPS,EPS):
                            t = start+(boundary-d0)*(end-start)/(d1-d0)
                            if start < t < end: cuts.append(t)
                cuts.sort()
                for left,right in zip(cuts,cuts[1:]):
                    t = (left+right)/2
                    ya,yb,yc = (ordinate(s,u,n,t) for s in (a,b,c))
                    if min(ya,yb)+EPS < yc < max(ya,yb)-EPS:
                        crossed.extend(subtract_intervals(left,right,duplicate_parts))
            for start,end in union_intervals(crossed):
                if short_source or hi-lo < minimum-EPS: continue
                for index in (i,j):
                    report_portion("Appariement ambigu : face intermédiaire, portion écartée.",index,u,start,end)
            for start,end in subtract_intervals(lo,hi,crossed):
                if end-start < .01-EPS: continue
                if short_source:
                    if end-start < minimum-EPS:
                        lost_pairs.append((i,j,pair_values(a,b,u,n,start,end)))
                    continue
                ends = gaps(a,b,u,n,start,end)
                if not all(admitted(abs(d),config) for d in ends):
                    for index in (i,j):
                        report_portion("Écart non admis entre segments de structure.",index,u,start,end)
                    continue
                distance = sum(abs(d) for d in ends)/2
                candidates.append((distance,i,j,pair_values(a,b,u,n,start,end)))
    walls = []
    retained = []
    retained_lengths = []
    retained_groups = []
    def quality(candidate):
        distance,i,j,cp = candidate
        errors = [abs(abs(d)-nominal(distance)) for d in gaps(eligible[i],eligible[j],cp[0],cp[1],cp[2],cp[3])]
        return max(errors),abs(errors[0]-errors[1]),-(cp[3]-cp[2]),eligible[i]["a"],eligible[i]["b"],eligible[j]["a"],eligible[j]["b"]
    qualities = {candidate:quality(candidate) for candidate in candidates}
    def same_pair(reference,candidate,require_overlap=True):
        _,i,j,rp = reference
        _,ci,cj,cp = candidate
        u = rp[0]
        lo,hi = project_interval(eligible[ci],cp[0],u,cp[2],cp[3])
        for left,right in ((ci,cj),(cj,ci)):
            matches = ((i,left),(j,right))
            if not any(face==copy or copy in copies[face] for face,copy in matches): continue
            # Comparer les droites au représentant, sans dérive transitive.
            if any(face!=copy and copy not in copies[face] and
                   (not parallel(eligible[face],eligible[copy],tolerance) or
                    any(abs(d)>config["tolerance_superposition"]+EPS
                        for d in gaps(eligible[face],eligible[copy],u,rp[1],min(lo,rp[2]),max(hi,rp[3]))))
                   for face,copy in matches): continue
            if not require_overlap: return True
            start,end = max(lo,rp[2]),min(hi,rp[3])
            for face,copy in matches:
                if face != copy and copy in copies[face]:
                    x,y = copy_range(face,copy,u)
                    start,end = max(start,x),min(end,y)
            if end-start >= .01-EPS: return True
        return False
    # Consolider avant tout seuil : chaque groupe se compare directement à son
    # représentant, sans fermeture transitive des relations de superposition.
    groups = []
    pending = sorted(candidates,key=lambda c:qualities[c])
    while pending:
        group = [pending.pop(0)]
        # Une copie peut relier deux portions déjà rencontrées. Repasser après
        # chaque ajout, tout en comparant la géométrie au représentant initial.
        changed = True
        while changed:
            changed = False
            for candidate in pending[:]:
                if (same_pair(group[0],candidate,require_overlap=False) and
                        any(same_pair(member,candidate) for member in group)):
                    group.append(candidate)
                    pending.remove(candidate)
                    changed = True
        groups.append(sorted(group,key=lambda c:qualities[c]))
    for group_index,group in enumerate(sorted(groups,key=lambda g:min((c[0],c[1],c[2]) for c in g))):
        u = group[0][3][0]
        spans = []
        occupied = []
        for _,i,j,cp in group:
            lo,hi = project_interval(eligible[i],cp[0],u,cp[2],cp[3])
            spans.append((lo,hi))
            occupied.extend((max(lo,left),min(hi,right))
                            for left,right in occupied_in(i,u)+occupied_in(j,u)
                            if min(hi,right)-max(lo,left)>EPS)
        # Union exacte des vis-à-vis : aucune ouverture n'est comblée ici.
        for lo,hi in union_intervals(spans):
            for start,end in subtract_intervals(lo,hi,occupied):
                assigned = []
                for (_,i,j,cp),(left,right) in zip(group,spans):
                    low,high = max(start,left),min(end,right)
                    if high-low <= EPS: continue
                    a,b = eligible[i],eligible[j]
                    cu,cn = cp[:2]
                    for x,y in subtract_intervals(low,high,assigned):
                        l,h = project_interval(a,u,cu,x,y)
                        pair = pair_values(a,b,cu,cn,l,h)
                        if end-start < minimum-EPS:
                            lost_pairs.append((i,j,pair))
                        else:
                            remember_shared(used,i,cu,l,h); remember_shared(used,j,cu,l,h)
                            measured = sum(abs(d) for d in gaps(a,b,cu,cn,l,h))/2
                            retained.append((measured,i,j,pair))
                            retained_lengths.append(end-start)
                            retained_groups.append(group_index)
                        assigned.append((x,y))
    # Garder le seuil historique pour les diagnostics de concurrence : les
    # petites portions suivies pour consolidation/reliquat ne sont pas de
    # nouveaux vis-à-vis concurrents à publier.
    candidates = [c for c in candidates if c[3][3]-c[3][2] >= minimum-EPS]
    # Affecter chaque portion physique à un seul représentant. Les vraies faces
    # sélectionnées priment sur leurs copies approchées pour la mesure.
    selected = {i for _,i,j,_ in retained} | {j for _,i,j,_ in retained}
    owners = {}
    for i in sorted(range(len(eligible)),key=lambda k:(k not in selected,-lengths[k],eligible[k]["a"],eligible[k]["b"],k)):
        u,_ = basis(eligible[i]); lo,hi = extent(eligible[i],u)
        occupied = []
        for j in copies[i]:
            if j not in owners: continue
            left,right = copy_range(i,j,u)
            ju,_ = basis(eligible[j])
            for start,end in owners[j]:
                a,b = project_interval(eligible[i],ju,u,start,end)
                occupied.append((max(left,a),min(right,b)))
        owners[i] = subtract_intervals(lo,hi,occupied)
    def physical(intervals):
        result = collections.defaultdict(list)
        for i,owned in owners.items():
            u,_ = basis(eligible[i])
            for lo,hi in owned:
                for j,left,right in sharing(i,u,lo,hi):
                    ju,_ = basis(eligible[j])
                    for start,end in intervals.get(j,[]):
                        a,b = project_interval(eligible[j],ju,u,start,end)
                        if min(right,b)-max(left,a)>EPS:
                            result[i].append((max(left,a),min(right,b)))
        return {i:union_intervals(parts) for i,parts in result.items()}
    total_length = sum(hi-lo for parts in owners.values() for lo,hi in parts)
    dominant = [a for a in angles if sum(sum(hi-lo for lo,hi in owners[k])
                for k,angle in enumerate(angles) if aligned(a,angle)) >= .05*total_length-EPS]
    def construire_voile(retained_index,physical_length,enveloppe_faces=False):
        distance,i,j,pair = retained[retained_index]
        u,n,lo,hi,ca,cb = pair
        local_covered = collections.defaultdict(list)
        local_explained = collections.defaultdict(list)
        remember_shared(local_covered,i,u,lo,hi)
        remember_shared(local_covered,j,u,lo,hi)
        reference = {"a":(0,0),"b":u}
        a,b = eligible[i],eligible[j]
        axis = [tuple(u[k]*t+n[k]*(ordinate(a,u,n,t)+ordinate(b,u,n,t))/2 for k in (0,1)) for t in (lo,hi)]
        # Au redent, les couches font le même ressaut avec des bouts décalés.
        # Chercher les indices sur l'enveloppe dessinée des deux faces, sans
        # changer les seuils ni extrapoler les traits complémentaires.
        evidence_lo,evidence_hi = lo,hi
        if enveloppe_faces:
            spans = [extent(face,u) for face in (a,b)]
            evidence_lo = min(left for left,right in spans)
            evidence_hi = max(right for left,right in spans)
        exterior = False
        reason = "Aucun indice suffisant pour distinguer intérieur et extérieur."
        nearby = []
        for s in useful:
            if s["calque"] not in [config["calque_structure"]]+config["calques_complementaires"] or not parallel(reference,s,tolerance): continue
            slo,shi = extent(s,u)
            start,end = max(evidence_lo,slo),min(evidence_hi,shi)
            if end-start <= EPS: continue
            # Une source superposée à une face retenue est elle aussi couverte.
            index = eligible_indices.get(id(s))
            if index is not None and any(all(abs(d)<=EPS for d in gaps(face,s,u,n,start,end)) for face in (a,b)):
                remember(local_covered,index,u,start,end)
            if end-start < minimum-EPS: continue
            nearby.append((s,start,end))
            if s["calque"] in config["calques_complementaires"] and "isol" in s["calque"].casefold() and any(
                    all(abs(d) <= .15+EPS for d in gaps(face,s,u,n,start,end)) for face in (a,b)):
                exterior = True
                reason = "Calque d'isolant en vis-à-vis à proximité."
        if abs(distance-.20) <= config["tolerance_epaisseur"]+EPS:
            for face,sign in ((a,-1 if ca<cb else 1),(b,1 if ca<cb else -1)):
                layers = [[(s,start,end) for s,start,end in nearby
                           if all(abs(d-sign*offset)<=.005+EPS for d in gaps(face,s,u,n,start,end))]
                          for offset in (.03,.14)]
                for s3,l3,h3 in layers[0]:
                    for s14,l14,h14 in layers[1]:
                        start,end = max(l3,l14),min(h3,h14)
                        if end-start < minimum-EPS: continue
                        if not all(abs(d-sign*.03)<=.005+EPS for d in gaps(face,s3,u,n,start,end)): continue
                        if not all(abs(d-sign*.14)<=.005+EPS for d in gaps(face,s14,u,n,start,end)): continue
                        exterior = True
                        reason = "Vis-à-vis successifs de 3 cm et 11 cm au-delà de la couche de 20 cm."
                        for s in (s3,s14):
                            index = eligible_indices.get(id(s))
                            if index is not None: remember_shared(local_explained,index,u,start,end)
        isolated = not any(aligned(angles[i],angle) for angle in dominant)
        ambiguity = False
        for cd,ci,cj,cp in candidates:
            if nominal(cd) == nominal(distance): continue
            for index in set((i,j)) & set((ci,cj)):
                left,right = project_interval(eligible[index],cp[0],u,cp[2],cp[3])
                start,end = max(lo,left),min(hi,right)
                if end-start > EPS:
                    ambiguity = True
                    report_portion("Plusieurs vis-à-vis possibles à épaisseurs admises différentes : appariement le plus proche retenu.",index,u,start,end)
        thickness_error = min(abs(distance-e) for e in config["epaisseurs"])
        confidence_reasons = []
        if isolated:
            doubts.append(doute("Orientation isolée : confiance faible.",axis[0],[a["handle"],b["handle"]]))
            confidence_reasons.append("orientation isolée")
        if physical_length < .8*min(lengths[i],lengths[j])-EPS:
            confidence_reasons.append("recouvrement inférieur à 80 % du segment le plus court")
        if thickness_error > .002+EPS:
            doubts.append(doute("Épaisseur dans la tolérance mais à plus de 2 mm d'une épaisseur admise.",axis[0],[a["handle"],b["handle"]]))
            confidence_reasons.append("épaisseur distante de plus de 2 mm d'une valeur admise")
        if ambiguity:
            confidence_reasons.append("appariement ambigu")
        confidence_reason = "; ".join(confidence_reasons) if confidence_reasons else "recouvrement d'au moins 80 %, épaisseur à 2 mm près, orientation dominante et appariement non ambigu"
        source_indices = {k for face in (i,j) for k,_,_ in sharing(face,u,lo,hi)}
        sources = indices_sources(source_indices)
        return {"axe":axis,"longueur":math.dist(*axis),"epaisseur":distance,"classement":"extérieur" if exterior else "à confirmer",
                      "confiance":"faible" if confidence_reasons else "forte","motif":reason+" Confiance : "+confidence_reason+".",
                      "handles_sources":sorted({s["handle"] for s in sources if s["handle"]}),"sources":sources,
                      "_origines":list(axis),"_retained":[retained_index],
                      "_groups":{retained_groups[retained_index]},
                      "_covered":local_covered,"_explained":local_explained}
    for retained_index,physical_length in enumerate(retained_lengths):
        walls.append(construire_voile(retained_index,physical_length))
    double_motif = "Face libre dont le vis-à-vis est déjà utilisé : mur double ou mur plus épais possible, à confirmer."
    double_parts = collections.defaultdict(list)
    extra_portions = []
    neighbours = collections.defaultdict(list)
    for _,i,j,cp in candidates:
        for face,other in ((i,j),(j,i)):
            for k,start,end in sharing(face,cp[0],cp[2],cp[3]):
                neighbours[k].append((other,cp[0],start,end))
    for i,entries in sorted(neighbours.items()):
        for j,u,lo,hi in entries:
            alternatives = []
            for other,ou,left,right in entries:
                if other == j or other in copies[j]: continue
                alternatives.append(project_interval(eligible[i],ou,u,left,right))
            for start,end in subtract_intervals(lo,hi,occupied_in(i,u)+alternatives):
                for left,right in occupied_in(j,u):
                    low,high = max(start,left),min(end,right)
                    if high-low < minimum-EPS: continue
                    remember_shared(double_parts,i,u,low,high)
                    report_portion(double_motif,i,u,low,high)
                    related = {k for face in (i,j) for k,_,_ in sharing(face,u,low,high)}
                    for wall,(_,ri,rj,rp) in zip(walls,retained):
                        concerned = False
                        for face in (ri,rj):
                            for k,l,h in sharing(face,rp[0],rp[2],rp[3]):
                                if k != j: continue
                                x,y = project_interval(eligible[j],rp[0],u,l,h)
                                if min(high,y)-max(low,x)>EPS: concerned = True
                        if concerned:
                            wall["confiance"] = "faible"
                            if double_motif not in wall["motif"]: wall["motif"] += " "+double_motif
                            related.update(k for face in (ri,rj) for k,_,_ in sharing(face,rp[0],rp[2],rp[3]))
                    extra_portions.append((i,u,low,high,related))
    # Fusion avant publication et diagnostic des pertes. Rechercher à nouveau
    # tous les raccords après une fusion : un fragment peut relier deux entrées.
    def fuse(old,wall):
        same_group = bool(old["_groups"] & wall["_groups"])
        if abs(old["epaisseur"]-wall["epaisseur"]) > 1e-6 and not same_group: return False
        a = dict(zip(("a","b"),old["axe"]))
        b = dict(zip(("a","b"),wall["axe"]))
        if not parallel(a,b,tolerance): return False
        u,n = basis(a)
        low,high = extent(a,u); lo,hi = extent(b,u)
        start,end = max(low,lo),min(high,hi)
        if start-end > .01+EPS: return False
        if start >= end-EPS:
            if min(math.dist(p,q) for p in old["axe"] for q in wall["axe"]) > .01+EPS: return False
        elif any(abs(d)>.01+EPS for d in gaps(a,b,u,n,start,end)):
            return False
        endpoints = sorted(old["axe"]+wall["axe"],key=lambda p:dot(p,u))
        resulting = [endpoints[0],endpoints[-1]]
        origins = old["_origines"]+wall["_origines"]
        if any(near_segment(p,*resulting)>config["tolerance_fusion"]+EPS for p in origins): return False
        old["axe"] = resulting
        old["_origines"] = origins
        old["longueur"] = math.dist(*resulting)
        old["_retained"] += wall["_retained"]
        old["_groups"].update(wall["_groups"])
        if same_group:
            # Le fragment n'impose pas sa mesure à toute la paire consolidée.
            best = min(old["_retained"],key=lambda k:quality(retained[k]))
            old["epaisseur"] = retained[best][0]
        old["handles_sources"] = sorted(set(old["handles_sources"]+wall["handles_sources"]))
        old["sources"] += [s for s in wall["sources"] if s not in old["sources"]]
        for key in ("_covered","_explained"):
            for index,parts in wall[key].items(): old[key][index].extend(parts)
        if wall["confiance"] == "faible":
            old["confiance"] = "faible"
            old["motif"] += " Portion fusionnée : "+wall["motif"]
        if old["classement"] != wall["classement"]:
            old["classement"] = "à confirmer"
            old["motif"] += " Classement à confirmer : indices différents sur les portions fusionnées."
        return True
    merged = []
    for wall in sorted(walls,key=lambda w:(w["axe"],w["epaisseur"])):
        index = 0
        while index < len(merged):
            old = merged[index]
            if fuse(old,wall):
                wall = merged.pop(index)
                index = 0
            else:
                index += 1
        merged.append(wall)
    # Le seuil porte aussi sur chaque axe final. Un fragment non fusionnable
    # ne devient jamais un voile ; seule sa provenance peut être rattachée.
    fragments = [w for w in merged if math.dist(*w["axe"]) < minimum-EPS]
    merged = [w for w in merged if math.dist(*w["axe"]) >= minimum-EPS]
    for fragment in fragments:
        for wall in merged:
            if not any(same_pair(retained[a],retained[b],require_overlap=False)
                       for a in wall["_retained"] for b in fragment["_retained"]): continue
            if min(near_segment(p,*wall["axe"]) for p in fragment["axe"]) > .01+EPS: continue
            wall["handles_sources"] = sorted(set(wall["handles_sources"]+fragment["handles_sources"]))
            wall["sources"] += [s for s in fragment["sources"] if s not in wall["sources"]]
            break
    # Les retours de redent ont des faces de même ressaut, décalées aussi
    # longitudinalement : leur intersection seule ne rejoint pas les façades.
    # Partir des contacts DESSINÉS avec les faces des voiles déjà reconnus.
    # Aucune paire de bouts libres ne suffit à inventer un raccord.
    anchors = list(merged)
    anchor_axes = [dict(zip(("a","b"),w["axe"])) for w in anchors]
    contact_tolerance = config["tolerance_superposition"]
    redents = collections.defaultdict(set)
    for i,s in enumerate(eligible):
        su,_ = basis(s)
        contacts = [[],[]]
        for wi,wall in enumerate(anchors):
            wu,_ = basis(anchor_axes[wi])
            if abs(dot(su,wu)) > math.sin(math.radians(tolerance))+EPS: continue
            faces = set(wall["_covered"]) | set(wall["_explained"])
            for end,p in enumerate((s["a"],s["b"])):
                extremity = min((0,1),key=lambda k:math.dist(p,wall["axe"][k]))
                q = wall["axe"][extremity]
                if abs(dot((p[0]-q[0],p[1]-q[1]),wu)) > max(config["epaisseurs"])+contact_tolerance: continue
                if any(near_segment(p,eligible[k]["a"],eligible[k]["b"]) <= contact_tolerance+EPS for k in faces):
                    contacts[end].append((wi,extremity))
        for first in contacts[0]:
            for second in contacts[1]:
                wi,we = first; vj,ve = second
                if wi == vj or not parallel(anchor_axes[wi],anchor_axes[vj],tolerance): continue
                a,b = anchors[wi],anchors[vj]
                # Deux façades qui repartent du même côté forment un U, pas
                # un ressaut. Leurs directions vers l'intérieur sont opposées.
                inward_a = tuple(a["axe"][1-we][k]-a["axe"][we][k] for k in (0,1))
                inward_b = tuple(b["axe"][1-ve][k]-b["axe"][ve][k] for k in (0,1))
                if dot(inward_a,inward_b) >= 0: continue
                offset = abs(dot(tuple(a["axe"][we][k]-b["axe"][ve][k] for k in (0,1)),su))
                if offset <= (a["epaisseur"]+b["epaisseur"])/2+contact_tolerance: continue
                redents[tuple(sorted((first,second)))].add(i)
    proposals = []
    for ends,indices in sorted(redents.items()):
        # Un trait seul (même dupliqué) n'est pas un retour ambigu et ne doit
        # pas non plus bloquer un vrai redent par un conflit de propositions.
        if not any(j > i and j not in copies[i] and opposition(eligible[i],eligible[j],tolerance)
                   for i in indices for j in indices): continue
        choices = []
        evidence = set(indices)
        for i in sorted(indices):
            u,_ = basis(eligible[i])
            evidence.update(k for k,_,_ in sharing(i,u,*extent(eligible[i],u)))
        for i in sorted(indices):
            for j in sorted(indices):
                if j <= i or j in copies[i]: continue
                a,b = eligible[i],eligible[j]
                cp = opposition(a,b,tolerance)
                if not cp: continue
                u,n,lo,hi,ca,cb = cp
                distances = gaps(a,b,u,n,lo,hi)
                if distances[0]*distances[1] <= 0 or not all(admitted(abs(d),config) for d in distances): continue
                if min(lengths[i],lengths[j]) < config["longueur_minimale_segment"]-EPS: continue
                if not a["handle"] or not b["handle"]: continue
                # Même garde des faces intermédiaires que l'appariement normal,
                # mais un retour ambigu est refusé en entier, sans compléter
                # arbitrairement une portion déjà choisie par l'ordre glouton.
                crossed = False
                for k,c in enumerate(eligible):
                    if k in (i,j) or not parallel(a,c,tolerance): continue
                    left,right = extent(c,u)
                    start,end = max(lo,left),min(hi,right)
                    if end-start <= EPS: continue
                    duplicate_parts = [copy_range(face,k,u) for face in (i,j) if k in copies[face]]
                    cuts = [start,end]
                    for face in (a,b):
                        d0,d1 = gaps(face,c,u,n,start,end)
                        if abs(d1-d0) > EPS:
                            for boundary in (-EPS,EPS):
                                t = start+(boundary-d0)*(end-start)/(d1-d0)
                                if start < t < end: cuts.append(t)
                    cuts.sort()
                    for left,right in zip(cuts,cuts[1:]):
                        t = (left+right)/2
                        ya,yb,yc = (ordinate(s,u,n,t) for s in (a,b,c))
                        if min(ya,yb)+EPS < yc < max(ya,yb)-EPS and subtract_intervals(left,right,duplicate_parts):
                            crossed = True; evidence.add(k)
                if crossed: continue
                axis = [tuple(u[k]*t+n[k]*(ordinate(a,u,n,t)+ordinate(b,u,n,t))/2 for k in (0,1)) for t in (lo,hi)]
                hits = [intersection(*axis,*anchors[wi]["axe"]) for wi,_ in ends]
                if any(p is None for p in hits): continue
                start,end = sorted(dot(p,u) for p in hits)
                if end-start < minimum-EPS: continue
                distance = sum(abs(d) for d in distances)/2
                if any(math.dist(p,anchors[wi]["axe"][we]) > distance/2+contact_tolerance+EPS
                       for p,(wi,we) in zip(hits,ends)): continue
                if any(math.dist(p,anchors[wi]["axe"][1-we]) < minimum-EPS
                       for p,(wi,we) in zip(hits,ends)): continue
                # Le prolongement du retour reste à l'intérieur des épaisseurs
                # des façades, jamais au travers d'un vide non dessiné.
                if any(near_segment(p,*axis) > anchors[wi]["epaisseur"]/2+contact_tolerance+EPS
                       for p,(wi,_) in zip(hits,ends)): continue
                full_distances = gaps(a,b,u,n,start,end)
                if not all(admitted(abs(d),config) for d in full_distances): continue
                distance = sum(abs(d) for d in full_distances)/2
                candidate = (distance,i,j,pair_values(a,b,u,n,start,end))
                choices.append((candidate,hits))
        distinct = []
        for choice in sorted(choices,key=lambda item:quality(item[0])):
            if not any(same_pair(old[0],choice[0],require_overlap=False) for old in distinct):
                distinct.append(choice)
        # La continuité de l'épaisseur structurelle départage les couches ;
        # jamais le nombre de copies ni l'ordre glouton des appariements.
        facade_thicknesses = {nominal(anchors[wi]["epaisseur"]) for wi,_ in ends}
        if len(distinct) > 1 and len(facade_thicknesses) == 1:
            compatible = [choice for choice in distinct if nominal(choice[0][0]) in facade_thicknesses]
            if compatible: distinct = compatible
        proposals.append((ends,indices,evidence,distinct))
    removed = set()
    additions = []
    for ends,indices,evidence,choices in proposals:
        # Une même extrémité ou une même face attribuable à deux redents est
        # ambiguë elle aussi : ne pas dépendre de l'ordre des propositions.
        conflict = any(other_ends != ends and
                       (set(ends) & set(other_ends) or
                        any(i == j or j in copies[i] for i in indices for j in other_indices))
                       for other_ends,other_indices,_,_ in proposals)
        local = [w for w in anchors if all(retained[k][1] in evidence and retained[k][2] in evidence
                                          for k in w["_retained"])]
        # Une copie courte peut appartenir à un voile continu beaucoup plus
        # long. Le remplacer par le seul ressaut détruirait le reste du voile.
        # Sans découpe démontrée, conserver toute la géométrie et signaler.
        extends_existing = False
        overlapping = []
        if len(choices) == 1:
            cp = choices[0][0][3]
            margin = max(anchors[wi]["epaisseur"] for wi,_ in ends)/2+contact_tolerance
            extends_existing = any(dot(p,cp[0]) < cp[2]-margin-EPS or dot(p,cp[0]) > cp[3]+margin+EPS
                                   for w in local for p in w["axe"])
            if not conflict:
                # Seules les portions locales effectivement remplacées sont
                # exclues : contrôler tous les voiles qui resteraient, quelles
                # que soient leurs sources, ainsi que les retours déjà ajoutés.
                replaced = {id(w) for w in local} if not extends_existing else set()
                axis = dict(zip(("a","b"),choices[0][1]))
                u,n = basis(axis)
                lo,hi = extent(axis,u)
                # Chaque bout dispose de la demi-épaisseur de SA façade :
                # un axe existant peut s'arrêter au nu, avant l'axe de raccord.
                bounds = sorted((dot(p,u),anchors[wi]["epaisseur"]/2+contact_tolerance)
                                for p,(wi,_) in zip(choices[0][1],ends))
                covered_hits = None
                for w in anchors+additions:
                    if id(w) in removed or id(w) in replaced: continue
                    existing = dict(zip(("a","b"),w["axe"]))
                    if not parallel(axis,existing,tolerance): continue
                    left,right = extent(existing,u)
                    start,end = max(lo,left),min(hi,right)
                    if end-start <= contact_tolerance+EPS: continue
                    if any(abs(d)>contact_tolerance+EPS for d in gaps(axis,existing,u,n,start,end)): continue
                    overlapping.append(w)
                    if left <= lo+bounds[0][1]+EPS and right >= hi-bounds[1][1]-EPS:
                        hits = [intersection(*w["axe"],*anchors[wi]["axe"]) for wi,_ in ends]
                        if all(p is not None for p in hits):
                            covered_hits = hits
                            break
                # Le voile porteur reste intact. Seules les façades rejoignent
                # son axe réel, comme lorsqu'un retour est ajouté.
                if covered_hits is not None:
                    for p,(wi,we) in zip(covered_hits,ends):
                        facade = anchors[wi]
                        facade["axe"][we] = p
                        facade["longueur"] = math.dist(*facade["axe"])
                    continue
        if len(choices) != 1 or conflict or extends_existing or overlapping:
            sources = indices_sources(evidence)
            for w in overlapping:
                sources += [s for s in w["sources"] if s not in sources]
            p = tuple(sum(eligible[i]["a"][k]+eligible[i]["b"][k] for i in indices)/(2*len(indices)) for k in (0,1))
            motif = ("Retour de décrochement non reconnu : faces communes à un voile continu plus long."
                     if extends_existing else
                     "Retour de décrochement non reconnu : recouvrement partiel avec un voile existant."
                     if overlapping else "Retour de décrochement non reconnu : choix des faces ou raccord ambigu.")
            entry = doute(motif,p,[s["handle"] for s in sources])
            entry["sources"] = sources
            doubts.append(entry)
            continue
        # Aucune suppression ni mutation n'a lieu tant que le retour n'est
        # pas reconnu sans ambiguïté. Un doute ajoute seulement un diagnostic.
        removed.update(id(w) for w in local)
        candidate,hits = choices[0]
        distance,i,j,cp = candidate
        retained_index = len(retained)
        retained.append(candidate)
        retained_groups.append(len(groups)+retained_index)
        original_pair = opposition(eligible[i],eligible[j],tolerance)
        wall = construire_voile(retained_index,original_pair[3]-original_pair[2],enveloppe_faces=True)
        wall["motif"] += " Retour de décrochement raccordé aux axes des deux voiles adjacents."
        additions.append(wall)
        for p,(wi,we) in zip(hits,ends):
            facade = anchors[wi]
            facade["axe"][we] = p
            facade["longueur"] = math.dist(*facade["axe"])
    merged = [w for w in merged if id(w) not in removed]+additions
    covered = collections.defaultdict(list)
    explained = collections.defaultdict(list)
    for wall in merged:
        for target,key in ((covered,"_covered"),(explained,"_explained")):
            for index,parts in wall[key].items(): target[index].extend(parts)
    # Les fragments écartés ne sont ni couverts ni occupés. Ils peuvent être
    # une perte réelle, soumise au même seuil de 1 cm que les autres reliquats.
    used = covered
    for fragment in fragments:
        lost_pairs.extend((retained[k][1],retained[k][2],retained[k][3]) for k in fragment["_retained"])
    lost_motif = "Reliquat de voile inférieur au recouvrement minimal : portion non retenue."
    lost_portions = []
    for i,j,cp in lost_pairs:
        u,n,lo,hi,_,_ = cp
        for start,end in subtract_intervals(lo,hi,occupied_in(i,u)+occupied_in(j,u)):
            concerned = []
            for wall in merged:
                for k in wall["_retained"]:
                    _,ri,rj,rp = retained[k]
                    for left,right in ((ri,rj),(rj,ri)):
                        if not any(face==other or other in copies[face] for face,other in ((i,left),(j,right))): continue
                        if not all(parallel(eligible[face],eligible[other],tolerance) and
                                   all(abs(d)<=config["tolerance_superposition"]+EPS
                                       for d in gaps(eligible[face],eligible[other],u,n,start,end))
                                   for face,other in ((i,left),(j,right))): continue
                        left_end,right_end = sorted(dot(p,u) for p in wall["axe"])
                        separation = max(left_end-end,start-right_end,0)
                        concerned.append((separation,wall))
                        break
            if not concerned: continue
            # Une longue source commune ne doit pas déclasser tous ses voiles.
            separation,wall = min(concerned,key=lambda item:(item[0],item[1]["axe"]))
            sources = indices_sources({k for face in (i,j) for k,_,_ in sharing(face,u,start,end)})
            if separation <= .01+EPS:
                wall["sources"] += [s for s in sources if s not in wall["sources"]]
                wall["handles_sources"] = sorted(set(wall["handles_sources"]) | {s["handle"] for s in sources if s["handle"]})
            # Les intervalles proviennent de vrais vis-à-vis, après rejet local.
            # Une différence millimétrique garde sa provenance sans perte signalée.
            if end-start < .01-EPS: continue
            wall["confiance"] = "faible"
            if lost_motif not in wall["motif"]: wall["motif"] += " "+lost_motif
            a,b = eligible[i],eligible[j]
            portion = [tuple(u[k]*t+n[k]*(ordinate(a,u,n,t)+ordinate(b,u,n,t))/2
                             for k in (0,1)) for t in (start,end)]
            sources += [s for s in wall["sources"] if s not in sources]
            entry = doute(lost_motif,portion[0],[s["handle"] for s in sources])
            entry.update(portion=portion,sources=sources)
            lost_portions.append(entry)
    # Ce motif ne passe pas par le filtre des doutes courts.
    doubts.extend(regrouper_portions(lost_portions,config))
    for i,s in enumerate(eligible):
        u,_ = basis(s)
        start,end = extent(s,u)
        for lo,hi in subtract_intervals(start,end,covered[i]+explained[i]+double_parts[i]):
            if hi-lo >= .50-EPS:
                report_portion("Portion de structure d'au moins 0,50 m sans vis-à-vis retenu.",i,u,lo,hi)
    by_motif = collections.defaultdict(lambda:collections.defaultdict(list))
    for (motif,index),intervals in sorted(portion_doubts.items()):
        for lo,hi in union_intervals(intervals):
            if motif.startswith(("Écart non admis","Appariement ambigu : face intermédiaire")):
                occupied = covered[index]+explained[index]
                if motif.startswith("Écart non admis"): occupied += double_parts[index]
                portions = subtract_intervals(lo,hi,occupied)
            else:
                portions = [(lo,hi)]
            by_motif[motif][index].extend(portions)
    pending_portions = []
    for motif,intervals in sorted(by_motif.items()):
        for index,parts in sorted(physical(intervals).items()):
            s = eligible[index]; u,_ = basis(s)
            for start,end in parts:
                portion = [face_point(s,u,t) for t in (start,end)]
                indices = {k for k,_,_ in sharing(index,u,start,end)}
                if motif == double_motif:
                    for k,ku,l,h,related in extra_portions:
                        if k not in indices: continue
                        left,right = project_interval(eligible[k],ku,u,l,h)
                        if min(end,right)-max(start,left)>EPS: indices.update(related)
                sources = indices_sources(indices)
                entry = doute(motif,portion[0],[source["handle"] for source in sources])
                entry.update(portion=portion,sources=sources)
                pending_portions.append(entry)
    short_lengths = collections.Counter()
    for entry in regrouper_portions(pending_portions,config):
        motif = entry["motif"]
        length = math.dist(*entry["portion"])
        if motif.startswith(("Écart non admis","Appariement ambigu : face intermédiaire")) and length < minimum-EPS:
            plan["evenements"]["Doute court non publié : "+motif] += 1
            short_lengths[motif] += length
        else:
            doubts.append(entry)
    plan["longueur_doutes_courts_non_publies_par_motif"] = dict(sorted(short_lengths.items()))
    plan["longueur_doutes_courts_non_publies"] = sum(short_lengths.values())
    unit = plan["unite"]
    if unit != 6 and (unit is not None or not merged):
        doubts.append(doute("Unité incohérente ou mètre non confirmé par les épaisseurs.",gravite="bloquant"))
    if not merged:
        doubts.append(doute("Aucun voile trouvé.",gravite="bloquant"))
    # Un blocage interdit de proposer une géométrie exploitable comme des mètres.
    if any(d["gravite"] == "bloquant" for d in doubts):
        merged = []
    short_doubts = []
    kept = []
    for entry in doubts:
        if entry["gravite"] == "bloquant" or not entry["motif"].startswith("Voile potentiel très court"):
            kept.append(entry)
            continue
        p = entry["position"]
        if any(sur_voile(p,w) for w in merged): continue
        old = next((d for d in short_doubts if math.dist(p,d["position"])<=.02+EPS),None)
        if old is None:
            short_doubts.append(entry)
        else:
            old["handles_sources"] = sorted(set(old["handles_sources"]+entry["handles_sources"]))
            old["sources"] += [s for s in entry["sources"] if s not in old["sources"]]
    doubts = kept+short_doubts
    for wall in merged:
        for key in ("_origines","_retained","_groups","_covered","_explained"):
            wall.pop(key)
    plan["longueur_structure_zone"] = total_length
    physical_covered = physical(covered) if merged else {}
    plan["longueur_structure_couverte"] = sum(hi-lo for parts in physical_covered.values() for lo,hi in parts)
    # Les faces expliquées restent distinctes des faces couvertes par les voiles.
    explanation = {i:[part for lo,hi in intervals
                      for part in subtract_intervals(lo,hi,physical_covered.get(i,[]))]
                   for i,intervals in physical(explained).items()} if merged else {}
    plan["longueur_structure_expliquee_faces_3_11"] = sum(hi-lo for intervals in explanation.values() for lo,hi in intervals)
    plan["segments_structure_expliques_faces_3_11"] = sum(bool(intervals) for intervals in explanation.values())
    merged.sort(key=lambda w:(w["axe"],w["epaisseur"],w["handles_sources"]))
    for i,w in enumerate(merged,1): w["id"] = f"V{i:04d}"
    joints = []
    for t in sorted(plan["textes"],key=lambda t:(t["position"],t["texte"],t["handles_sources"])):
        content = re.sub(r"\\[Pp]", " ",t["texte"])
        if re.search(r"\bJD\b",content,re.I):
            p = t["position"]
            joints.append({"id":f"J{len(joints)+1:04d}","position":p,"handles_sources":t["handles_sources"],
                           "voiles_proches":[w["id"] for w in merged if near_segment(p,*w["axe"])<2],
                           "motif":"Joint de dilatation : tracé à confirmer sur la fiche."})
            doubts.append(doute("Repère JD : tracé du joint à confirmer sur la fiche.",p,t["handles_sources"]))
    unique = {json.dumps(d,sort_keys=True,ensure_ascii=False):d for d in doubts}
    doubts = sorted(unique.values(),key=lambda d:(d["position"] is None,d["position"] or [],d["gravite"],d["motif"],d["handles_sources"]))
    for i,d in enumerate(doubts,1): d["id"] = f"D{i:04d}"
    return merged,joints,doubts,structure


def arrondir(data):
    if isinstance(data,float): return round(data,9) or 0.0
    if isinstance(data,(tuple,list)): return [arrondir(x) for x in data]
    if isinstance(data,dict): return {k:arrondir(v) for k,v in data.items()}
    return data


def verification_dxf(structure,walls,doubts,joints,unite=6,cages=(),limites=()):
    pairs = [(0,"SECTION"),(2,"HEADER"),(9,"$ACADVER"),(1,"AC1009"),(9,"$INSUNITS"),(70,unite),(0,"ENDSEC"),
             (0,"SECTION"),(2,"TABLES"),(0,"TABLE"),(2,"LAYER"),(70,9)]
    names = ["SOURCE_STRUCTURE","VOILE_RETENU","VOILE_AXE","DOUTE","JOINT","ID"]
    for i,name in enumerate(names,1):
        pairs.extend([(0,"LAYER"),(2,"LOT1_"+name),(70,0),(62,i),(6,"CONTINUOUS")])
    for name in ('CAGE','JOINT_TRACE','LIMITE_NIVEAU'):
        pairs.extend([(0,'LAYER'),(2,name),(70,0),(62,7),(6,'CONTINUOUS')])
    pairs.extend([(0,"ENDTAB"),(0,"ENDSEC"),(0,"SECTION"),(2,"ENTITIES")])
    counter = 0
    def entity(kind,layer,values):
        nonlocal counter
        counter += 1
        pairs.extend([(0,kind),(5,format(counter,"X")),(8,layer if layer in ('CAGE','JOINT_TRACE','LIMITE_NIVEAU') else "LOT1_"+layer)]+values)
    def line(layer,a,b):
        entity("LINE",layer,[(10,a[0]),(20,a[1]),(30,0),(11,b[0]),(21,b[1]),(31,0)])
    def label(p,text):
        entity("TEXT","ID",[(10,p[0]),(20,p[1]),(30,0),(40,.12),(1,text)])
    for s in structure: line("SOURCE_STRUCTURE",s["a"],s["b"])
    for w in walls:
        a,b = w["axe"]
        _,n = basis({"a":a,"b":b})
        half = w["epaisseur"]/2
        corners = [(p[0]+sign*n[0]*half,p[1]+sign*n[1]*half) for p,sign in ((a,1),(b,1),(b,-1),(a,-1))]
        for i in range(4): line("VOILE_RETENU",corners[i],corners[(i+1)%4])
        line("VOILE_AXE",a,b); label(a,w["id"])
    for items,layer in ((doubts,"DOUTE"),(joints,"JOINT")):
        for item in items:
            markers=reperes_joint(item) if layer=='JOINT' else [item]
            for marker in markers:
                p = marker['position']
                if p is None: continue
                line(layer,(p[0]-.1,p[1]-.1),(p[0]+.1,p[1]+.1))
                line(layer,(p[0]-.1,p[1]+.1),(p[0]+.1,p[1]-.1)); label(p,item["id"])
    for cage in cages:
        points=cage['contour']
        entity('POLYLINE','CAGE',[(66,1),(70,1),(10,0),(20,0),(30,0)])
        for p in points:
            entity('VERTEX','CAGE',[(10,p[0]),(20,p[1]),(30,0)])
        entity('SEQEND','CAGE',[])
    for joint in joints:
        if joint.get('trace'): line('JOINT_TRACE',*joint['trace'])
    for limite in limites: line('LIMITE_NIVEAU',*limite['trace'])
    pairs.extend([(0,"ENDSEC"),(0,"EOF")])
    return ("\n".join(str(arrondir(v)) for pair in pairs for v in pair)+"\n").encode("ascii")


COLUMNS = ["type","id","x1","y1","x2","y2","longueur","epaisseur","classement","confiance","motif","verdict","remarque"]


def liste_csv(walls,doubts,joints,groupes=(),*,empreinte_brouillon):
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream,fieldnames=COLUMNS,delimiter=";",lineterminator="\r\n")
    writer.writeheader()
    for kind,items in (("voile",walls),("doute",doubts),("joint",joints)):
        for item in items:
            row = {k:item[k] for k in ("id","longueur","epaisseur","classement","confiance","motif") if k in item}
            row["type"] = kind
            if kind == "voile":
                row.update(zip(("x1","y1","x2","y2"),item["axe"][0]+item["axe"][1]))
            elif item["position"] is not None: row.update(zip(("x1","y1"),item["position"]))
            writer.writerow(row)
    for i,groupe in enumerate(groupes,1):
        writer.writerow({'type':'groupe','id':f'G{i:04d}','motif':groupe['motif'],'confiance':groupe['decision_possible']})
    writer.writerow({'type':'empreinte_brouillon','id':empreinte_brouillon})
    return stream.getvalue().encode("utf-8-sig")


def publier_sorties(targets,contents,expected_axes,validate_targets):
    """Préparer, relire et remplacer une génération ; restaurer sur erreur IO."""
    temporary = []
    backups = {}
    published = []
    preserve_backups = False
    def stage(content,suffix):
        descriptor,name = tempfile.mkstemp(prefix=".lot1-",suffix=suffix,dir=targets[0].parent)
        path = Path(name)
        temporary.append(path)
        with os.fdopen(descriptor,"wb") as stream:
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
        return path
    try:
        staged = [stage(content,".tmp") for content in contents]
        checked = lire_dxf(staged[1])
        if sum(s["calque"]=="LOT1_VOILE_AXE" for s in checked["segments"]) != expected_axes:
            raise ValueError("Échec de relecture du DXF temporaire de vérification.")
        validate_targets()
        # Copies séparées, écrites et fermées avant le premier remplacement.
        # Ne pas déplacer une ancienne sortie qui peut être ouverte dans Excel.
        for target in targets:
            if target.exists(): backups[target] = stage(target.read_bytes(),".bak")
        for target,path in zip(targets,staged):
            os.replace(path,target)
            published.append(target)
    except (OSError,ValueError) as exc:
        failures = []
        for target in reversed(published):
            try:
                if target in backups:
                    os.replace(backups[target],target)
                else:
                    target.unlink()
            except OSError as restore_error:
                failures.append(str(restore_error))
        if failures:
            preserve_backups = True
            raise ValueError("Publication échouée ; restauration incomplète, sauvegardes .lot1-*.bak conservées : "+" ; ".join(failures)) from exc
        raise ValueError("Publication annulée ; génération précédente conservée : "+str(exc)) from exc
    finally:
        for path in temporary:
            if preserve_backups and path in backups.values(): continue
            path.unlink(missing_ok=True)


def classer_bords_cages(walls,cages):
    """Ne proposer une classe cage qu'à partir de la couverture réelle de l'axe."""
    for wall in walls:
        length=math.dist(*wall['axe'])
        if length<=EPS: continue
        origin=wall['axe'][0]
        u=tuple((wall['axe'][1][k]-origin[k])/length for k in (0,1))
        ids=[]; whole=False
        for cage in sorted(cages,key=lambda c:c['id']):
            intervals=[]
            for p in cage['portions_bord']:
                if p['id']!=wall['id']: continue
                ends=sorted(dot((v[0]-origin[0],v[1]-origin[1]),u) for v in (p['debut'],p['fin']))
                lo,hi=max(0,ends[0]),min(length,ends[1])
                if hi-lo>EPS: intervals.append((lo,hi))
            covered=sum(hi-lo for lo,hi in union_intervals(intervals))
            if covered<=EPS: continue
            ids.append(cage['id'])
            if cage['classement']=='cage' and covered>=.90*length-EPS: whole=True
        if whole:
            wall['classement']='cage'
        elif ids:
            wall['borde_cage']=sorted(set(ids))


def doutes_raccord_ambigu(ambiguous):
    """Doutes « Raccord d'axe ambigu », avec les identifiants définitifs des voiles."""
    result = []
    for wall,p,others in ambiguous:
        names = sorted({w["id"] for w in others})
        entry = doute(motif_raccord_ambigu(wall["id"],names),p,
                      wall["handles_sources"]+[h for w in others for h in w["handles_sources"]])
        entry["voiles"] = [wall["id"]]+names
        result.append(entry)
    return result


def analyser(source,sortie,config=None,etage=None):
    """Analyser sans écrire dans le dossier source, y compris par lien existant."""
    cfg = configuration(config)
    source = Path(source).resolve(strict=True)
    output = Path(sortie).resolve()
    if output == source or output == source.parent or source.parent in output.parents:
        raise ValueError("Écriture refusée dans le dossier du DXF source ou un de ses sous-dossiers.")
    names = ("fiche_brouillon.json","verification.dxf","liste_verification.csv","resume.txt")
    targets = [output/name for name in names]
    def validate_targets():
        for target in targets:
            resolved = target.resolve()
            if target.is_symlink() or resolved == source or resolved.parent == source.parent or source.parent in resolved.parents:
                raise ValueError("Sortie refusée : lien ou destination dans le dossier source.")
            if target.exists() and (not target.is_file() or os.path.samefile(source,target) or target.stat().st_nlink>1):
                raise ValueError("Sortie refusée : fichier lié ou destination non régulière.")
    validate_targets()
    data = source.read_bytes()
    plan = lire_dxf(data,cfg)
    walls,joints,doubts,structure = geometrie(plan,cfg)
    joints = enrichir_joints(walls,joints,cfg)
    walls_before_fusion = walls
    walls,extra = fusionner_baies(walls,joints,cfg)
    # D-075 : raccords d'axe à axe sur les voiles déjà réunis par les baies. Avant la fusion,
    # un voile en T prolongé croiserait l'espace entre deux morceaux d'un voile traversant
    # et empêcherait de les réunir. Les tracés de joint sont ensuite recalculés sur ces axes.
    extra += doutes_raccord_ambigu(raccorder_axes(walls,cfg))
    joints = actualiser_joints(walls,joints,walls_before_fusion)
    cages,cage_doubts = proposer_cages(walls,plan['textes'],structure,plan['blocs'],cfg)
    classer_bords_cages(walls,cages)
    limites,limit_doubts = proposer_limites(walls,plan['textes'],structure,cfg)
    doubts = [d for d in doubts if d['motif'] != 'Repère JD : tracé du joint à confirmer sur la fiche.']
    extra += cage_doubts+limit_doubts
    extra += [doute('Tracé du joint non déduit',j['position'],j['handles_sources']) for j in joints if j['trace'] is None]
    extra += [doute('Tracé du joint non borné',j['position'],j['handles_sources']) for j in joints if j.get('trace_non_bornee')]
    doubts.extend(extra)
    doubts.sort(key=lambda d:(d['position'] is None,tuple(d['position'] or ()),d['motif'],d['handles_sources']))
    for i,d in enumerate(doubts,1): d['id']=f'D{i:04d}'
    groupes = grouper_doutes(doubts)
    counts = dict(sorted(collections.Counter(d["gravite"] for d in doubts).items()))
    summary = {"voiles":len(walls),"joints":len(joints),"doutes":counts,"segments_structure":len(structure),
               "types_lus":dict(sorted(plan["types"].items())),"types_ignores":dict(sorted(plan["ignores"].items())),
               "evenements_comptes":dict(sorted(plan["evenements"].items())),
               "longueur_doutes_courts_non_publies":plan["longueur_doutes_courts_non_publies"],
               "longueur_doutes_courts_non_publies_par_motif":plan["longueur_doutes_courts_non_publies_par_motif"],
               "longueur_structure_zone_utile":plan["longueur_structure_zone"],
               "longueur_structure_couverte_par_voiles":plan["longueur_structure_couverte"],
               "longueur_structure_expliquee_faces_3_11":plan["longueur_structure_expliquee_faces_3_11"],
               "segments_structure_expliques_faces_3_11":plan["segments_structure_expliques_faces_3_11"],
               "part_structure_couverte_par_voiles":plan["longueur_structure_couverte"]/plan["longueur_structure_zone"] if plan["longueur_structure_zone"] else 0,
               "part_structure_expliquee_faces_3_11":plan["longueur_structure_expliquee_faces_3_11"]/plan["longueur_structure_zone"] if plan["longueur_structure_zone"] else 0,
               "longueur_axes_voiles":sum(w["longueur"] for w in walls),
               "doutes_par_motif":dict(sorted(collections.Counter(d["motif"] for d in doubts).items()))}
    fiche = arrondir({"version_fiche":2,"etage":etage,"statut":"brouillon","source":{"fichier":source.name,"sha256":hashlib.sha256(data).hexdigest()},
             "unites":{"insunits":plan["unite"],"coordonnees":"mètres" if plan["unite"]==6 or (plan["unite"] is None and walls) else "non confirmées",
                        "origine":"HEADER" if plan["unite"] is not None else "inférence par épaisseurs, à vérifier"},
             "configuration":cfg,"resume":summary,"voiles":walls,"joints":joints,"doutes":doubts,
             "cages":cages,"limites_niveau":limites,"groupes_doutes":groupes,
             "remarque":"Rien n'a été vérifié par un humain. Baies, cages et limites sont des propositions à confirmer."})
    unite_export = plan["unite"] if plan["unite"] is not None else (6 if walls else 0)
    dxf = verification_dxf(structure,walls,doubts,joints,unite_export,cages,limites)
    report = "Brouillon — rien n'a été vérifié par un humain.\n"+json.dumps(summary,ensure_ascii=False,indent=2,sort_keys=True)+"\nBaies, cages et limites à confirmer.\n"
    fiche_bytes = (json.dumps(fiche,ensure_ascii=False,indent=2,sort_keys=True,allow_nan=False)+"\n").encode("utf-8")
    contents = [fiche_bytes,dxf,
                liste_csv(fiche["voiles"],fiche["doutes"],fiche["joints"],fiche['groupes_doutes'],
                          empreinte_brouillon=hashlib.sha256(fiche_bytes).hexdigest()),report.encode("utf-8")]
    output.mkdir(parents=True,exist_ok=True)
    publier_sorties(targets,contents,len(walls),validate_targets)
    return fiche


def bilan(path):
    counts = collections.Counter()
    ids = set()
    with Path(path).open(encoding="utf-8-sig",newline="") as stream:
        reader = csv.DictReader(stream,delimiter=";")
        if not reader.fieldnames or not {"type","id","verdict"}.issubset(reader.fieldnames):
            raise ValueError("CSV invalide : colonnes type, id et verdict requises.")
        for row in reader:
            if None in row or any(v is None for v in row.values()):
                raise ValueError("CSV invalide : nombre de colonnes incohérent.")
            kind, verdict, ident = (row[k].strip().lower() for k in ("type","verdict","id"))
            if not kind and not ident and not verdict: continue
            if kind == 'empreinte_brouillon': continue
            if kind not in ("voile","doute","joint","groupe"):
                raise ValueError("Type de ligne CSV inconnu.")
            if not ident or ident in ids:
                raise ValueError("Identifiant CSV absent ou dupliqué.")
            ids.add(ident)
            if kind != "voile": continue
            if verdict not in ("","exact","faux","invente","manquant"):
                raise ValueError("Verdict de voile inconnu : exact, faux, invente ou manquant attendus.")
            counts[verdict or "sans_verdict"] += 1
    total = sum(counts[k] for k in ("exact","faux","invente","sans_verdict"))
    complete = total > 0 and counts["sans_verdict"] == 0
    ratio = counts["exact"]/total if total else None
    reference = counts["exact"]+counts["manquant"]
    recall = counts["exact"]/reference if reference else None
    warning = "ATTENTION : rappel inférieur à 90 % ; des voiles manquants empêchent une couverture suffisante, même si le seuil sur les voiles retenus permet de continuer." if recall is not None and recall < .9 else None
    conclusion = None
    if complete:
        conclusion = "continuer" if ratio>=.9 and counts["invente"]==0 else "reexamen" if ratio>=.7 else "arret_ou_changement_de_methode"
    return {"statut":"complet" if complete else "incomplet","conclusion":conclusion,"voiles_retenus":total,
            "part_exact":ratio,"rappel":recall,"avertissement_rappel":warning,
            **{k:counts[k] for k in ("exact","faux","invente","manquant","sans_verdict")}}


def main(argv=None):
    parser = argparse.ArgumentParser(description="Lecture prudente d'un DXF ASCII et bilan de vérification.")
    commands = parser.add_subparsers(dest="commande",required=True)
    analyze = commands.add_parser("analyser",help="Produire les quatre fichiers de vérification.")
    analyze.add_argument("fichier"); analyze.add_argument("--sortie",required=True); analyze.add_argument("--config")
    analyze.add_argument('--etage',help='Étiquette libre facultative, sans choix de niveau.')
    review = commands.add_parser("bilan",help="Calculer le bilan d'une liste remplie.")
    review.add_argument("liste")
    validate = commands.add_parser('valider',help='Appliquer les décisions humaines et publier une fiche immuable.')
    validate.add_argument('fiche'); validate.add_argument('decisions'); validate.add_argument('--nom',required=True)
    validate.add_argument('--verification'); validate.add_argument('--sortie')
    check = commands.add_parser('verifier-fiche',help='Vérifier le format, les lots et le SHA-256.')
    check.add_argument('fiche')
    args = parser.parse_args(argv)
    try:
        if args.commande == "analyser":
            fiche = analyser(args.fichier,args.sortie,args.config,args.etage)
            print(json.dumps(fiche["resume"],ensure_ascii=False,indent=2))
            print("Brouillon produit. Rien n'a été vérifié par un humain.")
            return 2 if any(d["gravite"]=="bloquant" for d in fiche["doutes"]) else 0
        if args.commande in ('valider','verifier-fiche'):
            from .validation import valider, verifier_fiche
            if args.commande=='valider':
                fiche=valider(args.fiche,args.decisions,args.nom,verification=args.verification,sortie=args.sortie)
                result={'nom':fiche['nom'],'comptages':{lot:len(ids) for lot,ids in sorted(fiche['lots'].items())}}
            else:
                result=verifier_fiche(args.fiche)
            print(json.dumps(result,ensure_ascii=False,indent=2))
        else:
            print(json.dumps(bilan(args.liste),ensure_ascii=False,indent=2))
        return 0
    except (OSError,ValueError,TypeError,KeyError,OverflowError,RecursionError,csv.Error) as exc:
        print(f"Erreur : {exc}",file=sys.stderr)
        return 2
