"""Recalage strict façade/plan : angles des ailes, largeurs égales, appariement un pour un. Lecture seule."""
import sys, os, re, json, math
from collections import Counter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dxf_geom as G

DXF, INV = sys.argv[1], sys.argv[2]
PLAN = os.path.join(DXF, "2026.10.30_BON-A-RDC.dxf")
TOL, WTOL = 0.20, 0.20
SERIE = {-0.65, 3.40, 6.00, 6.30}
WINGS = [25, 36, 115, 126]


def clean(s):
    s = re.sub(r"\\[A-Za-z][^;\\]*;", "", s or "")
    return s.replace("\\P", " ").replace("{", "").replace("}", "").strip()


def openings(path):
    model, blocks = G.load(path)
    res = []
    for e in model:
        if e["t"] != "INSERT" or e.get(8) not in ("BDA-Men Ext", "03-1 men.ext"):
            continue
        pts = [p for lay, t, ps, cl, bl in G.flatten([e], blocks) if t != "ARC" for p in ps]
        if pts:
            res.append({"name": e.get(2), "pts": pts})
    return res


plan = [o for o in openings(PLAN) if all(-50 < p[0] < 200 and -50 < p[1] < 200 for p in o["pts"])]
for o in plan:
    o["c"] = (sum(p[0] for p in o["pts"]) / len(o["pts"]), sum(p[1] for p in o["pts"]) / len(o["pts"]))
print("Largeurs du plan selon les noms :", Counter(o["name"] for o in plan).most_common(8))

inv = json.load(open(INV, encoding="utf-8"))
logs = {}
for t in [x for x in inv if x["file"].endswith("RDC.dxf")][0]["texts"]:
    m = re.search(r"A0\d\d", clean(t["s"]))
    if m and t["layer"] == "Etiquette surface logement":
        logs[m.group()] = (float(t["x"]), float(t["y"]))

# bloc Duplex
model, blocks = G.load(PLAN)
for e in model:
    if e["t"] == "INSERT" and e.get(2) == "Duplex rdc":
        print("\nBloc Duplex rdc inséré en", round(e.get(10, 0), 1), round(e.get(20, 0), 1), "échelle", e.get(41), "rotation", e.get(50))
        pts = [p for f in G.flatten([e], blocks) for p in f[2]]
        inz = [p for p in pts if -50 < p[0] < 200 and -50 < p[1] < 200]
        print("  emprise :", [round(v, 1) for v in (min(p[0] for p in inz), min(p[1] for p in inz), max(p[0] for p in inz), max(p[1] for p in inz))], "points", len(inz), "/", len(pts))
        print("  calques :", Counter(f[0] for f in G.flatten([e], blocks)).most_common(6))
_, sub = blocks["Duplex rdc"]
print("  textes du bloc :", [clean(s.get(1, ""))[:30] for s in sub if s["t"] in ("MTEXT", "TEXT")][:20])

for r in inv:
    if "FAC" not in r["file"]:
        continue
    name = r["file"][11:-4]
    fac = openings(os.path.join(DXF, r["file"]))
    T = [(clean(t["s"]), float(t["x"]), float(t["y"])) for t in r["texts"] if t["x"] and t["y"]]
    rel = [(float(s.replace("+", "")), x, y) for s, x, y in T if re.fullmatch(r"[+-]\d+\.\d\d", s)]
    base = [v for v in rel if v[0] in (-0.95, -0.35)]
    if not base or not fac:
        continue
    y0 = min(v[2] for v in base)
    low = []
    for o in fac:
        xs = [p[0] for p in o["pts"]]; ys = [p[1] for p in o["pts"]]
        if min(ys) < y0 + 2.2:
            low.append({"cx": (min(xs) + max(xs)) / 2, "w": max(xs) - min(xs), "name": o["name"]})
    scored = []
    for wing in WINGS:
        for sign in (0, 180):
            for da in (x / 2 for x in range(-6, 7)):
                a = math.radians(wing + sign + da)
                u = (math.cos(a), math.sin(a))
                P = []
                for o in plan:
                    pr = [p[0] * u[0] + p[1] * u[1] for p in o["pts"]]
                    P.append(((min(pr) + max(pr)) / 2, max(pr) - min(pr), o))
                votes = Counter()
                for f in low:
                    for q, w, _ in P:
                        if abs(f["w"] - w) < WTOL:
                            votes[round((f["cx"] - q) / 0.1)] += 1
                for off10, _ in votes.most_common(5):
                    off = off10 * 0.1
                    used = set(); pairs = []
                    for f in sorted(low, key=lambda z: z["cx"]):
                        c = [(abs(f["cx"] - q - off), i) for i, (q, w, _) in enumerate(P)
                             if i not in used and abs(f["w"] - w) < WTOL and abs(f["cx"] - q - off) < TOL]
                        if c:
                            i = min(c)[1]; used.add(i); pairs.append((f["cx"], P[i][2]["c"]))
                    scored.append((len(pairs), wing, sign, da, round(off, 1), pairs))
    scored.sort(key=lambda s: -s[0])
    top = scored[0]
    alt = next((s for s in scored if (s[1], s[2]) != (top[1], top[2])), None)
    print(f"\n{name} : {len(low)} ouvertures basses | meilleur {top[0]}/{len(low)} aile {top[1]}°+{top[2]} (écart {top[3]}°) | autre aile : {alt[0] if alt else 0} (aile {alt[1]}°+{alt[2]})" if alt else name)
    for v, x, y in [q for q in rel if q[0] in SERIE]:
        if not top[5]:
            continue
        fx, pc = min(top[5], key=lambda p: abs(p[0] - x))
        dist = abs(fx - x)
        near = sorted((math.hypot(l[0] - pc[0], l[1] - pc[1]), k) for k, l in logs.items())[:2]
        print(f"   {v:+.2f} x={x:5.1f} -> ouverture appariée à {dist:.1f} m, plan ({pc[0]:.1f},{pc[1]:.1f}), logements : {[(k, round(d, 1)) for d, k in near]}")
