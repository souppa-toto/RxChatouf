# Remplit une COPIE de la liste de vérification par contrôle géométrique, sans le code de l'outil.
# Ce n'est pas une vérification humaine : le contrôle lit le même DXF que l'outil.
# Usage, depuis la racine : python -X utf8 docs/runs/2026-11-03-lot1-lecture-dxf/controle_verdicts.py <liste.csv> <copie.csv>
import csv, math, os, re, sys, collections as C
sys.path.insert(0, 'docs/study/03-brique-2-scripts')
import dxf_geom as G

DXF = "../Exemple plans/DXF/2026.10.30_BON-A-RDC.dxf"
ENTREE, SORTIE = sys.argv[1], sys.argv[2]
PAS, TOL_FACE, TOL_ANGLE = .05, .01, math.radians(1)
EPAISSEURS = (.16, .18, .20)
TOL_EP, TOL_COPIE = .008, .012
COUVERTURE_MIN = .99
LONG_MIN = .30

modele, blocs = G.load(DXF)
segs = []
for calque, typ, pts, ferme, _ in G.flatten(modele, blocs):
    if calque == 'BDA-Structure' and typ in ('LINE', 'LWPOLYLINE') and all(-50 < p[0] < 200 and -50 < p[1] < 200 for p in pts):
        for i in range(len(pts) - 1 + (1 if ferme else 0)):
            a, b = pts[i], pts[(i + 1) % len(pts)]
            L = G.seglen(a, b)
            if L >= .001:
                u = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
                segs.append((a[:2], b[:2], L, u, math.atan2(u[1], u[0]) % math.pi))


def paralleles(ang):
    def ok(x):
        d = abs(x - ang)
        return min(d, math.pi - d) < TOL_ANGLE
    return [s for s in segs if ok(s[4])]


def distances(p, n, voisins):
    """Distances signées, au droit de p, vers les segments parallèles."""
    r = []
    for a, _, L, w, _ in voisins:
        t = (p[0] - a[0]) * w[0] + (p[1] - a[1]) * w[1]
        if -.001 <= t <= L + .001:
            q = (a[0] + w[0] * t, a[1] + w[1] * t)
            r.append((q[0] - p[0]) * n[0] + (q[1] - p[1]) * n[1])
    return r


def controle(x1, y1, x2, y2, e):
    L = math.hypot(x2 - x1, y2 - y1)
    u = ((x2 - x1) / L, (y2 - y1) / L)
    n = (-u[1], u[0])
    voisins = paralleles(math.atan2(u[1], u[0]) % math.pi)
    nb = max(2, int(L / PAS))
    faces = {1: 0, -1: 0}
    inter = 0
    for k in range(nb):
        t = (k + .5) * L / nb
        p = (x1 + u[0] * t, y1 + u[1] * t)
        ds = distances(p, n, voisins)
        for s in (1, -1):
            if any(abs(s * d - e / 2) <= TOL_FACE for d in ds):
                faces[s] += 1
        if any(abs(d) < e / 2 - TOL_COPIE for d in ds):
            inter += 1
    # Lignes de structure non parallèles qui traversent l'intérieur du voile.
    travers = 0
    for a, b, _, w, _ in segs:
        if abs(u[0] * w[1] - u[1] * w[0]) < .1:
            continue
        va = ((a[0] - x1) * u[0] + (a[1] - y1) * u[1], (a[0] - x1) * n[0] + (a[1] - y1) * n[1])
        vb = ((b[0] - x1) * u[0] + (b[1] - y1) * u[1], (b[0] - x1) * n[0] + (b[1] - y1) * n[1])
        if va[1] * vb[1] < 0 and abs(va[1]) > e / 2 + .002 and abs(vb[1]) > e / 2 + .002:
            tc = va[0] + (vb[0] - va[0]) * (-va[1]) / (vb[1] - va[1])
            if .05 < tc < L - .05:
                travers += 1
    return faces[1] / nb, faces[-1] / nb, inter / nb, travers


with open(ENTREE, encoding='utf-8-sig', newline='') as f:
    lignes = list(csv.reader(f, delimiter=';'))
ent, corps = lignes[0], lignes[1:]
col = {c: i for i, c in enumerate(ent)}
brut = open(DXF, encoding='utf-8', errors='replace').read()

stats = C.Counter()
voiles = []
for l in corps:
    if l[col['type']] != 'voile':
        continue
    x1, y1, x2, y2, e = (float(l[col[c]].replace(',', '.')) for c in ('x1', 'y1', 'x2', 'y2', 'epaisseur'))
    voiles.append((x1, y1, x2, y2, e))
    c1, c2, inter, travers = controle(x1, y1, x2, y2, e)
    ep_ok = any(abs(e - v) <= TOL_EP for v in EPAISSEURS)
    if max(c1, c2) < .5:
        verdict, motif = 'invente', f"faces absentes ({c1:.0%} et {c2:.0%})"
    elif min(c1, c2) < COUVERTURE_MIN or not ep_ok or inter > .01:
        verdict, motif = 'faux', f"faces {c1:.0%} et {c2:.0%}, face intermédiaire sur {inter:.0%}, épaisseur {e:.3f}"
    else:
        verdict, motif = 'exact', f"faces {c1:.0%} et {c2:.0%}"
    note = f"Contrôle géométrique Claude, non humain : {motif}."
    if travers:
        note += f" {travers} ligne(s) traversante(s), à regarder."
        stats['avec lignes traversantes'] += 1
    l[col['verdict']] = verdict
    l[col['remarque']] = note
    stats[verdict] += 1

# Voiles manquants : faces avec vis-à-vis direct admis, hors de tout voile retenu.
vus, restes = set(), []
for a, _, L, u, ang in segs:
    n = (-u[1], u[0])
    voisins = [s for s in paralleles(ang) if s[0] != a or s[2] != L]
    for k in range(int(L / PAS)):
        p = (a[0] + u[0] * (k + .5) * PAS, a[1] + u[1] * (k + .5) * PAS)
        cle = (round(p[0] / .03), round(p[1] / .03), round(ang * 20))
        if cle in vus:
            continue
        vus.add(cle)
        ds = distances(p, n, voisins)
        pos = sorted(d for d in ds if d > .012)
        neg = sorted(-d for d in ds if d < -.012)
        proches = pos[:1] + neg[:1]
        if not any(abs(d - v) <= TOL_EP for d in proches for v in EPAISSEURS):
            continue
        couvert = False
        for x1, y1, x2, y2, e in voiles:
            lv = math.hypot(x2 - x1, y2 - y1)
            w = ((x2 - x1) / lv, (y2 - y1) / lv)
            t = (p[0] - x1) * w[0] + (p[1] - y1) * w[1]
            if -.02 <= t <= lv + .02 and abs(abs((p[0] - x1) * -w[1] + (p[1] - y1) * w[0]) - e / 2) < .02:
                couvert = True
                break
        if not couvert:
            restes.append((p, u))

zones = []
for p, u in restes:
    proches = [z for z in zones if any(math.dist(p, q) < .25 for q, _ in z)]
    neuve = [(p, u)]
    for z in proches:
        neuve += z
        zones.remove(z)
    zones.append(neuve)

manquants = []
for z in zones:
    u = z[0][1]
    ts = [q[0] * u[0] + q[1] * u[1] for q, _ in z]
    L = max(ts) - min(ts)
    if L >= LONG_MIN:
        o = min(z, key=lambda r: r[0][0] * u[0] + r[0][1] * u[1])[0]
        fin = max(z, key=lambda r: r[0][0] * u[0] + r[0][1] * u[1])[0]
        manquants.append((L, o, fin))
manquants.sort(key=lambda m: (-round(m[0], 2), m[1]))
for i, (L, o, fin) in enumerate(manquants, 1):
    l = [''] * len(ent)
    l[col['type']], l[col['id']], l[col['verdict']] = 'voile', f'M{i:04d}', 'manquant'
    l[col['x1']], l[col['y1']], l[col['x2']], l[col['y2']] = (f'{v:.3f}' for v in (o[0], o[1], fin[0], fin[1]))
    l[col['longueur']] = f'{L:.2f}'
    l[col['remarque']] = "Contrôle géométrique Claude, non humain : face avec vis-à-vis de 16 à 20 cm hors de tout voile retenu. Compté par prudence ; mur double ou épais possible, à confirmer."
    corps.append(l)
    stats['manquant'] += 1

os.makedirs(os.path.dirname(SORTIE) or '.', exist_ok=True)
with open(SORTIE, 'w', encoding='utf-8-sig', newline='') as f:
    csv.writer(f, delimiter=';').writerows([ent] + corps)

print(dict(stats))
print('manquants (m)', [round(m[0], 2) for m in manquants])
for l in corps:
    if l[col['type']] == 'voile' and l[col['verdict']] in ('faux', 'invente'):
        print(l[col['id']], l[col['longueur']], l[col['verdict']], l[col['remarque']][:130])
