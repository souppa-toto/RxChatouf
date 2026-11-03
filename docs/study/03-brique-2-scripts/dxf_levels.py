"""Niveaux : contrôle sans appariement au plus proche, puis tableau par position."""
import sys, io, re, json
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
inv = json.load(open(sys.argv[1], encoding="utf-8"))
def clean(s):
    s = re.sub(r"\\[A-Za-z][^;\\]*;", "", s or "")
    return s.replace("\\P", " ").replace("{", "").replace("}", "").strip()
for r in inv:
    if "FAC" not in r["file"]:
        continue
    T = [(clean(t["s"]), float(t["x"]), float(t["y"])) for t in r["texts"] if t["x"] and t["y"]]
    rel = [(float(s.replace("+", "")), x, y) for s, x, y in T if re.fullmatch(r"[+-]\d+\.\d\d", s)]
    ngf = [(float(re.match(r"\d+\.\d+", s).group()), x, y) for s, x, y in T if re.fullmatch(r"\d+\.\d+\s*ngf", s, re.I)]
    # appariement par même hauteur de texte (la valeur NGF est écrite ~0,27 m sous la cote relative)
    print("\n" + r["file"][11:-4], f"| {len(rel)} cotes relatives, {len(ngf)} NGF")
    orphan_rel = [v for v, _, _ in rel if not any(abs(n - v - 49.75) < 0.006 for n, _, _ in ngf)]
    orphan_ngf = [n for n, _, _ in ngf if not any(abs(n - v - 49.75) < 0.006 for v, _, _ in rel)]
    print("  relatives sans NGF correspondant (réf. 49,75):", sorted(set(orphan_rel)))
    print("  NGF sans relative correspondante             :", sorted(set(orphan_ngf)))
    labs = [(s, x, y) for s, x, y in T if re.fullmatch(r"(?i)rdc|r\+\d", s)]
    for s, x, y in sorted(labs, key=lambda a: (a[1], a[2])):
        # cote la plus proche sous l'étiquette
        c = min(rel, key=lambda v: abs(v[1] - x) + abs(v[2] - y)) if rel else None
        print(f"  étiquette {s:4} x={x:6.2f} y={y:6.2f} -> cote voisine {c[0]:+.2f} (x={c[1]:.2f}, y={c[2]:.2f})" if c else f"  {s}")
    print("  toutes les cotes (val, x):", sorted({(v, round(x)) for v, x, y in rel}))
