#!/usr/bin/env python3
"""Søk etter ord inne i en bok i Nasjonalbiblioteket og skriv ut sidene med treff.

Bruk: nb-bok-sok.py URN ORD [ORD ...]
  URN: f.eks. URN:NBN:no-nb_digibok_2014051308171
Gir bare sidenumre (contentfragments), ikke tekst. Les sidene enkeltvis etterpå.
Bøker med tilgang «NORWAY» kan leses side for side fra norsk IP. Tilgang «NB» betyr bare i Nasjonalbibliotekets
lokaler: bruk sidenumrene til bestilling/besøk, ikke hent sidene selv om bildetjenesten svarer. 401 betyr innlogging: stopp.
"""
import json, sys, time, urllib.parse, urllib.request
def get(u):
    return json.loads(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read())
urn = sys.argv[1]
d = get("https://api.nb.no/catalog/v1/items?q=" + urllib.parse.quote(f'urn:"{urn}"'))
it = d["_embedded"]["items"][0]
iid = it["id"]; md = it["metadataInfo"] if "metadataInfo" in it else {}
tilgang = it.get("accessInfo", {}).get("accessAllowedFrom")
if tilgang == "NB": print("OBS: tilgang NB (bare i NBs lokaler). Ikke hent sidebilder.")
print(it["metadata"].get("title"), "|", it["metadata"].get("creators"), "|", it.get("accessInfo", {}).get("accessAllowedFrom"), "| id", iid)
for w in sys.argv[2:]:
    try:
        f = get(f"https://api.nb.no/catalog/v1/items/{iid}/contentfragments?q=" + urllib.parse.quote(w))
        sider = sorted({x.get("pageid") or x.get("urn", "")[-4:] for x in f.get("contentFragments", [])})
        print(f"{w}: {len(sider)} | " + " ".join(s.split('_')[-1] for s in sider))
    except Exception as e:
        print(w, "feil", e)
    time.sleep(1)
