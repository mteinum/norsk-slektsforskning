#!/usr/bin/env python3
"""Hent fylkesfila fra Fiskeridirektoratets historiske merkeregister (NVA/Sikt), én utgave om gangen.

Bruk: nva-merkeregister.py FYLKE UTMAPPE [ÅR ...]
  FYLKE: filnavndelen, f.eks. finnmark eller troms
Registeret (1920–2001) er lagt ut åpent av Fiskeridirektoratet, se
https://www.fiskeridir.no/registre/historisk-merkeregister. Skriptet venter 6 s mellom filer.
"""
import json, os, sys, time, urllib.request

API = "https://api.nva.unit.no"
def get(u):
    return urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "slektsforskning/1.0", "Accept": "application/json"}), timeout=120).read()

fylke, ut = sys.argv[1].lower(), sys.argv[2]
aar = set(sys.argv[3:])
os.makedirs(ut, exist_ok=True)
hits = json.loads(get(f"{API}/search/resources?query=Fiskeridirektoratet%20merkepliktige&results=100&from=0"))["hits"]
for h in sorted(hits, key=lambda x: x["entityDescription"]["mainTitle"]):
    tittel = h["entityDescription"]["mainTitle"]
    if "merkepliktige" not in tittel: continue
    for a in h.get("associatedArtifacts", []):
        n = a.get("name", "")
        if not n.endswith(f"_{fylke}.pdf"): continue
        y = n.split("_")[1]
        if aar and y not in aar: continue
        dest = os.path.join(ut, n)
        if os.path.exists(dest): print("finnes", n); continue
        link = json.loads(get(f"{API}/publication/{h['identifier']}/filelink/{a['identifier']}"))["id"]
        open(dest, "wb").write(get(link))
        print(n, a.get("size"), "|", tittel, "|", f"https://nva.sikt.no/registration/{h['identifier']}")
        time.sleep(6)
