#!/usr/bin/env python3
# Henter bildeoversikt (IIIF) for en kirkebok på nye.digitalarkivet.no og seksjonsstarter.
# Bruk: nye-manifest.py RECORD_URL OUT.json   (RECORD_URL = digitalarkivet.no/en/view/... for en post i boka)
import sys, re, json, urllib.request
def get(u):
    return urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent":"Mozilla/5.0"})).read().decode("utf-8","replace")
rec = get(sys.argv[1])
links = sorted(set(re.findall(r'https://nye\.digitalarkivet\.no/source/\d+/parish/[0-9a-f-]+\?current_list_type=[a-z]+', rec)))
if not links:
    links = sorted(set(re.findall(r'https://nye\.digitalarkivet\.no/source/\d+/parish/[0-9a-f-]+', rec)))
page = get(links[0]).replace('\\"', '"')
can = re.findall(r'"type":"Canvas","id":"[^"]*/canvas/([0-9a-f-]+)\.json".*?"body":\{"id":"(https://nye\.digitalarkivet\.no/api/media-file/image/[0-9a-f-]+)', page)
idx = {c: i for i, (c, _) in enumerate(can)}
sec = {}
for l in links:
    m = re.search(r'/parish/([0-9a-f-]+)\?current_list_type=([a-z]+)', l)
    if m and m.group(1) in idx: sec[m.group(2)] = idx[m.group(1)]
json.dump({"images": [u for _, u in can], "sections": sec}, open(sys.argv[2], "w"))
print(len(can), "bilder; seksjoner:", dict(sorted(sec.items(), key=lambda x: x[1])))
print("dp=døpte, kf=konfirmerte, vi=viede, dr=døde/begravde, fl=flyttede/utflyttede, an=annet")
