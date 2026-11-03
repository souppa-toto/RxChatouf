"""Dernières mesures : coupe de la façade NE, composition du mur extérieur, couverture du classement."""
import sys, os, json, re, math
from collections import Counter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dxf_geom as G
DXF = sys.argv[1]; INV = sys.argv[2]
P = lambda n: os.path.join(DXF, f"2026.10.30_BON-A-{n}.dxf")
ZONE = lambda pts: all(-50 < p[0] < 200 and -50 < p[1] < 200 for p in pts)

print("=== A. Coupe dans FAC-NORD EST (calque BDA-Structure) ===")
m, b = G.load(P("FAC-NORD EST")); fl = list(G.flatten(m, b))
H, V = [], []
for lay, t, pts, cl, bl in fl:
    if lay != "BDA-Structure" or not ZONE(pts):
        continue
    for i in range(len(pts) - 1):
        a, c = pts[i], pts[i + 1]; l = G.seglen(a, c)
        if l < 0.05:
            continue
        if abs(a[1] - c[1]) < 0.005:
            H.append((round(a[1], 3), round(min(a[0], c[0]), 2), round(max(a[0], c[0]), 2)))
        elif abs(a[0] - c[0]) < 0.005:
            V.append((round(a[0], 3), round(min(a[1], c[1]), 2), round(max(a[1], c[1]), 2)))
print(" horizontales y (m) : longueur cumulée")
acc = Counter()
for y, x0, x1 in H:
    acc[y] += x1 - x0
for y in sorted(acc):
    print(f"   y={y:7.3f}  L={acc[y]:6.2f}")
ys = sorted(y for y in acc if acc[y] > 1.5)
print(" écarts entre horizontales longues (cm):", [round((ys[i + 1] - ys[i]) * 100) for i in range(len(ys) - 1)])
print(" verticales x :", sorted({v[0] for v in V})[:30])
vs = sorted({v[0] for v in V})
print(" écarts verticales (cm):", [round((vs[i + 1] - vs[i]) * 100, 1) for i in range(len(vs) - 1)])
inv = json.load(open(INV, encoding="utf-8"))
r = [x for x in inv if x["file"].endswith("FAC-NORD EST.dxf")][0]
print(" repères Y des cotes de la coupe (x≈17,6) :", [(t["s"][-6:], round(float(t["y"]), 2)) for t in r["texts"] if t["x"] and abs(float(t["x"]) - 17.58) < 0.1])

print("\n=== B. Composition du mur extérieur, coupe perpendiculaire en 5 points du RDC ===")
m, b = G.load(P("RDC")); fl = list(G.flatten(m, b))
LAY = {"BDA-Structure": "S", "BDA-Isolant": "I", "BDA-Cloison": "C", "BDA-cloisons": "C", "02 - cloisons": "C"}
segs = []
for lay, t, pts, cl, bl in fl:
    if lay in LAY and not bl and ZONE(pts):
        n = len(pts)
        for i in range(n - 1 + (1 if cl else 0)):
            a, c = pts[i], pts[(i + 1) % n]
            if G.seglen(a, c) > 0.2:
                segs.append((LAY[lay], a, c))


def ray(o, d, maxd=1.2):
    hits = []
    for k, a, c in segs:
        ex, ey = c[0] - a[0], c[1] - a[1]
        den = d[0] * ey - d[1] * ex
        if abs(den) < 1e-9:
            continue
        t = ((a[0] - o[0]) * ey - (a[1] - o[1]) * ex) / den
        u = ((a[0] - o[0]) * d[1] - (a[1] - o[1]) * d[0]) / den
        if 0 <= t <= maxd and 0 <= u <= 1:
            hits.append((round(t * 100, 1), k))
    return sorted(hits)


# rayons perpendiculaires au contour extérieur le plus long : pris sur le plus grand contour S
big = max((f for f in fl if f[0] == "BDA-Structure" and not f[4] and ZONE(f[2]) and len(f[2]) > 30),
          key=lambda f: max(p[0] for p in f[2]) - min(p[0] for p in f[2]))
pts = big[2]; xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
c = (sum(xs) / len(xs), sum(ys) / len(ys))
print(" contour témoin :", len(pts), "sommets")
done = 0
res = Counter()
for i in range(len(pts) - 1):
    a, e = pts[i], pts[i + 1]; l = G.seglen(a, e)
    if l < 3:
        continue
    mid = ((a[0] + e[0]) / 2 + 0.31 * (e[0] - a[0]) / l, (a[1] + e[1]) / 2 + 0.31 * (e[1] - a[1]) / l)
    n = (-(e[1] - a[1]) / l, (e[0] - a[0]) / l)
    for sgn in (1, -1):
        d = (n[0] * sgn, n[1] * sgn)
        o = (mid[0] - d[0] * 0.5, mid[1] - d[1] * 0.5)
        h = ray(o, d, 1.3)
        seq = "".join(x[1] for x in h)
        if seq.count("S") >= 3:
            gaps = [round(h[j + 1][0] - h[j][0]) for j in range(len(h) - 1)]
            res[(seq, tuple(gaps))] += 1
            break
for (seq, gaps), n in res.most_common(12):
    print(f"   {n:3} × séquence {seq:10} écarts cm {gaps}")

print("\n=== C. Couverture : segments libres de BDA-Structure > 1 m selon leur vis-à-vis ===")
S = [(a, c, G.seglen(a, c)) for k, a, c in segs if k == "S" and 1.0 < G.seglen(a, c) < 60]
cat = Counter(); tot = 0
for i, (a, e, l) in enumerate(S):
    ux, uy = (e[0] - a[0]) / l, (e[1] - a[1]) / l
    found = set()
    for j, (g, h_, m_) in enumerate(S):
        if i == j:
            continue
        vx, vy = (h_[0] - g[0]) / m_, (h_[1] - g[1]) / m_
        if abs(ux * vy - uy * vx) > 0.01:
            continue
        d = abs((g[0] - a[0]) * -uy + (g[1] - a[1]) * ux)
        t0 = (g[0] - a[0]) * ux + (g[1] - a[1]) * uy
        t1 = (h_[0] - a[0]) * ux + (h_[1] - a[1]) * uy
        if min(max(t0, t1), l) - max(min(t0, t1), 0) > 0.5 * l:
            for lab, v in (("20", 0.20), ("3", 0.03), ("11", 0.11)):
                if abs(d - v) < 0.012:
                    found.add(lab)
    k = "+".join(sorted(found)) if found else "aucun"
    cat[k] += l; tot += l
print(" longueur totale", round(tot, 1), "m")
for k, v in cat.most_common():
    print(f"   vis-à-vis {k:10}: {v:7.1f} m  ({100 * v / tot:.0f} %)")

print("\n=== D. Divers ===")
rdc = [x for x in inv if x["file"].endswith("RDC.dxf")][0]
print(" textes de surface illisibles (####) :", sum("#" in (t["s"] or "") for t in rdc["texts"]), "/", len(rdc["texts"]))
print(" INSUNITS par fichier :", {x["file"][14:-4]: x["header"].get("$INSUNITS", ["?"])[0].strip() for x in inv})
