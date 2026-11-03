"""Lance les recherches de la phase 3 via OpenRouter et perplexity/sonar.

Garanties :
- la clé n'est jamais affichée ni écrite dans les résultats ;
- un plafond arrête le script avant toute requête qui pourrait le dépasser ;
- une question déjà enregistrée n'est pas relancée, donc pas repayée ;
- aucune nouvelle tentative automatique en cas d'erreur.

Usage :
    python run_queries.py --dry-run    (estimation, aucun appel, .env non lu)
    python run_queries.py              (appels payants, plafond 0,15 $)
"""
import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

API_BASE = "https://openrouter.ai/api/v1"
MODEL = "perplexity/sonar"
MAX_TOKENS = 1500
# Tarif public relevé le 2026-11-01 sur /api/v1/models.
PRICE_IN = 0.000001
PRICE_OUT = 0.000001
PRICE_SEARCH = 0.005
PROMPT_TOKENS_MAJORANT = 500

HERE = Path(__file__).resolve().parent
ENV_PATH = HERE.parents[2] / ".env"
QUERIES_PATH = HERE / "queries.json"
RESULTS_DIR = HERE / "resultats"

SYSTEM = (
    "Tu es un assistant de recherche technique. Nous sommes le 2026-11-01. "
    "Réponds en français de façon factuelle et concise. Privilégie les sources "
    "primaires et récentes, et donne la date de chaque information importante. "
    "Distingue ce qui est confirmé de ce qui est incertain. Si tu ne trouves "
    "pas une information, dis-le au lieu de la déduire."
)


def worst_case_cost():
    """Majorant d'une requête, avec une seule recherche web facturée."""
    return PROMPT_TOKENS_MAJORANT * PRICE_IN + MAX_TOKENS * PRICE_OUT + PRICE_SEARCH


def load_key():
    key = os.environ.get("OPENROUTER_API_KEY")
    if key:
        return key
    with open(ENV_PATH, encoding="utf-8-sig") as f:
        for line in f:
            line = line.strip()
            if line.startswith("OPENROUTER_API_KEY="):
                return line.split("=", 1)[1].strip().strip("\"'")
    raise SystemExit("OPENROUTER_API_KEY introuvable.")


def call(path, key, payload=None):
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(API_BASE + path, data=data)
    req.add_header("Authorization", "Bearer " + key)
    req.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(req, timeout=180) as r:
        return json.load(r)


def print_balance(key):
    """Affiche uniquement des champs numériques choisis."""
    k = call("/key", key)["data"]
    print(f"Clé : limite={k.get('limit')} | consommé={k.get('usage')}")
    try:
        c = call("/credits", key)["data"]
        print(f"Crédits : total={c.get('total_credits')} | utilisé={c.get('total_usage')}")
    except urllib.error.URLError as e:
        print(f"Crédits : non consultables ({type(e).__name__})")


def ask(query, key):
    return call("/chat/completions", key, {
        "model": MODEL,
        "max_tokens": MAX_TOKENS,
        "temperature": 0.1,
        "usage": {"include": True},
        "messages": [
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": query["question"]},
        ],
    })


def save(query, resp):
    choice = resp["choices"][0]
    message = choice.get("message", {})
    out = {
        "id": query["id"],
        "objectif": query["objectif"],
        "question": query["question"],
        "date_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "modele": resp.get("model"),
        "fournisseur": resp.get("provider"),
        "generation_id": resp.get("id"),
        "fin": choice.get("finish_reason"),
        "reponse": message.get("content"),
        "citations": resp.get("citations"),
        "annotations": message.get("annotations"),
        "usage": resp.get("usage"),
    }
    path = RESULTS_DIR / (query["id"] + ".json")
    path.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")


def real_cost(resp):
    """Coût rapporté par OpenRouter ; à défaut, le majorant."""
    cost = (resp.get("usage") or {}).get("cost")
    return float(cost) if cost is not None else worst_case_cost()


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--budget", type=float, default=0.15, help="plafond en dollars")
    args = parser.parse_args()

    queries = json.loads(QUERIES_PATH.read_text(encoding="utf-8"))
    pending = [q for q in queries if not (RESULTS_DIR / (q["id"] + ".json")).exists()]
    unit = worst_case_cost()
    print(f"{len(pending)} requête(s) à lancer sur {len(queries)}, modèle {MODEL}.")
    print(f"Majorant : {unit:.4f} $ par requête, {unit * len(pending):.4f} $ au total. "
          f"Plafond : {args.budget:.2f} $.")

    if args.dry_run:
        for q in pending:
            print(f"  - {q['id']} : {q['objectif']}")
        print("Simulation : aucun appel, .env non lu.")
        return 0

    key = load_key()
    try:
        print_balance(key)
    except urllib.error.URLError as e:
        print(f"Arrêt : OpenRouter injoignable ou clé refusée ({type(e).__name__}).")
        return 1

    RESULTS_DIR.mkdir(exist_ok=True)
    spent = 0.0
    done = 0
    for q in pending:
        if spent + unit > args.budget:
            print(f"Arrêt : le plafond serait dépassé ({spent:.5f} $ dépensés).")
            break
        try:
            resp = ask(q, key)
            cost = real_cost(resp)
            spent += cost
            save(q, resp)
        except (urllib.error.URLError, KeyError, IndexError, ValueError, TimeoutError) as e:
            code = getattr(e, "code", "")
            print(f"Arrêt sur {q['id']} : {type(e).__name__} {code}. Pas de nouvelle tentative.")
            print(f"Dépensé avant l'erreur : {spent:.5f} $.")
            return 1
        done += 1
        print(f"OK {q['id']} : {cost:.5f} $ (cumul {spent:.5f} $)")

    print(f"Terminé : {done} requête(s), {spent:.5f} $. Résultats : {RESULTS_DIR}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
