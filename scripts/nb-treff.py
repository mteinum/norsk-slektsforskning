#!/usr/bin/env python3
# nb-treff.py ITEM ORD : skriv side-URN og tekstutdrag for treff på ORD i et avisnummer
import json, sys, urllib.parse, urllib.request, re, html
iid, w = sys.argv[1], sys.argv[2]
d = json.loads(urllib.request.urlopen(urllib.request.Request(f"https://api.nb.no/catalog/v1/items/{iid}/contentfragments?q={urllib.parse.quote(w)}", headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read())
for c in d.get("contentFragments", []):
    print(c.get("pageid"), "|", html.unescape(re.sub(r"<[^>]+>", "", c.get("text", "")))[:300].replace("\n", " "))
