"""Følg avskrifter til opphav og prøv bortfall."""
import argparse
import json
from pathlib import Path

def analyser(data):
    rader = data["kilder"]
    indeks = {r["id"]: r for r in rader}
    if len(indeks) != len(rader) or not all(indeks):
        raise ValueError("Tom eller duplisert ID")
    cache = {}
    ukjent = []

    def røtter(k, sti):
        if k in sti:
            raise ValueError("Sirkel: " + " → ".join(sti + [k]))
        if k in cache:
            return cache[k]
        rad = indeks[k]
        fra = rad.get("fra", [])
        mulig = rad.get("mulig", [])
        if not set(mulig).issubset(indeks):
            raise ValueError("Ukjent mulig kilde")
        if rad.get("original") is True:
            if fra or mulig:
                raise ValueError("Avklar originalstatus for " + k)
            resultat = {k}
        else:
            if not fra or mulig:
                ukjent.append(k)
            resultat = set()
            for forelder in fra:
                resultat.update(røtter(forelder, sti + [k]))
        cache[k] = resultat
        return resultat

    grupper = {}
    for k in indeks:
        for rot in sorted(røtter(k, [])):
            grupper.setdefault(rot, []).append(k)
    return dict(påstand=data["påstand"], grupper=grupper, antall_opphav=len(grupper),
                uavklart=ukjent, mulige={k: r["mulig"] for k, r in indeks.items() if r.get("mulig")},
                uten={rot: sorted(k for k in indeks if cache[k] - {rot}) for rot in grupper},
                motstrid=[k for k, r in indeks.items() if r.get("motstrid")])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fil", type=Path, help="Lokal JSON-fil")
    args = parser.parse_args()
    try:
        data = json.loads(args.fil.read_text(encoding="utf-8"))
        print(json.dumps(analyser(data), ensure_ascii=False, indent=2))
    except (ValueError, KeyError, OSError, TypeError, AttributeError) as error:
        parser.error(str(error))
