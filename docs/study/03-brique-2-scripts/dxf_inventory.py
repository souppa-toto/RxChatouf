"""Inventaire en lecture seule de fichiers DXF ASCII (bibliothèque standard uniquement)."""
import sys, os, re, json, glob
from collections import Counter, defaultdict


def detect_encoding(path):
    with open(path, "rb") as f:
        head = f.read(200000)
    if head.startswith(b"AutoCAD Binary DXF"):
        return None, "binaire"
    txt = head.decode("latin-1")
    ver = re.search(r"\$ACADVER\s*\r?\n\s*1\s*\r?\n\s*(\S+)", txt)
    cp = re.search(r"\$DWGCODEPAGE\s*\r?\n\s*3\s*\r?\n\s*(\S+)", txt)
    ver = ver.group(1) if ver else "?"
    cp = cp.group(1) if cp else "?"
    # AC1021+ = UTF-8
    try:
        newer = int(ver[2:]) >= 1021
    except ValueError:
        newer = False
    if newer:
        return "utf-8", f"{ver}/{cp}"
    return ("cp1252" if "1252" in cp else "latin-1"), f"{ver}/{cp}"


def pairs(path, enc):
    with open(path, "r", encoding=enc, errors="replace", newline=None) as f:
        while True:
            c = f.readline()
            v = f.readline()
            if not v:
                return
            try:
                yield int(c.strip()), v.rstrip("\r\n")
            except ValueError:
                continue


def parse(path):
    enc, info = detect_encoding(path)
    if enc is None:
        return {"file": os.path.basename(path), "erreur": "DXF binaire"}
    r = {"file": os.path.basename(path), "taille": os.path.getsize(path), "version": info,
         "header": {}, "layers": {}, "blocks": {}, "model_counts": Counter(),
         "model_by_layer": defaultdict(Counter), "block_counts": Counter(), "texts": [],
         "dims": [], "inserts": Counter(), "xmin": None}
    section = None
    cur = None
    table = None
    block = None
    hvar = None
    in_paper = False
    ents = []

    def flush(e):
        if e is None:
            return
        t = e["t"]
        if section == "TABLES" and t == "LAYER":
            r["layers"][e.get(2, "?")] = {"color": e.get(62), "ltype": e.get(6), "flags": e.get(70)}
        elif section == "BLOCKS":
            nonlocal block
            if t == "BLOCK":
                block = e.get(2, "?")
                r["blocks"][block] = Counter()
            elif t == "ENDBLK":
                block = None
            elif block is not None:
                r["blocks"][block][t] += 1
        elif section == "ENTITIES":
            space = "paper" if e.get(67) == "1" else "model"
            r.setdefault("space", Counter())[space] += 1
            if space == "model":
                r["model_counts"][t] += 1
                r["model_by_layer"][e.get(8, "?")][t] += 1
                ents.append(e)
            if t in ("TEXT", "MTEXT"):
                r["texts"].append({"s": e.get(1, ""), "layer": e.get(8), "x": e.get(10), "y": e.get(20),
                                   "h": e.get(40), "space": space})
            elif t == "DIMENSION":
                r["dims"].append({"val": e.get(42), "txt": e.get(1), "layer": e.get(8), "space": space})
            elif t == "INSERT":
                r["inserts"][e.get(2, "?")] += 1

    for c, v in pairs(path, enc):
        if c == 0:
            flush(cur)
            cur = None
            if v == "SECTION":
                section = "__next"
            elif v == "ENDSEC":
                section = None
            elif v == "EOF":
                break
            elif section in ("TABLES", "BLOCKS", "ENTITIES"):
                cur = {"t": v, "_pts": []}
            continue
        if section == "__next" and c == 2:
            section = v
            continue
        if section == "HEADER":
            if c == 9:
                hvar = v
            elif hvar:
                r["header"].setdefault(hvar, []).append(v)
            continue
        if cur is not None:
            if c in (10, 11) and cur["t"] in ("LWPOLYLINE",):
                cur["_pts"].append(v)
            if c == 1 and 1 in cur and cur["t"] == "MTEXT":
                pass
            if c == 3 and cur["t"] == "MTEXT":
                cur[1] = cur.get(1, "") + v
            elif c not in cur:
                cur[c] = v

    # étendue réelle des entités de l'espace objet
    xs, ys = [], []
    for e in ents:
        for cx, cy in ((10, 20), (11, 21)):
            if cx in e and cy in e:
                try:
                    xs.append(float(e[cx])); ys.append(float(e[cy]))
                except ValueError:
                    pass
    r["etendue"] = [min(xs), min(ys), max(xs), max(ys)] if xs else None
    return r


def main(folder, out):
    res = []
    for p in sorted(glob.glob(os.path.join(folder, "*.dxf"))):
        res.append(parse(p))
    def conv(o):
        if isinstance(o, Counter):
            return dict(o)
        if isinstance(o, defaultdict):
            return dict(o)
        raise TypeError(type(o))
    with open(out, "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=1, default=conv)
    for r in res:
        print("=" * 90)
        print(r["file"], r.get("taille"), r.get("version"), r.get("erreur", ""))
        if "erreur" in r:
            continue
        h = r["header"]
        print(" INSUNITS", h.get("$INSUNITS"), "MEASUREMENT", h.get("$MEASUREMENT"), "LUNITS", h.get("$LUNITS"),
              "EXTMIN", h.get("$EXTMIN"), "EXTMAX", h.get("$EXTMAX"))
        print(" espaces", dict(r.get("space", {})), "étendue", r["etendue"])
        print(" calques:", len(r["layers"]), "blocs:", len(r["blocks"]), "textes:", len(r["texts"]),
              "cotes:", len(r["dims"]))
        print(" entités (objet):", dict(r["model_counts"].most_common()))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
