"""Détail d'un fichier de l'inventaire : calques, blocs, textes."""
import sys, json, re, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
res = json.load(open(sys.argv[1], encoding="utf-8"))
needle = sys.argv[2]
for r in res:
    if needle not in r["file"]:
        continue
    print("#", r["file"])
    print("\n## Calques (couleur, type de ligne, gel) et entités objet")
    for name, l in sorted(r["layers"].items()):
        print(f"  {name!r:45} c={l['color']} lt={l['ltype']} fl={l['flags']} -> {r['model_by_layer'].get(name, {})}")
    print("\n## Blocs insérés (espace objet + papier)")
    for name, n in sorted(r["inserts"].items(), key=lambda x: -x[1]):
        print(f"  {n:4} × {name!r:40} contenu={r['blocks'].get(name, {})}")
    print("\n## Blocs définis non insérés directement")
    for name, c in r["blocks"].items():
        if name not in r["inserts"] and not name.startswith("*"):
            print(f"  {name!r:40} {c}")
    print("\n## Textes")
    def clean(s):
        s = re.sub(r"\\[A-Za-z][^;\\]*;", "", s)
        s = s.replace("\\P", " / ").replace("{", "").replace("}", "")
        return s.strip()
    for t in r["texts"]:
        try:
            x, y = float(t["x"]), float(t["y"])
        except (TypeError, ValueError):
            x, y = 0, 0
        print(f"  [{t['layer']}] ({x:.2f},{y:.2f}) h={t['h']} {t['space'][0]} : {clean(t['s'])[:110]}")
