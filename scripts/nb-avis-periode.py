#!/usr/bin/env python3
"""Søk i NBs aviser innenfor en periode.

Bruk: nb-avis-periode.py 'SØK' FRA TIL [maks]   (datoer som ÅÅÅÅMMDD)
Skriver dato | avis | side | item-id | side-URN (samme format som nb-avis.py, så --side og nb-crop.py kan brukes videre).
"""
import json, sys, urllib.parse, urllib.request
q, fra, til = sys.argv[1], sys.argv[2], sys.argv[3]
maks = int(sys.argv[4]) if len(sys.argv) > 4 else 50
u = ("https://api.nb.no/catalog/v1/items?q=" + urllib.parse.quote(q) + "&filter=mediatype:aviser"
     + "&filter=" + urllib.parse.quote(f"date:[{fra} TO {til}]") + f"&size={min(maks,100)}&searchType=FULL_TEXT_SEARCH")
d = json.loads(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read())
print("treff:", d.get("page", {}).get("totalElements"))
for it in d.get("_embedded", {}).get("items", []):
    m = it["metadata"]; dato = m.get("originInfo", {}).get("issued", "")
    for c in (it.get("contentFragments") or [{}])[:3]:
        pid = c.get("pageid", "")
        print(dato, "|", m.get("title", ""), "|", "s. " + pid[-3:].lstrip("0") if pid else "", "|", it["id"], "|", pid)
