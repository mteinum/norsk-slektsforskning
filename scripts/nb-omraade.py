#!/usr/bin/env python3
# nb-omraade.py ITEM SIDE-URN X0 Y0 X1 Y1 : skriv tekstlinjene (ALTO) i et område av en NB-side
import sys, re, urllib.request, html
iid, side = sys.argv[1], sys.argv[2]; x0,y0,x1,y1 = map(int, sys.argv[3:7])
a = urllib.request.urlopen(urllib.request.Request(f'https://api.nb.no/catalog/v1/metadata/{iid}/altos/{side}', headers={"User-Agent":"Mozilla/5.0"}), timeout=60).read().decode('utf-8','replace')
for m in re.finditer(r'<TextLine[^>]*HPOS="(\d+)"[^>]*VPOS="(\d+)"[^>]*>(.*?)</TextLine>', a, re.S):
    x, y = int(m.group(1)), int(m.group(2))
    if x0 <= x <= x1 and y0 <= y <= y1:
        print(y, ' '.join(html.unescape(w) for w in re.findall(r'CONTENT="([^"]*)"', m.group(3))))
