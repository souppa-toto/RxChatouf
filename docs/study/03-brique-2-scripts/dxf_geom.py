"""Géométrie DXF en lecture seule : aplatit les blocs, mesure la structure, produit un SVG par calque."""
import sys, io, re, math, json, os
from collections import Counter, defaultdict
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")


def read_pairs(path):
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        while True:
            c = f.readline()
            v = f.readline()
            if not v:
                return
            try:
                yield int(c.strip()), v.strip()
            except ValueError:
                continue


def load(path):
    """Retourne (entités espace objet, blocs{nom:(base, entités)})."""
    section = None; expect = False
    blocks = {}; model = []; cur = None; bname = None; bbase = (0, 0); blist = None
    def close(e):
        nonlocal bname, bbase, blist
        if e is None: return
        t = e["t"]
        if section == "BLOCKS":
            if t == "BLOCK":
                bname = e.get(2, "?"); bbase = (e.get(10, 0.0), e.get(20, 0.0)); blist = []
                blocks[bname] = (bbase, blist)
            elif t == "ENDBLK":
                bname = None; blist = None
            elif blist is not None:
                blist.append(e)
        elif section == "ENTITIES":
            if e.get(67) != 1:
                model.append(e)
    for c, v in read_pairs(path):
        if c == 0:
            close(cur); cur = None
            if v == "SECTION": expect = True
            elif v == "ENDSEC": section = None
            elif v == "EOF": break
            elif section in ("BLOCKS", "ENTITIES"):
                cur = {"t": v, "pts": [], "bulges": []}
            continue
        if expect and c == 2:
            section = v; expect = False; continue
        if cur is None: continue
        t = cur["t"]
        if t == "LWPOLYLINE":
            if c == 10: cur["pts"].append([float(v), 0.0]); cur["bulges"].append(0.0)
            elif c == 20 and cur["pts"]: cur["pts"][-1][1] = float(v)
            elif c == 42 and cur["bulges"]: cur["bulges"][-1] = float(v)
            elif c == 70: cur["closed"] = int(v) & 1
            elif c == 8: cur[8] = v
            elif c == 67: cur[67] = int(v)
            elif c == 38: cur["elev"] = float(v)
        elif t == "HATCH":
            if c == 8: cur[8] = v
            elif c == 2 and 2 not in cur: cur[2] = v
            elif c == 67: cur[67] = int(v)
        else:
            if c in (10, 20, 30, 11, 21, 31, 40, 41, 42, 50, 51):
                if c not in cur:
                    try: cur[c] = float(v)
                    except ValueError: pass
            elif c == 67: cur[67] = int(v)
            elif c in (1, 2, 6, 8) and c not in cur: cur[c] = v
    return model, blocks


def xf(p, ins):
    (bx, by), ix, iy, sx, sy, rot = ins
    x = (p[0] - bx) * sx; y = (p[1] - by) * sy
    c, s = math.cos(rot), math.sin(rot)
    return (ix + x * c - y * s, iy + x * s + y * c)


def compose(outer, inner):
    def f(p):
        return outer(xf(p, inner))
    return f


def flatten(ents, blocks, T=lambda p: p, depth=0, parent_layer=None, inblock=None):
    """Émet (calque, type, points, fermé, bloc) après transformation."""
    for e in ents:
        t = e["t"]; lay = e.get(8, "0")
        if lay == "0" and parent_layer: lay = parent_layer
        if t == "LINE":
            yield lay, t, [T((e.get(10, 0), e.get(20, 0))), T((e.get(11, 0), e.get(21, 0)))], False, inblock
        elif t == "LWPOLYLINE":
            yield lay, t, [T(tuple(p)) for p in e["pts"]], bool(e.get("closed")), inblock
        elif t == "CIRCLE":
            r = e.get(40, 0); cx, cy = e.get(10, 0), e.get(20, 0)
            yield lay, t, [T((cx + r * math.cos(a * math.pi / 12), cy + r * math.sin(a * math.pi / 12))) for a in range(24)], True, inblock
        elif t == "ARC":
            r = e.get(40, 0); cx, cy = e.get(10, 0), e.get(20, 0)
            a0 = e.get(50, 0); a1 = e.get(51, 0)
            if a1 < a0: a1 += 360
            n = max(2, int((a1 - a0) / 15) + 1)
            yield lay, t, [T((cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / n)))) for i in range(n + 1)], False, inblock
        elif t == "INSERT" and depth < 8:
            name = e.get(2, "?")
            if name in blocks:
                base, sub = blocks[name]
                ins = (base, e.get(10, 0), e.get(20, 0), e.get(41, 1.0), e.get(42, 1.0), math.radians(e.get(50, 0)))
                yield from flatten(sub, blocks, compose(T, ins), depth + 1, lay, inblock or name)


def seglen(a, b): return math.hypot(b[0] - a[0], b[1] - a[1])


def analyse(path, outdir):
    model, blocks = load(path)
    flat = list(flatten(model, blocks))
    # zone principale : médiane robuste
    inside = [p for f in flat for p in f[2] if -50 < p[0] < 200 and -50 < p[1] < 200]
    far = [f for f in flat if not all(-50 < p[0] < 200 and -50 < p[1] < 200 for p in f[2])]
    print("Entités aplaties :", len(flat), " hors zone [-50;200] :", len(far))
    print("  calques hors zone :", Counter(f[0] for f in far).most_common(8))
    print("  blocs hors zone   :", Counter(f[4] for f in far).most_common(8))
    print("\nCalques après aplatissement :")
    for k, v in Counter(f[0] for f in flat).most_common():
        print(f"  {v:6} {k}")

    st = [f for f in flat if f[0] == "BDA-Structure" and f not in far]
    print("\n== BDA-Structure ==", len(st), "dont dans bloc :", Counter(f[4] for f in st).most_common(5))
    polys = [f for f in st if f[1] == "LWPOLYLINE"]
    closed = [f for f in polys if f[3]]
    print(" polylignes :", len(polys), "fermées :", len(closed), " sommets :", Counter(len(f[2]) for f in polys).most_common(10))
    # rectangles fermés : candidats poteaux / voiles
    rects = []
    for f in polys:
        pts = f[2]
        if len(pts) >= 2 and seglen(pts[0], pts[-1]) < 1e-3: pts = pts[:-1]
        if len(pts) == 4:
            a = seglen(pts[0], pts[1]); b = seglen(pts[1], pts[2])
            c = seglen(pts[2], pts[3]); d = seglen(pts[3], pts[0])
            if abs(a - c) < 0.02 and abs(b - d) < 0.02:
                rects.append((min(a, b), max(a, b), pts, f[3]))
    print(" quadrilatères type rectangle :", len(rects))
    print("  petite dimension (cm) :", Counter(round(r[0] * 100) for r in rects).most_common(15))
    small = [r for r in rects if r[1] < 1.2]
    print("  candidats poteaux (grande dim < 1,20 m) :", len(small), Counter((round(r[0]*100), round(r[1]*100)) for r in small).most_common(15))
    # orientations
    ang = Counter(); tot = 0.0
    for f in st:
        p = f[2]
        for i in range(len(p) - 1 + (1 if f[3] else 0)):
            a, b = p[i], p[(i + 1) % len(p)]
            L = seglen(a, b)
            if L > 0.3:
                ang[round(math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])) % 180)] += L; tot += L
    print(" orientations (° : % de longueur) :", [(k, round(100 * v / tot, 1)) for k, v in ang.most_common(12)], "longueur tot", round(tot, 1))
    # épaisseur : distance entre segments parallèles proches
    segs = []
    for f in st:
        p = f[2]
        for i in range(len(p) - 1 + (1 if f[3] else 0)):
            a, b = p[i], p[(i + 1) % len(p)]
            L = seglen(a, b)
            if L > 0.5: segs.append((a, b, L))
    thick = Counter()
    for i, (a, b, L) in enumerate(segs):
        ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
        best = None
        for j, (c, d, M) in enumerate(segs):
            if i == j: continue
            vx, vy = (d[0] - c[0]) / M, (d[1] - c[1]) / M
            if abs(ux * vy - uy * vx) > 0.02: continue
            dist = abs((c[0] - a[0]) * -uy + (c[1] - a[1]) * ux)
            if dist < 0.03 or dist > 0.8: continue
            t0 = (c[0] - a[0]) * ux + (c[1] - a[1]) * uy
            t1 = (d[0] - a[0]) * ux + (d[1] - a[1]) * uy
            ov = min(max(t0, t1), L) - max(min(t0, t1), 0)
            if ov > 0.3 and (best is None or dist < best): best = dist
        if best: thick[round(best * 100)] += L
    t = sum(thick.values())
    print(" épaisseur la plus proche (cm : % longueur) :", [(k, round(100 * v / t, 1)) for k, v in thick.most_common(12)])

    # SVG
    box = [10, 25, 80, 72]
    colors = {"BDA-Structure": "#d00000", "BDA-Cloison": "#2060d0", "BDA-cloisons": "#2060d0", "02 - cloisons": "#2060d0",
              "01-1 structure vue": "#00a000", "BDA-Isolant": "#e08000", "0-15 métal vu": "#a000a0"}
    S = 40; W = (box[2] - box[0]) * S; H = (box[3] - box[1]) * S
    def svg(only, name, faint=True):
        out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}"><rect width="100%" height="100%" fill="white"/>']
        for lay, t, pts, cl, bl in flat:
            if not all(-50 < p[0] < 200 and -50 < p[1] < 200 for p in pts): continue
            if only and lay not in only:
                if not faint: continue
                col = "#d8d8d8"; w = 0.5
            else:
                col = colors.get(lay, "#808080"); w = 1.2
            d = " ".join(f"{(p[0]-box[0])*S:.1f},{(box[3]-p[1])*S:.1f}" for p in pts)
            tag = "polygon" if cl else "polyline"
            out.append(f'<{tag} points="{d}" fill="none" stroke="{col}" stroke-width="{w}"/>')
        out.append("</svg>")
        with open(os.path.join(outdir, name), "w", encoding="utf-8") as f:
            f.write("\n".join(out))
    svg({"BDA-Structure", "01-1 structure vue"}, "rdc_structure.svg")
    svg(set(colors), "rdc_calques.svg", faint=False)
    return flat


if __name__ == "__main__":
    analyse(sys.argv[1], sys.argv[2])
