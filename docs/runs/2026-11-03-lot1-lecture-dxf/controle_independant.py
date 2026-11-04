import sys,os,json,math
from collections import Counter
sys.path.insert(0,'docs/study/03-brique-2-scripts')
import io; so=sys.stdout
import dxf_geom as G
D="../Exemple plans/DXF/2026.10.30_BON-A-RDC.dxf"; O=sys.argv[1]
m,b=G.load(D); fl=list(G.flatten(m,b))
Z=lambda p:all(-50<q[0]<200 and -50<q[1]<200 for q in p)
segs=[]
for lay,t,pts,cl,bl in fl:
    if lay=='BDA-Structure' and t in('LINE','LWPOLYLINE') and Z(pts):
        n=len(pts)
        for i in range(n-1+(1 if cl else 0)):
            a,c=pts[i],pts[(i+1)%n]; L=G.seglen(a,c)
            if L>=0.3: segs.append((a,c,L,bl))
print('segments indépendants',len(segs),'long',round(sum(s[2] for s in segs),1),'dont blocs',round(sum(s[2] for s in segs if s[3]),1))
h=Counter()
for i,(a,c,L,_) in enumerate(segs):
    ux,uy=(c[0]-a[0])/L,(c[1]-a[1])/L; best=None
    for j,(g,e,M,_2) in enumerate(segs):
        if i==j: continue
        vx,vy=(e[0]-g[0])/M,(e[1]-g[1])/M
        if abs(ux*vy-uy*vx)>0.02: continue
        d=abs((g[0]-a[0])*-uy+(g[1]-a[1])*ux)
        if d<0.015 or d>0.6: continue
        t0=(g[0]-a[0])*ux+(g[1]-a[1])*uy; t1=(e[0]-a[0])*ux+(e[1]-a[1])*uy
        ov=min(max(t0,t1),L)-max(min(t0,t1),0)
        if ov>0.3 and(best is None or d<best):best=d
    h[round(best*100) if best else -1]+=L
print('écart le plus proche, cm : longueur (m)',[(k,round(v,1)) for k,v in sorted(h.items(),key=lambda x:-x[1])[:16]])
r=json.load(open('sorties/lot1-rdc/fiche_brouillon.json',encoding='utf-8'))
xs=[p[0] for s in segs for p in s[:2]];ys=[p[1] for s in segs for p in s[:2]]
x0,x1,y0,y1=5,85,22,76;S=20;W=(x1-x0)*S;H=(y1-y0)*S
P=lambda p:f"{(p[0]-x0)*S:.1f},{(y1-p[1])*S:.1f}"
o=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{W:.0f}" height="{H:.0f}"><rect width="100%" height="100%" fill="white"/>']
for a,c,L,_ in segs:o.append(f'<line x1="{(a[0]-x0)*S:.1f}" y1="{(y1-a[1])*S:.1f}" x2="{(c[0]-x0)*S:.1f}" y2="{(y1-c[1])*S:.1f}" stroke="#999" stroke-width="1"/>')
col={'forte':'#0a0','faible':'#e60'}
for v in r['voiles']:
    (a,c)=v['axe'];w=max(2,v['epaisseur']*S)
    o.append(f'<line x1="{(a[0]-x0)*S:.1f}" y1="{(y1-a[1])*S:.1f}" x2="{(c[0]-x0)*S:.1f}" y2="{(y1-c[1])*S:.1f}" stroke="{col[v["confiance"]]}" stroke-width="{w:.1f}" opacity=".65"/>')
for j in r['joints']:
    p=j['position'];o.append(f'<circle cx="{(p[0]-x0)*S:.1f}" cy="{(y1-p[1])*S:.1f}" r="9" fill="none" stroke="#c0f" stroke-width="2"/>')
o.append('</svg>');open(O,'w',encoding='utf-8').write(''.join(o));print('taille',round(W),round(H))
