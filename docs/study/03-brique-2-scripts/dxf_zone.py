"""Plan du RDC annoté : logements et zone supposée à -0,65. Lecture seule du DXF, écrit un SVG."""
import sys, os, json, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dxf_geom as G

DXF, INV, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
m, b = G.load(os.path.join(DXF, "2026.10.30_BON-A-RDC.dxf"))
fl = list(G.flatten(m, b))
box = [5, 22, 85, 82]; S = 30
W, H = (box[2] - box[0]) * S, (box[3] - box[1]) * S
X = lambda x: (x - box[0]) * S
Y = lambda y: (box[3] - y) * S
C = {"BDA-Structure": "#d00000", "BDA-Cloison": "#2060d0", "BDA-cloisons": "#2060d0", "02 - cloisons": "#2060d0"}
o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}"><rect width="100%" height="100%" fill="white"/>']
o.append(f'<circle cx="{X(15.3):.0f}" cy="{Y(67.9):.0f}" r="{7.2 * S:.0f}" fill="#ffe08a" fill-opacity="0.55" stroke="#d99a22" stroke-width="4"/>')
for lay, t, pts, cl, bl in fl:
    if lay not in C or not all(0 < p[0] < 100 and 15 < p[1] < 85 for p in pts):
        continue
    d = " ".join(f"{X(p[0]):.1f},{Y(p[1]):.1f}" for p in pts)
    o.append(f'<{"polygon" if cl else "polyline"} points="{d}" fill="none" stroke="{C[lay]}" stroke-width="1.2"/>')
inv = json.load(open(INV, encoding="utf-8"))
labels = {"A007": (15.3, 67.9)}
for t in [x for x in inv if x["file"].endswith("RDC.dxf")][0]["texts"]:
    k = re.search(r"A0\d\d", t["s"] or "")
    if k and t["layer"] == "Etiquette surface logement":
        labels[k.group()] = (float(t["x"]), float(t["y"]))
for k, (x, y) in sorted(labels.items()):
    o.append(f'<text x="{X(x):.0f}" y="{Y(y):.0f}" font-family="Segoe UI,Arial" font-size="30" font-weight="700" text-anchor="middle" fill="#111" stroke="white" stroke-width="5" paint-order="stroke">{k}</text>')
o.append("</svg>")
open(OUT, "w", encoding="utf-8").write("\n".join(o))
