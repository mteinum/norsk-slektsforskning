"""Sammenlign forutsigelser før neste arkivoppslag."""
import argparse
import json
from collections import defaultdict
from itertools import combinations
from pathlib import Path


def tekst(s):
    if not isinstance(s, str) or not s.strip():
        raise ValueError("Forventer tekst")
    return s.strip()


def vurder(sak):
    modeller = sak["modeller"]
    if not isinstance(modeller, list) or len(set(map(tekst, modeller))) != len(modeller) or len(modeller) < 2:
        raise ValueError("Oppgi minst to ulike modeller")
    tester = {}
    opphav = defaultdict(list)
    for t in sak["tester"]:
        navn = tekst(t["id"])
        if navn in tester or set(t["forventet"]) != set(modeller):
            raise ValueError("Duplikat eller manglende forutsigelse")
        tester[navn] = t
        if "funn" in t:
            tekst(t["funn"])
            tekst(t["kilde"])
            opphav[tekst(t["opphav"])].append(navn)

    ferdig = set()

    def sjekk(navn, sti):
        if navn in sti:
            raise ValueError("Sirkel i beviskjeden " + " → ".join(sti + [navn]))
        if navn not in tester:
            raise ValueError("Ukjent grunnlag " + navn)
        if navn not in ferdig:
            for forelder in tester[navn].get("bygger_på", []):
                sjekk(tekst(forelder), sti + [navn])
            ferdig.add(navn)

    utslag, forslag = [], []
    for navn, t in tester.items():
        sjekk(navn, [])
        f = {m: tekst(v) for m, v in t["forventet"].items()}
        skiller = [[a, b] for a, b in combinations(modeller, 2)
                   if "?" not in (f[a], f[b]) and f[a] != f[b]]
        rad = dict(id=navn, skiller=skiller, antall_par=len(skiller))
        if "funn" in t:
            rad["samsvarer"] = [m for m in modeller if f[m] != "?" and f[m] == t["funn"].strip()]
            rad["avvik"] = [m for m in modeller if f[m] not in ("?", t["funn"].strip())]
            rad["kilde"] = t["kilde"]
        elif skiller:
            forslag.append(rad)
        utslag.append(rad)
    historikk = sak.get("historikk", [])
    for h in historikk:
        for k in ("dato", "status", "grunn"):
            tekst(h[k])
        if h["modell"] not in modeller:
            raise ValueError("Ukjent modell i historikk")
    return {"tester": utslag, "prioritert": sorted(forslag, key=lambda r: -r["antall_par"]),
            "felles_opphav": {k: v for k, v in opphav.items() if len(v) > 1},
            "historikk": historikk}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("fil", type=Path)
    p.add_argument("--sak", required=True)
    a = p.parse_args()
    try:
        saker = json.loads(a.fil.read_text(encoding="utf-8"))
        print(json.dumps(vurder(saker[a.sak]), ensure_ascii=False, indent=2))
    except (KeyError, TypeError, ValueError, OSError, AttributeError, RecursionError) as e:
        p.error(str(e))


if __name__ == "__main__":
    main()
