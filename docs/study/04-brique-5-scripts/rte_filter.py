"""Filtre les chaînes extraites du gabarit par famille de noms. Résultats à confirmer dans Revit."""
import sys, io, json, re
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
S = [s.strip() for s in json.load(open(sys.argv[1], encoding="utf-8"))]
S = sorted({s for s in S if 3 < len(s) < 90})
print("Chaînes :", len(S))
GROUPS = {
    "voile": r"(?i)voile|prémur|premur",
    "EC_": r"^EC_",
    "dalle/sol": r"(?i)^(ec_)?(dalle|plancher|sol_|predalle|prédalle|radier|sol )|_CSP_|_ALV",
    "mur": r"(?i)^(ec_)?(mur|facade|façade|cloison|doublage|plaque|brique)",
    "niveaux": r"(?i)^(niveau|n\d|r\+\d|rdc|r-\d|sous-sol|ss\d|ssol|toiture|terrasse|combles?)\b",
    "paramètres 086/EC": r"(?i)^\d{3}EC_|086EC|Clef",
    "AI": r"^AI[_ -]",
}
for g, pat in GROUPS.items():
    r = re.compile(pat)
    hits = [s for s in S if r.search(s)]
    print(f"\n=== {g} : {len(hits)} ===")
    for h in hits[:int(sys.argv[2])]:
        print("  ", h)
