#!/usr/bin/env python3
# alto-rundt.py ITEM SIDE-URN ORD [radius] : skriv linjene rundt hvert treff på ORD (samme spalte)
import sys, re, html, urllib.request
iid, side, w = sys.argv[1], sys.argv[2], sys.argv[3].lower(); r = int(sys.argv[4]) if len(sys.argv) > 4 else 300
a = urllib.request.urlopen(urllib.request.Request(f'https://api.nb.no/catalog/v1/metadata/{iid}/altos/{side}', headers={"User-Agent":"Mozilla/5.0"}), timeout=60).read().decode('utf-8','replace')
L = [(int(m.group(2)), int(m.group(1)), ' '.join(html.unescape(x) for x in re.findall(r'CONTENT="([^"]*)"', m.group(3)))) for m in re.finditer(r'<TextLine[^>]*HPOS="(\d+)"[^>]*VPOS="(\d+)"[^>]*>(.*?)</TextLine>', a, re.S)]
for y, x, t in L:
    if w in t.lower():
        print(f'--- treff y={y} x={x}')
        for yy, xx, tt in sorted(L):
            if abs(xx - x) < 250 and -r < yy - y < r: print(yy, xx, tt)
