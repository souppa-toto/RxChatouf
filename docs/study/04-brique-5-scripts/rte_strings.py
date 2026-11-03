"""Lecture seule de Gabarit.rte (fichier composé OLE) : liste des flux, BasicFileInfo, chaînes UTF-16
extraites des blocs gzip. Bibliothèque standard uniquement. Ne modifie jamais le fichier source."""
import sys, struct, re, zlib, json
from collections import Counter

SRC, OUT = sys.argv[1], sys.argv[2]
data = open(SRC, "rb").read()
assert data[:8] == bytes.fromhex("D0CF11E0A1B11AE1"), "pas un fichier composé OLE"
ss = 1 << struct.unpack_from("<H", data, 30)[0]
ms = 1 << struct.unpack_from("<H", data, 32)[0]
nfat, dirstart = struct.unpack_from("<I", data, 44)[0], struct.unpack_from("<I", data, 48)[0]
cutoff, minifat, nmini, difat, ndifat = struct.unpack_from("<IIIII", data, 56)
sec = lambda n: 512 + n * ss if ss == 512 else ss + n * ss
ENDC = 0xFFFFFFFE
dif = list(struct.unpack_from("<109I", data, 76))
d = difat
for _ in range(ndifat):
    vals = struct.unpack_from(f"<{ss // 4}I", data, sec(d))
    dif += vals[:-1]; d = vals[-1]
fat = []
for s in dif[:nfat]:
    fat += struct.unpack_from(f"<{ss // 4}I", data, sec(s))


def chain(start):
    out = bytearray(); s = start; guard = 0
    while s < 0xFFFFFFFA and guard < len(fat):
        out += data[sec(s):sec(s) + ss]; s = fat[s]; guard += 1
    return bytes(out)


dirb = chain(dirstart)
entries = []
for i in range(0, len(dirb), 128):
    e = dirb[i:i + 128]
    nl = struct.unpack_from("<H", e, 64)[0]
    if nl < 2:
        continue
    name = e[:nl - 2].decode("utf-16-le", "replace")
    typ = e[66]; start = struct.unpack_from("<I", e, 116)[0]; size = struct.unpack_from("<Q", e, 120)[0]
    entries.append((name, typ, start, size))
root = next(e for e in entries if e[1] == 5)
ministream = chain(root[2])
mf = []
if nmini:
    b = chain(minifat)
    mf = list(struct.unpack(f"<{len(b) // 4}I", b))


def read(e):
    name, typ, start, size = e
    if size < cutoff:
        out = bytearray(); s = start; guard = 0
        while s < 0xFFFFFFFA and guard < len(mf):
            out += ministream[s * ms:(s + 1) * ms]; s = mf[s]; guard += 1
        return bytes(out[:size])
    return chain(start)[:size]


print("Flux :", len(entries))
for e in sorted(entries, key=lambda x: -x[3])[:25]:
    print(f"  {e[3]:>12}  type={e[1]}  {e[0]}")

for e in entries:
    if e[0] == "BasicFileInfo":
        raw = read(e)
        txt = raw.decode("utf-16-le", "ignore")
        txt = "".join(c if c.isprintable() or c in "\r\n" else " " for c in txt)
        print("\nBasicFileInfo :\n", re.sub(r" {2,}", " ", txt)[:900])

U16 = re.compile(rb"(?:[\x20-\x7e\xa0-\xff]\x00){4,}")
ASCII = re.compile(rb"[\x20-\x7e]{4,}")
found = Counter(); blocks = 0; bad = 0
for e in entries:
    if e[1] != 2 or e[3] < 16 or e[0] in ("BasicFileInfo",) or e[0].startswith("RevitPreview"):
        continue
    raw = read(e)
    pos = 0
    while True:
        p = raw.find(b"\x1f\x8b\x08", pos)
        if p < 0:
            break
        pos = p + 3
        try:
            z = zlib.decompressobj(31)
            dec = z.decompress(raw[p:])
            blocks += 1
            pos = len(raw) - len(z.unused_data) if z.unused_data else len(raw)
        except zlib.error:
            bad += 1
            continue
        for m in U16.findall(dec):
            found[m.decode("utf-16-le", "ignore")] += 1
        for m in ASCII.findall(dec):
            found[m.decode("ascii", "ignore")] += 1
print(f"\nBlocs gzip décompressés : {blocks}, en échec : {bad} ; chaînes uniques : {len(found)}")
json.dump(sorted(found), open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
