#!/usr/bin/env python3
"""List katalogtreet for en arkivenhet i Arkivportalen (bare katalogdata).

Bruk: arkivportalen-tre.py URN [maks_dybde]
URN er "urn"-feltet fra /api/search?text=... . Bruker /api/entity/<urn>/children, 1 s pause per kall.
"""
import json, sys, time, urllib.request
def get(u):
    return json.loads(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "slektsforskning/1.0"}), timeout=60).read())
def barn(urn):
    time.sleep(1)
    d = get(f"https://www.arkivportalen.no/api/entity/{urn}/children")
    return [h.get("_source", h) for h in d["hits"]["hits"]]
def vis(urn, dybde, maks):
    for s in barn(urn):
        p = s.get("period") or {}
        print("  " * dybde + f"{s.get('path')} | {s.get('name')} | {p.get('start')}–{p.get('end')} | klausulert={s.get('restricted')} | digitalisert={s.get('digitizedDocumentsCount')}")
        if dybde + 1 < maks and (s.get("childCount") or 0) > 0:
            vis(s["urn"], dybde + 1, maks)
vis(sys.argv[1], 0, int(sys.argv[2]) if len(sys.argv) > 2 else 4)
