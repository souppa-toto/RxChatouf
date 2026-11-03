"""Contrôles ciblés, lecture seule : niveaux, épaisseurs, parasites, superposition, hachures, rendus zoomés."""
import sys, io, os, re, json, math, glob
from collections import Counter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dxf_geom as G
DXF = sys.argv[1]; OUT = sys.argv[2]; INV = sys.argv[3]
L = lambda n: os.path.join(DXF, f"2026.10.30_BON-A-{n}.dxf")
ZONE = lambda pts: all(-50 < p[0] < 200 and -50 < p[1] < 200 for p in pts)


def clean(s):
    s = re.sub(r"\\[A-Za-z][^;\\]*;", "", s or "")
    return s.replace("\\P", " ").replace("{", "").replace("}", "").strip()


print("=== 1. NIVEAUX DANS LES FAÇADES ===")
inv = json.load(open(INV, encoding="utf-8"))
for r in inv:
    if "FAC" not in r["file"]:
        continue
    T = []
    for t in r["texts"]:
        try:
            T.append((clean(t["s"]), float(t["x"]), float(t["y"])))
        except (TypeError, ValueError):
            pass
    rel = [(float(s.replace("+", "")), x, y) for s, x, y in T if re.fullmatch(r"[+-]\d+\.\d\d", s)]
    ngf = [(float(re.match(r"\d+\.\d+", s).group()), x, y) for s, x, y in T if re.fullmatch(r"\d+\.\d+\s*ngf", s, re.I)]
    pairs, bad = [], []
    for v, x, y in rel:
        if not ngf:
            continue
        n = min(ngf, key=lambda g: math.hypot(g[1] - x, g[2] - y))
        pairs.append((v, n[0]))
        if abs(n[0] - v - 49.75) > 0.005:
            bad.append((v, n[0]))
    lab = [(s, round(y, 2)) for s, x, y in T if re.fullmatch(r"(?i)rdc|r\+\d|sous-sol", s)]
    tn = [s for s, x, y in T if re.search(r"(?i)niveau", s)]
    print(r["file"][11:], "\n  cotes:", sorted(set(pairs)), "\n  écart NGF-rel≠49,75:", bad, "\n  étiquettes:", lab, "\n  repères:", tn)

print("\n=== 2. CHARGEMENT RDC ===")
model, blocks = G.load(L("RDC"))
flat = list(G.flatten(model, blocks))

print("\n=== 3. BDA-Structure : éléments longs ou hors zone ===")
for lay, t, pts, cl, bl in flat:
    if lay != "BDA-Structure":
        continue
    tot = sum(G.seglen(pts[i], pts[i + 1]) for i in range(len(pts) - 1))
    if tot > 60 or not ZONE(pts):
        print(f"  {t} bloc={bl} long={tot:.1f} début=({pts[0][0]:.1f},{pts[0][1]:.1f}) fin=({pts[-1][0]:.1f},{pts[-1][1]:.1f})")


def segments(layer_set, flat, minlen=0.3, only_free=True, maxlen=60):
    out = []
    for lay, t, pts, cl, bl in flat:
        if lay not in layer_set or not ZONE(pts):
            continue
        if only_free and bl:
            continue
        n = len(pts)
        for i in range(n - 1 + (1 if cl else 0)):
            a, b = pts[i], pts[(i + 1) % n]
            l = G.seglen(a, b)
            if minlen < l < maxlen:
                out.append((a, b, l))
    return out


print("\n=== 4. ÉPAISSEURS (hors blocs, segments > 1 m), toutes distances de parallèles < 60 cm ===")
segs = segments({"BDA-Structure"}, flat, 1.0)
print("  segments:", len(segs), "longueur:", round(sum(s[2] for s in segs), 1))
hist = Counter()
for i, (a, b, l) in enumerate(segs):
    ux, uy = (b[0] - a[0]) / l, (b[1] - a[1]) / l
    for j, (c, d, m) in enumerate(segs):
        if i == j:
            continue
        vx, vy = (d[0] - c[0]) / m, (d[1] - c[1]) / m
        if abs(ux * vy - uy * vx) > 0.01:
            continue
        dist = abs((c[0] - a[0]) * -uy + (c[1] - a[1]) * ux)
        if not 0.015 < dist < 0.6:
            continue
        t0 = (c[0] - a[0]) * ux + (c[1] - a[1]) * uy
        t1 = (d[0] - a[0]) * ux + (d[1] - a[1]) * uy
        ov = min(max(t0, t1), l) - max(min(t0, t1), 0)
        if ov > 0.5:
            hist[round(dist * 100)] += ov
print("  distance cm : longueur en vis-à-vis (m)")
print("  ", [(k, round(v, 1)) for k, v in sorted(hist.items(), key=lambda x: -x[1])[:14]])

print("\n=== 5. PETITS CONTOURS FERMÉS SUR CALQUES STRUCTURE (poteaux ?) ===")
for name in ("RDC", "R+1", "R+2"):
    m, b = G.load(L(name)); fl = list(G.flatten(m, b))
    found = []
    for lay, t, pts, cl, bl in fl:
        if "tructure" not in lay or not ZONE(pts):
            continue
        p = pts[:-1] if len(pts) > 1 and G.seglen(pts[0], pts[-1]) < 1e-3 else pts
        if (cl or len(pts) != len(p)) and 3 <= len(p) <= 12:
            xs = [q[0] for q in p]; ys = [q[1] for q in p]
            if max(xs) - min(xs) < 1.5 and max(ys) - min(ys) < 1.5:
                found.append((bl, len(p), round(min(xs), 1), round(min(ys), 1)))
    print(" ", name, "petits contours fermés:", len(found), Counter(f[0] for f in found).most_common(6))
    print("    calques:", Counter(f[0] for f in fl if "truct" in f[0].lower() or "pot" in f[0].lower() or "pout" in f[0].lower()).most_common())

print("\n=== 6. SUPERPOSITION DE LA STRUCTURE RDC SUR LES ÉTAGES ===")
base = segments({"BDA-Structure"}, flat, 1.0)
for name in ("R+1", "R+2"):
    m, b = G.load(L(name)); fl = list(G.flatten(m, b))
    other = segments({"BDA-Structure"}, fl, 0.3)
    hit = 0.0; tot = 0.0
    for a, b_, l in base:
        tot += l
        ux, uy = (b_[0] - a[0]) / l, (b_[1] - a[1]) / l
        best = 0.0
        for c, d, n in other:
            vx, vy = (d[0] - c[0]) / n, (d[1] - c[1]) / n
            if abs(ux * vy - uy * vx) > 0.01:
                continue
            if abs((c[0] - a[0]) * -uy + (c[1] - a[1]) * ux) > 0.02:
                continue
            t0 = (c[0] - a[0]) * ux + (c[1] - a[1]) * uy
            t1 = (d[0] - a[0]) * ux + (d[1] - a[1]) * uy
            best += max(0, min(max(t0, t1), l) - max(min(t0, t1), 0))
        hit += min(best, l)
    print(f"  RDC → {name} : {100 * hit / tot:.0f} % de la longueur retrouvée à ±2 cm ({len(other)} segments)")


def render(fl, box, name, colors, S, faint=True):
    W = (box[2] - box[0]) * S; H = (box[3] - box[1]) * S
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W:.0f}" height="{H:.0f}" viewBox="0 0 {W:.0f} {H:.0f}"><rect width="100%" height="100%" fill="white"/>']
    for lay, t, pts, cl, bl in fl:
        if not ZONE(pts):
            continue
        col = colors.get(lay)
        if col is None:
            if not faint:
                continue
            col = "#cfcfcf"
        d = " ".join(f"{(p[0] - box[0]) * S:.1f},{(box[3] - p[1]) * S:.1f}" for p in pts)
        o.append(f'<{"polygon" if cl else "polyline"} points="{d}" fill="none" stroke="{col}" stroke-width="1.3"/>')
    o.append("</svg>")
    open(os.path.join(OUT, name), "w", encoding="utf-8").write("\n".join(o))
    return round(W), round(H)


C = {"BDA-Structure": "#d00000", "BDA-Cloison": "#2060d0", "BDA-cloisons": "#2060d0", "02 - cloisons": "#2060d0",
     "01-1 structure vue": "#00a000", "BDA-Isolant": "#e08000", "BDA-Men Ext": "#a000a0"}
print("\n=== 7. RENDUS ===")
print(" complet", render(flat, [5, 22, 85, 82], "rdc_complet.svg", C, 30, faint=False))
print(" zoom", render(flat, [62, 42, 72, 49], "rdc_zoom.svg", C, 250))
m, b = G.load(L("FAC-NORD EST")); fl = list(G.flatten(m, b))
C2 = {"BDA-Structure": "#d00000", "01-1 structure": "#d00000", "08-COUPE": "#00a000", "0": "#555555", "BDA-Isolant": "#e08000"}
print(" façade", render(fl, [0, 0, 70, 22], "fac_ne.svg", C2, 40))
