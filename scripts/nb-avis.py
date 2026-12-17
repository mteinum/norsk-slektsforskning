#!/usr/bin/env python3
# Søk i NBs aviser og vis tekstblokken rundt treffet (ALTO), én side om gangen.
# Bruk: nb-avis.py 'SØK' [maks]          -> liste over treff (avis, dato, side)
#       nb-avis.py --side ID SIDE-URN ORD -> tekstblokk(er) som inneholder ORD, med koordinater (mm10)
import sys, json, re, urllib.request, urllib.parse, time
import xml.etree.ElementTree as ET
def get(u):
    return urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read()

if sys.argv[1] == '--side':
    iid, side, ord_ = sys.argv[2], sys.argv[3], sys.argv[4].lower()
    x = get(f'https://api.nb.no/catalog/v1/metadata/{iid}/altos/{side}').decode('utf-8', 'replace')
    x = re.sub(r'\s(xmlns|\w+:\w+)(:\w+)?="[^"]*"', '', x)
    root = ET.fromstring(x)
    for tb in root.iter('TextBlock'):
        linjer = []
        for tl in tb.iter('TextLine'):
            linjer.append(' '.join(s.get('CONTENT', '') for s in tl.iter('String')))
        tekst = '\n'.join(linjer)
        if ord_ in tekst.lower():
            print(f"--- blokk HPOS={tb.get('HPOS')} VPOS={tb.get('VPOS')} W={tb.get('WIDTH')} H={tb.get('HEIGHT')}")
            print(tekst)
    ps = root.find('.//Page')
    print(f"(side: W={ps.get('WIDTH')} H={ps.get('HEIGHT')})")
    sys.exit()

q = sys.argv[1]; maks = int(sys.argv[2]) if len(sys.argv) > 2 else 30
u = 'https://api.nb.no/catalog/v1/items?' + urllib.parse.urlencode({'q': q, 'filter': 'mediatype:aviser', 'size': maks, 'sort': 'date,asc'})
d = json.loads(get(u))
print('treff:', d.get('page', {}).get('totalElements'))
for it in d.get('_embedded', {}).get('items', []):
    m = it['metadata']
    try:
        fr = json.loads(get(f"https://api.nb.no/catalog/v1/items/{it['id']}/contentfragments?" + urllib.parse.urlencode({'q': q})))
        sider = [(f['pageNumber'], f['pageid']) for f in fr.get('contentFragments', [])]
    except Exception as e:
        sider = [('?', str(e))]
    for pn, pid in sider:
        print(f"{m.get('originInfo', {}).get('issued')} | {m.get('title', '').strip()} | s. {pn} | {it['id']} | {pid}")
    time.sleep(1)
