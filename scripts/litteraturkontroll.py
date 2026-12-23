"""Sammenlign utgaver, fotnoter og tidligste leste påstand."""
import argparse
import json
from pathlib import Path

from difflib import SequenceMatcher
from itertools import combinations
import re


def analyser(data):
    lest = {}
    treff = []
    indekser = set()
    utelatt = {}
    noter = {}
    for r in data["poster"]:
        k = r["id"]
        if k in indekser or r["nivå"] not in {"side", "ocr", "katalog", "treff"}:
            raise ValueError("Duplikat eller ukjent nivå")
        indekser.add(k)
        if r["nivå"] != "side":
            treff.append(k)
            continue
        if not r["tekst"].strip() or not r["side"] or type(r["år"]) is not int:
            raise ValueError("Kontroller side, år og utdrag")
        lest.setdefault(r["påstand"], []).append(r)
        noter[k] = r.get("fotnoter", [])
        if "kontroll" in r:
            utelatt[k] = sorted(set(r["kontroll"]) - set(r["nevnt"]))
    sammenfall = []
    første = {}

    def ordliste(rad):
        return re.findall(r"\w+", rad["tekst"].casefold())

    for krav, rader in lest.items():
        rader.sort(key=lambda r: r["år"])
        første[krav] = [r["id"] for r in rader if r["år"] == rader[0]["år"]]
        for a, b in combinations(rader, 2):
            ord_a = ordliste(a)
            lik = SequenceMatcher(None, ord_a, ordliste(b), autojunk=False)
            delt = sorted(set(a.get("avvik", [])) & set(b.get("avvik", [])))
            fraser = [" ".join(ord_a[i:i+n]) for i, _, n in lik.get_matching_blocks() if n >= 3]
            sammenfall.append(dict(par=[a["id"], b["id"]], felles_avvik=delt, fraser=fraser))
    lest_id = set(noter)
    return dict(tidligste_lest=første, ulest=treff, sammenfall=sammenfall, utelatt=utelatt,
                fotnoter=noter, uleste_notemål=sorted({k for v in noter.values() for k in v} - lest_id))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fil", type=Path, help="Lokal JSON-fil")
    args = parser.parse_args()
    try:
        data = json.loads(args.fil.read_text(encoding="utf-8"))
        print(json.dumps(analyser(data), ensure_ascii=False, indent=2))
    except (ValueError, KeyError, OSError, TypeError, AttributeError) as error:
        parser.error(str(error))
