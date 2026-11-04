# Contrôle indépendant : échantillonne les faces (dédoublonnées) tous les 5 cm, sans utiliser le code de l'outil.
import sys,json,math,collections as C
sys.path.insert(0,'docs/study/03-brique-2-scripts')
import dxf_geom as G
D="../Exemple plans/DXF/2026.10.30_BON-A-RDC.dxf"; OUT=sys.argv[1]
m,b=G.load(D); fl=list(G.flatten(m,b))
Z=lambda p:all(-50<q[0]<200 and -50<q[1]<200 for q in p)
segs=[]
for lay,t,pts,cl,bl in fl:
    if lay=='BDA-Structure' and t in('LINE','LWPOLYLINE') and Z(pts):
        n=len(pts)
        for i in range(n-1+(1 if cl else 0)):
            a,c=pts[i],pts[(i+1)%n];L=G.seglen(a,c)
            if L>=0.05: segs.append((a[:2],c[:2],L))
r=json.load(open('sorties/lot1-rdc/fiche_brouillon.json',encoding='utf-8'));V=r['voiles']
TOL=math.radians(1.0)
info=[]
for a,c,L in segs:
    u=((c[0]-a[0])/L,(c[1]-a[1])/L);info.append((a,c,L,u,math.atan2(u[1],u[0])%math.pi))
def par(x,y):
    d=abs(x-y);return min(d,math.pi-d)<TOL
vus=set();total=0;cand=0;couv=0;res=[];cls=C.Counter();res_d=C.Counter()
for i,(a,c,L,u,ang) in enumerate(info):
    n=(-u[1],u[0]);k=0
    voisins=[s for s in info if s is not info[i] and par(ang,s[4])]
    while k*0.05<L:
        p=(a[0]+u[0]*(k+.5)*.05,a[1]+u[1]*(k+.5)*.05);k+=1
        cle=(round(p[0]/.03),round(p[1]/.03),round(ang*20))
        if cle in vus: continue
        vus.add(cle);total+=.05
        # distances signées vers les faces en vis-à-vis au droit de p
        ds=[]
        for g,e,M,w,_ in voisins:
            t=(p[0]-g[0])*w[0]+(p[1]-g[1])*w[1]
            if -0.001<=t<=M+.001:
                q=(g[0]+w[0]*t,g[1]+w[1]*t);d=(q[0]-p[0])*n[0]+(q[1]-p[1])*n[1]
                if .005<abs(d)<.6: ds.append(round(d,3))
        pos=sorted(d for d in ds if d>0);neg=sorted(-d for d in ds if d<0)
        pn=[pos[0]] if pos else [];nn=[neg[0]] if neg else []
        proches=pn+nn
        wall=[d for d in proches if .152<=d<=.168 or .172<=d<=.208]
        cls[min([round(d*100) for d in proches],default=-1)]+=.05
        if not wall: continue
        cand+=.05
        # p est-il sur une face d'un voile retenu ?
        ok=False
        for v in V:
            A,B=v['axe'];l=math.dist(A,B);w=((B[0]-A[0])/l,(B[1]-A[1])/l)
            t=(p[0]-A[0])*w[0]+(p[1]-A[1])*w[1]
            if -.02<=t<=l+.02 and abs(abs((p[0]-A[0])*-w[1]+(p[1]-A[1])*w[0])-v['epaisseur']/2)<.02: ok=True;break
        if ok: couv+=.05
        else: res.append(p);res_d[round(wall[0]*100)]+=.05
print('faces dédoublonnées, longueur',round(total,1))
print('faces ayant un vis-à-vis direct admis (16/20)',round(cand,1),'→ axes attendus ≈',round(cand/2,1))
print('dont sur un voile retenu',round(couv,1),' non couvertes',round(cand-couv,1))
print('rappel par faces',round(couv/cand,3))
print('écart des non couvertes',[(k,round(v,1)) for k,v in sorted(res_d.items())])
print('écart le plus proche, faces dédoublonnées',[(k,round(v,1)) for k,v in cls.most_common(12)])
# précision : l'intérieur du rectangle de chaque voile contient-il une autre face ?
x0,x1,y0,y1=5,85,22,76;S=20
o=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{(x1-x0)*S}" height="{(y1-y0)*S}"><rect width="100%" height="100%" fill="white"/>']
for a,c,L,u,_ in info:o.append(f'<line x1="{(a[0]-x0)*S:.1f}" y1="{(y1-a[1])*S:.1f}" x2="{(c[0]-x0)*S:.1f}" y2="{(y1-c[1])*S:.1f}" stroke="#aaa" stroke-width="1"/>')
for v in V:
    (a,c)=v['axe'];o.append(f'<line x1="{(a[0]-x0)*S:.1f}" y1="{(y1-a[1])*S:.1f}" x2="{(c[0]-x0)*S:.1f}" y2="{(y1-c[1])*S:.1f}" stroke="#5a5" stroke-width="4" opacity=".45"/>')
for p in res:o.append(f'<circle cx="{(p[0]-x0)*S:.1f}" cy="{(y1-p[1])*S:.1f}" r="2" fill="#e00"/>')
o.append('</svg>');open(OUT,'w',encoding='utf-8').write(''.join(o))
# ---- les manques sont-ils signalés ?
P=[d for d in r['doutes'] if d.get('portion')]
def near(p,d):
    a,b=d['portion'];v=(b[0]-a[0],b[1]-a[1]);l2=v[0]**2+v[1]**2
    if l2==0:return False
    t=max(0,min(1,((p[0]-a[0])*v[0]+(p[1]-a[1])*v[1])/l2));return math.dist(p,(a[0]+t*v[0],a[1]+t*v[1]))<.05
sig=C.Counter();
for p in res:
    ms={d['motif'][:35] for d in P if near(p,d)}
    sig[tuple(sorted(ms)) or ('AUCUN DOUTE',)]+=.05
print('manques (m de face) par doute correspondant');[print(' ',round(v,1),k) for k,v in sig.most_common()]
# regroupement des manques en zones
Zs=[]
for p in res:
    for z in Zs:
        if any(math.dist(p,q)<.2 for q in z[-20:]): z.append(p);break
    else: Zs.append([p])
Zs=sorted(Zs,key=len,reverse=True)
print('zones de manque',len(Zs),[round(len(z)*.05,1) for z in Zs][:25])
