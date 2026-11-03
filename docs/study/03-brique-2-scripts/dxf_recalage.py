"""Recale chaque façade sur le plan du RDC par ses menuiseries, puis situe les cotes -0,65 etc. Lecture seule."""
import sys, os, re, json, math, glob
from collections import Counter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dxf_geom as G

DXF, INV, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
PLAN = os.path.join(DXF, "2026.10.30_BON-A-RDC.dxf")
TOL = 0.20
SERIE = {-0.65, 3.40, 6.00, 6.30}


def openings(path, layers=("BDA-Men Ext", "03-1 men.ext")):
    model, blocks = G.load(path)
    res = []
    for e in model:
        if e["t"] != "INSERT" or e.get(8) not in layers:
            continue
        pts = [p for lay, t, ps, cl, bl in G.flatten([e], blocks) if t != "ARC" for p in ps]
        if not pts:
            continue
        xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
        res.append({"name": e.get(2), "cx": (min(xs) + max(xs)) / 2, "cy": (min(ys) + max(ys)) / 2,
                    "x0": min(xs), "x1": max(xs), "y0": min(ys), "y1": max(ys)})
    return res


def clean(s):
    s = re.sub(r"\\[A-Za-z][^;\\]*;", "", s or "")
    return s.replace("\\P", " ").replace("{", "").replace("}", "").strip()


plan = [o for o in openings(PLAN) if -50 < o["cx"] < 200 and -50 < o["cy"] < 200]
print("Ouvertures du plan RDC :", len(plan))
inv = json.load(open(INV, encoding="utf-8"))
rdc_txt = [x for x in inv if x["file"].endswith("RDC.dxf")][0]["texts"]
logs = []
for t in rdc_txt:
    s = clean(t["s"])
    m = re.search(r"A0\d\d", s)
    if m and t["layer"] == "Etiquette surface logement":
        logs.append((m.group(), float(t["x"]), float(t["y"])))
print("Étiquettes de logement :", sorted(l[0] for l in logs))

results = {}
for r in inv:
    if "FAC" not in r["file"]:
        continue
    name = r["file"][11:-4]
    fac = openings(os.path.join(DXF, r["file"]))
    T = [(clean(t["s"]), float(t["x"]), float(t["y"])) for t in r["texts"] if t["x"] and t["y"]]
    rdc_labels = [c for c in T if c[0].lower() == "rdc"]
    # bande d'altitude du RDC : d'après la cote -0,95 ou -0,35 la plus proche d'une étiquette Rdc
    rel = [(float(s.replace("+", "")), x, y) for s, x, y in T if re.fullmatch(r"[+-]\d+\.\d\d", s)]
    base = [v for v in rel if v[0] in (-0.95, -0.35)]
    if not base or not fac:
        print(name, ": pas de base ou pas de menuiseries", len(fac))
        continue
    y0 = min(v[2] for v in base)
    low = [o for o in fac if o["y0"] < y0 + 2.2]
    best = []
    for deg10 in range(0, 3600, 5):
        a = math.radians(deg10 / 10)
        u = (math.cos(a), math.sin(a))
        proj = [p["cx"] * u[0] + p["cy"] * u[1] for p in plan]
        votes = Counter()
        for f in low:
            for q in proj:
                votes[round((f["cx"] - q) / 0.1)] += 1
        for off10, _ in votes.most_common(4):
            off = off10 * 0.1
            n = sum(any(abs(f["cx"] - (q + off)) < TOL for q in proj) for f in low)
            best.append((n, deg10 / 10, round(off, 2)))
    best.sort(reverse=True)
    n, ang, off = best[0]
    others = [b for b in best if min(abs(b[1] - ang), 360 - abs(b[1] - ang)) > 8]
    print(f"\n{name} : {len(fac)} menuiseries, dont {len(low)} basses")
    print(f"  meilleur recalage : {n}/{len(low)} à angle {ang}° décalage {off} ; meilleur autre angle : {others[0] if others else None}")
    a = math.radians(ang); u = (math.cos(a), math.sin(a))
    serie = [(v, x, y) for v, x, y in rel if v in SERIE]
    print("  cotes de la série :", [(v, round(x, 1)) for v, x, y in serie])
    results[name] = {"n": n, "total": len(low), "angle": ang, "off": off, "serie": serie,
                     "second": others[0] if others else None}
    for v, x, y in serie:
        # logements dont la projection tombe à moins de 3 m de la cote
        near = sorted(((abs(l[1] * u[0] + l[2] * u[1] + off - x), l[0]) for l in logs))[:4]
        print(f"   {v:+.2f} à x={x:.1f} -> logements les plus proches en projection : {[(k, round(d, 1)) for d, k in near]}")

json.dump(results, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
