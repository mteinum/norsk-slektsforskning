#!/usr/bin/env python3
"""Søk i NBs aviser innenfor en periode.

Bruk: nb-avis-periode.py 'SØK' FRA TIL [maks]   (datoer som ÅÅÅÅMMDD)
Eksempel i zsh: python3 scripts/nb-avis-periode.py 'åpent møte' 19000101 19001231 20
Skriver dato | avis | side | item-id | side-URN (samme format som nb-avis.py, så --side og nb-crop.py kan brukes videre).
"""
import argparse
import datetime
import json
import urllib.error
import urllib.parse
import urllib.request


def dato(verdi):
    try:
        if len(verdi) != 8 or not verdi.isascii() or not verdi.isdigit():
            raise ValueError
        datetime.datetime.strptime(verdi, "%Y%m%d")
    except ValueError:
        raise argparse.ArgumentTypeError("Bruk en gyldig dato som ÅÅÅÅMMDD") from None
    return verdi


parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("søk")
parser.add_argument("fra", type=dato)
parser.add_argument("til", type=dato)
parser.add_argument("maks", type=int, nargs="?", default=50)
args = parser.parse_args()
q, fra, til, maks = args.søk, args.fra, args.til, args.maks
if fra > til or maks < 1:
    parser.error("Fra-dato må være senest til-dato og maks må være positiv.")
u = ("https://api.nb.no/catalog/v1/items?q=" + urllib.parse.quote(q) + "&filter=mediatype:aviser"
     + "&filter=" + urllib.parse.quote(f"date:[{fra} TO {til}]") + f"&size={min(maks,100)}&searchType=FULL_TEXT_SEARCH")
try:
    with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=60) as svar:
        d = json.load(svar)
except urllib.error.HTTPError as feil:
    if feil.code == 400:
        parser.error("NB avviste søket (HTTP 400). Kontroller søkeuttrykket og gi datoene som separate argumenter.")
    raise
print("treff:", d.get("page", {}).get("totalElements"))
for it in d.get("_embedded", {}).get("items", []):
    m = it["metadata"]; dato = m.get("originInfo", {}).get("issued", "")
    for c in (it.get("contentFragments") or [{}])[:3]:
        pid = c.get("pageid", "")
        print(dato, "|", m.get("title", ""), "|", "s. " + pid[-3:].lstrip("0") if pid else "", "|", it["id"], "|", pid)
