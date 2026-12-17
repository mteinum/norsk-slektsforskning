#!/usr/bin/env python3
# Utsnitt av en avisside fra NB. Koordinater i ALTO-enheter (mm10) som nb-avis.py skriver ut.
# Bruk: nb-crop.py ITEM-ID SIDE-URN X0 Y0 X1 Y1 UT.jpg [bredde]
import sys, json, re, urllib.request
iid, side = sys.argv[1], sys.argv[2]
x0, y0, x1, y1 = map(int, sys.argv[3:7]); ut = sys.argv[7]; bredde = sys.argv[8] if len(sys.argv) > 8 else '1600'
def get(u): return urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read()
alto = get(f'https://api.nb.no/catalog/v1/metadata/{iid}/altos/{side}').decode('utf-8', 'replace')
pw = int(re.search(r'<Page[^>]*WIDTH="(\d+)"', alto).group(1))
info = json.loads(get(f'https://www.nb.no/services/image/resolver/{side}/info.json'))
iw = info['width']
s = iw / pw
reg = f'{int(x0*s)},{int(y0*s)},{int((x1-x0)*s)},{int((y1-y0)*s)}'
open(ut, 'wb').write(get(f'https://www.nb.no/services/image/resolver/{side}/{reg}/{bredde},/0/native.jpg'))
print(ut, reg, 'skala', round(s, 3))
