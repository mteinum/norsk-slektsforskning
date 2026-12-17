#!/usr/bin/env python3
# linjeutsnitt.py SIDE.png UT.jpg MØNSTER [MØNSTER ...] : klipp ut sidehodet og linjene som inneholder mønstrene (tesseract TSV)
import sys, subprocess, csv, io, re

png, ut, pats = sys.argv[1], sys.argv[2], [p.lower() for p in sys.argv[3:]]
tsv = subprocess.run(['tesseract', png, '-', '--psm', '6', 'tsv'], capture_output=True, text=True).stdout
lines = {}
for r in csv.DictReader(io.StringIO(tsv), delimiter='\t', quoting=csv.QUOTE_NONE):
    if r['level'] != '5' or not r['text'].strip(): continue
    k = (r['block_num'], r['par_num'], r['line_num'])
    l = lines.setdefault(k, {'t': [], 'top': 10**6, 'bot': 0})
    l['t'].append(r['text']); l['top'] = min(l['top'], int(r['top'])); l['bot'] = max(l['bot'], int(r['top']) + int(r['height']))
rows = sorted(lines.values(), key=lambda l: l['top'])
hits = [l for l in rows if any(p in ' '.join(l['t']).lower() for p in pats)]
hdr = next((l for l in rows if re.search(r'navn og postadresse|postadresse|Eierens', ' '.join(l['t']))), None)
W = subprocess.run(['magick','identify','-format','%w',png],capture_output=True,text=True).stdout.strip()
args = ['magick', png]
if hdr: args += ['(', '-clone', '0', '-crop', f'{W}x{hdr["bot"] + 25}+0+0', ')']
for l in hits:
    print(l['top'], ' '.join(l['t']))
    args += ['(', '-clone', '0', '-crop', f'{W}x{l["bot"] - l["top"] + 24}+0+{l["top"] - 12}', ')']
args += ['-delete', '0', '-append', '-resize', '1500x', ut]
if hits: subprocess.run(args, check=True)
