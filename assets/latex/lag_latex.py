# Lager LaTeX-versjonen av anetavla fra dataene i ../kode (personer.py og HTML-kapitlene).
# Bruk:  cd latex && python3 lag_latex.py && latexmk -lualatex hovedrapport.tex
import os, re, html, runpy, io, contextlib
from collections import OrderedDict

HER = os.path.dirname(os.path.abspath(__file__))
KODE = os.path.join(HER, '..', 'kode')
UT = os.path.join(HER, 'generert')
os.makedirs(UT, exist_ok=True)

cwd = os.getcwd(); os.chdir(KODE)
with contextlib.redirect_stdout(io.StringIO()):
    g = runpy.run_path('personer.py')
os.chdir(cwd)
P = g['P']
NR = {p['nr'] for p in P}
def les(f): return open(os.path.join(KODE, f), encoding='utf-8').read()

# ---------------------------------------------------------------- tekst
SPES = {'\\': r'\textbackslash{}', '&': r'\&', '%': r'\%', '$': r'\$', '#': r'\#', '_': r'\_',
        '{': r'\{', '}': r'\}', '~': r'\textasciitilde{}', '^': r'\textasciicircum{}',
        '✓': r'\ok{}', '∞': r'\gift{}'}
def esc(s):
    s = ''.join(SPES.get(c, c) for c in s)
    s = s.replace('[?]', r'[?]')
    return s

def h2l(s):
    """Inline-HTML til LaTeX: b, i, br, a, span, sup."""
    out, stack = [], []
    for tok in re.split(r'(<[^>]+>)', s):
        if not tok.startswith('<'):
            out.append(esc(html.unescape(tok))); continue
        m = re.match(r'<(/?)(\w+)([^>]*)>', tok)
        if not m: continue
        slutt, tag, attr = m.group(1), m.group(2).lower(), m.group(3)
        if tag == 'br': out.append(r'\newline{}'); continue
        if slutt:
            out.append(stack.pop() if stack else ''); continue
        if tag == 'b': out.append(r'\textbf{'); stack.append('}')
        elif tag == 'i': out.append(r'\emph{'); stack.append('}')
        elif tag == 'sup': out.append(r'\textsuperscript{'); stack.append('}')
        elif tag == 'a':
            h = re.search(r'href="([^"]*)"', attr).group(1)
            m2 = re.match(r'#ane(\d+)', h)
            if m2: out.append(r'\hyperref[ane:%s]{' % m2.group(1))
            elif h.startswith('#'): out.append(r'\hyperref[%s]{' % h[1:])
            else: out.append(r'\href{%s}{' % h.replace('%', r'\%').replace('#', r'\#'))
            stack.append('}')
        elif tag == 'span':
            if 'small' in attr: out.append(r'{\small '); stack.append('}')
            else: out.append('{'); stack.append('}')
        else: stack.append('')
    return ''.join(out) + ''.join(reversed(stack))

def anelenker(s):
    s = re.sub(r'ane nr\. (\d+)', lambda m: r'\hyperref[ane:%s]{ane nr.~%s}' % (m.group(1), m.group(1)), s)
    return s

# ---------------------------------------------------------------- kilder -> bib
BIB = OrderedDict()   # key -> dict
BRUKT_URL = {}        # key -> set(url)
def slug(s):
    s = s.lower()
    for a, b in (('æ', 'ae'), ('ø', 'o'), ('å', 'a'), (' ', '-'), ('/', '-'), ('(', ''), (')', '')):
        s = s.replace(a, b)
    return re.sub(r'[^a-z0-9-]', '', s)

def y4(a, b):
    if not b: return a
    return a[:4 - len(b)] + b if len(b) < 4 else b

def kb_entry(ord_, sted, y1, y2):
    key = f"kb-{slug(sted)}-{y1 or 'ua'}"
    if key not in BIB:
        tittel = {'Mo': 'Mo (Nord-Rana)', 'Hemnes, Mo': 'Hemnes, Mo (Nord-Rana)'}.get(sted, sted)
        e = dict(type='misc', title=f'{ord_} for {tittel}', organization='Arkivverket, Digitalarkivet', keywords='kirkebok')
        if y1: e['date'] = f'{y1}/{y4(y1, y2)}' if y2 is not None else y1
        if y1 and y2 == '': e['date'] = y1; e['title'] += f' (fra {y1})'
        BIB[key] = e
    return key

def kilde_cites(k):
    """Gjør en kildetekst om til [(bibkey, postnote)]."""
    k = k.replace('Ministerialbok Hemnes, Mo (Nord-Rana)', 'Ministerialbok Hemnes/Mo').replace('Kirkebok Mo (Nord-Rana)', 'Kirkebok Mo')
    if k.startswith('Samme protokoll'):
        return [('skifte-tromso', k.split(', ', 1)[1])]
    if k.startswith('Tromsø sorenskriveri, skifteutlodningsprotokoll'):
        return [('skifte-tromso', k.split('1853–66, ', 1)[1])]
    m = re.match(r'Avis: (.+?) (\d\d)\.(\d\d)\.(\d{4}), s\. (\d+)(?: \((.+)\))?$', k)
    if m:
        avis, dd, mm, yy, side, tit = m.groups()
        key = f'avis-{slug(avis)}-{yy}{mm}{dd}'
        if key not in BIB:
            if tit and tit.startswith('«'): tittel = tit.strip('«»')
            else: tittel = '[' + (tit or 'Notis')[0].upper() + (tit or 'Notis')[1:] + ']'
            BIB[key] = dict(type='article', entrysubtype='nonacademic', title=tittel, journaltitle=avis, date=f'{yy}-{mm}-{dd}', pages=side, keywords='avis')
        return [(key, '')]
    m = re.match(r'DigitaltMuseum, Midt-Troms Museum, (.*)', k)
    if m: return [('dimu-midttroms', m.group(1))]
    if k.startswith('Gravminner (Slekt og Data)'): return [('slektogdata-gravminner', k.split(', ',1)[1] if ', ' in k else '')]
    m = re.match(r'Malangen bygdebok, (.*)', k)
    if m: return [('ytreberg1943', m.group(1))]
    m = re.match(r'Adressebok for Finnmark fylke (\d{4}), (.*)', k)
    if m: return [(f'adressebok-finnmark-{m.group(1)}', m.group(2))]
    m = re.match(r'Emigrantprotokoll, Trondheim politikammer (.*)', k)
    if m: return [('emigrant-trondheim', m.group(1))]
    m = re.match(r'Norges matrikel 1907, Tromsø amt, (.*)', k)
    if m: return [('matrikkel1907-tromso', m.group(1))]
    m = re.match(r'Tromsø byfogd, dødsfallsprotokoll 1923–1937, (.*)', k)
    if m: return [('tromso-byfogd-dodsfall', m.group(1))]
    m = re.match(r'Personalpanteregister Hasvik tinglag, (.*)', k)
    if m: return [('personalpanteregister-hasvik', m.group(1))]
    m = re.match(r'Oppmålingsprotokoll lensmannen i Hasvik 1921–27, (.*)', k)
    if m: return [('oppmaaling-hasvik-1921', m.group(1))]
    m = re.match(r'Branntakstprotokoll Hasvik 1876–1911, (.*)', k)
    if m: return [('branntakst-hasvik', m.group(1))]
    m = re.match(r'Tingbok (\d+)(?:, Hammerfest sorenskriveri)?, (.*)', k)
    if m: return [(f'tingbok{m.group(1)}', m.group(2))]
    m = re.match(r'Bygdebok(?: for Hasvik,)? s\. (.*)', k)
    if m: return [('olsen1965', 's. ' + m.group(1).replace('/', ', '))]
    if k.startswith('Døde 1951'): return [('da-dode', '')]
    if k.startswith('SSB'): return [('ssb1941', '')]
    m = re.match(r'FT (\d{4})(?:(?:/| og )(\d{4}))?(?: (.+))?$', k)
    if m:
        return [(f'ft{y}', m.group(3) or '') for y in (m.group(1), m.group(2)) if y]
    m = re.match(r'(Kirkebok|Ministerialbok) (.+?)(?: (\d{4})(?:(–)(\d{2,4})?)?)?(?:, (.+))?$', k)
    if m:
        ord_, sted, y1, dash, y2, rest = m.groups()
        sted = sted.replace('Hemnes/Mo', 'Hemnes, Mo')
        if sted == 'Mo' and y1 == '1826': sted, ord_ = 'Hemnes, Mo', 'Ministerialbok'
        post = rest or ''
        if y1 and not dash:          # enkeltår = årstall for posten, ikke for boka
            post = (y1 + (', ' + post if post else '')); y1 = None
        return [(kb_entry(ord_, sted, y1, (y2 or '') if dash else None), post)]
    raise ValueError('Ukjent kilde: ' + k)

LENKER = OrderedDict()   # url -> [nr, kilde, dato, set(aner)]
def lenkenr(url, kilde, dato, ane):
    if url not in LENKER: LENKER[url] = [len(LENKER) + 1, kilde, dato, set()]
    LENKER[url][3].add(ane)
    return LENKER[url][0]

def cite(k, url=None, ane=None, dato=''):
    cs = kilde_cites(k)
    for key, _ in cs:
        if url: BRUKT_URL.setdefault(key, set()).add(url)
        if url and key.startswith('avis-'): BIB[key]['url'] = url
    parts = []
    for key, post in cs:
        post = esc(post).replace('s. ', 's.~').replace('fol. ', 'fol.~').replace('nr. ', 'nr.~')
        parts.append(r'\cite[%s]{%s}' % (post, key) if post else r'\cite{%s}' % key)
    t = '; '.join(parts)
    if url: t += r' \kilde{%d}{%s}' % (lenkenr(url, k, dato, ane), url.replace('%', r'\%').replace('#', r'\#'))
    return t

DA = 'Arkivverket, Digitalarkivet'
FAST = OrderedDict([
 ('ft1801', dict(type='misc', title='Folketellingen 1801', date='1801', titleaddon='Database', organization=DA, url='https://www.digitalarkivet.no/census', keywords='folketelling')),
 ('ft1845', dict(type='misc', title='Folketellingen 1845', date='1845', titleaddon='Database', organization=DA, url='https://www.digitalarkivet.no/census', keywords='folketelling')),
 ('ft1865', dict(type='misc', title='Folketellingen 1865', date='1865', titleaddon='Database', organization=DA, url='https://www.digitalarkivet.no/census', keywords='folketelling')),
 ('ft1875', dict(type='misc', title='Folketellingen 1875', date='1875', titleaddon='Database', organization=DA, url='https://www.digitalarkivet.no/census', keywords='folketelling')),
 ('ft1891', dict(type='misc', title='Folketellingen 1891', date='1891', titleaddon='Database', organization=DA, url='https://www.digitalarkivet.no/census', keywords='folketelling')),
 ('ft1900', dict(type='misc', title='Folketellingen 1900', date='1900', titleaddon='Database', organization=DA, url='https://www.digitalarkivet.no/census', keywords='folketelling')),
 ('ft1910', dict(type='misc', title='Folketellingen 1910', date='1910', titleaddon='Database', organization=DA, url='https://www.digitalarkivet.no/census', keywords='folketelling')),
 ('ft1920', dict(type='misc', title='Folketellingen 1920', date='1920', titleaddon='Database', organization=DA, url='https://www.digitalarkivet.no/census', keywords='folketelling')),
 ('tingbok176', dict(type='misc', author='{Hammerfest sorenskriveri}', title='Tingbok nr. 176', titleaddon='Justisprotokoll', organization=DA, url='https://media.digitalarkivet.no/view/238539/1', keywords='tinglysing')),
 ('tingbok177', dict(type='misc', author='{Hammerfest sorenskriveri}', title='Tingbok nr. 177', titleaddon='Justisprotokoll', organization=DA, url='https://media.digitalarkivet.no/view/238540/1', keywords='tinglysing')),
 ('realpanteregister-hasvik', dict(type='misc', author='{Hammerfest sorenskriveri}', title='Realpanteregister for Hasvik tinglag', date='1787/1862', titleaddon='Panteregister', organization=DA, url='https://media.digitalarkivet.no/view/17578/20', keywords='tinglysing')),
 ('panteregister-loppa', dict(type='misc', author='{Alta sorenskriveri}', title='Panteregister for Loppa og Hasvik sogn', titleaddon='Panteregister', organization=DA, url='https://media.digitalarkivet.no/view/17549/42', keywords='tinglysing')),
 ('pantebok6b', dict(type='misc', author='{Alta sorenskriveri}', title='Pantebok 6B', date='1853/1859', titleaddon='Pantebok', organization=DA, url='https://media.digitalarkivet.no/view/17344/64', keywords='tinglysing')),
 ('skifte-tromso', dict(type='misc', author='{Tromsø sorenskriveri}', title='Skifteutlodningsprotokoll', date='1853/1866', titleaddon='Skifteprotokoll', organization=DA, url='https://media.digitalarkivet.no/view/25050/11', keywords='tinglysing')),
 ('dimu-midttroms', dict(type='online', author='{Midt-Troms Museum}', title='Fotografier fra Malangen', titleaddon='Fotosamling, CC BY-NC-SA', organization='DigitaltMuseum', url='https://digitaltmuseum.no', urldate='2026-12-17', keywords='litteratur')),
 ('slektogdata-gravminner', dict(type='online', author='{Slekt og Data}', title='Gravminner', titleaddon='Database', url='https://slektogdata.no/gravminner', urldate='2026-12-17', keywords='register')),
 ('ytreberg1943', dict(type='book', author='Ytreberg, Nils Andreas', title='Malangen bygdebok', date='1943', url='https://www.nb.no/items/URN:NBN:no-nb_digibok_2012060824038', note='Lest i Nasjonalbibliotekets Bokhylla', keywords='litteratur')),
 ('adressebok-finnmark-1927', dict(type='book', title='Adressebok for Finnmark fylke: Med skatteligningstall', volume='4', date='1927', url='https://www.nb.no/items/URN:NBN:no-nb_digitidsskrift_2015111081058_001', keywords='litteratur')),
 ('tromso-byfogd-dodsfall', dict(type='misc', author='{Tromsø byfogd}', title='Dødsfallsprotokoll nr. 655', date='1923/1937', titleaddon='Anmeldte dødsfall', organization=DA, url='https://media.digitalarkivet.no/view/155284/1', keywords='tinglysing')),
 ('personalpanteregister-hasvik', dict(type='misc', author='{Hammerfest sorenskriveri}', title='Personalpanteregister for Hasvik tinglag, nr. 28', date='1866', titleaddon='Panteregister, autorisert 7.4.1866', organization=DA, url='https://media.digitalarkivet.no/view/17599/1', keywords='tinglysing')),
 ('oppmaaling-hasvik-1921', dict(type='misc', author='{Lensmannen i Hasvik}', title='Oppmålingsprotokoll', date='1921/1927', titleaddon='Jordsalgs- og oppmålingsprotokoll', organization=DA, url='https://media.digitalarkivet.no/view/49393/1', keywords='tinglysing')),
 ('branntakst-hasvik', dict(type='misc', author='{Hasvik lensmannskontor}', title='Branntakstprotokoll nr. 1', date='1876/1911', titleaddon='Branntakstprotokoll, AV/SATØ-SATO-164/Fob/L0001', organization=DA, url='https://media.digitalarkivet.no/view/87299/1', keywords='tinglysing')),
 ('da-dode', dict(type='misc', author='{Arkivverket}', title='Døde 1951–2017', titleaddon='Database', organization='Digitalarkivet', url='https://www.digitalarkivet.no', keywords='register')),
 ('ssb1941', dict(type='misc', author='{Statistisk sentralbyrå}', title='Folkemengdens bevegelse 1941', date='1941', titleaddon='Dødsfall, database', organization=DA, url='https://www.digitalarkivet.no', keywords='register')),
 ('olsen1965', dict(type='book', author='Olsen, Håkon H.', title='Bygdebok for Hasvik', date='1965', url='https://www.nb.no/items/URN:NBN:no-nb_digibok_2018071348035', note='Lest i Nasjonalbibliotekets Bokhylla', keywords='litteratur')),
 ('rygh16', dict(type='book', author='Rygh, Oluf', title='Norske gaardnavne: Nordlands amt', volume='16', date='1905', publisher='Fabritius', location='Kristiania', url='https://www.dokpro.uio.no/rygh_ng/rygh_felt.html', keywords='litteratur')),
 ('rygh17', dict(type='book', author='Rygh, Oluf', title='Norske gaardnavne: Tromsø amt', volume='17', date='1911', publisher='Fabritius', location='Kristiania', url='https://www.dokpro.uio.no/rygh_ng/rygh_felt.html', keywords='litteratur')),
 ('emigrant-trondheim', dict(type='misc', author='{Trondheim politikammer}', title='Emigrantprotokoller', date='1907/1975', titleaddon='Database', organization=DA, url='https://www.digitalarkivet.no', keywords='register')),
 ('matrikkel1907-tromso', dict(type='book', title='Norges matrikel: Matrikulerede eiendomme og deres skyld i Tromsø amt', date='1908', url='https://www.nb.no/items/URN:NBN:no-nb_digibok_2011051004143', keywords='litteratur')),
 ('rygh18', dict(type='book', author='Rygh, Oluf', title='Norske gaardnavne: Finmarkens amt', volume='18', date='1924', publisher='Fabritius', location='Kristiania', note='Ved Just Qvigstad og Magnus Olsen. Lest i Nasjonalbibliotekets Bokhylla', url='https://www.nb.no/items/URN:NBN:no-nb_digibok_2006120800099', keywords='litteratur')),
 ('snl-finnmarks-historie', dict(type='inreference', title='Finnmarks historie', booktitle='Store norske leksikon', url='https://snl.no/Finnmarks_historie', urldate='2026-12-16', keywords='litteratur')),
 ('snl-hasvik', dict(type='inreference', title='Hasvik', booktitle='Store norske leksikon', url='https://snl.no/Hasvik', urldate='2026-12-16', keywords='litteratur')),
 ('snl-lofotfisket', dict(type='inreference', title='Lofotfisket', booktitle='Store norske leksikon', url='https://snl.no/lofotfisket', urldate='2026-12-16', keywords='litteratur')),
 ('snl-tvangsevakuering', dict(type='inreference', title='Tvangsevakueringen av Finnmark og Nord-Troms', booktitle='Store norske leksikon', url='https://snl.no/tvangsevakueringen_av_Finnmark_og_Nord-Troms', urldate='2026-12-16', keywords='litteratur')),
 ('wiki-hasvik', dict(type='inreference', title='Hasvik', booktitle='Wikipedia', url='https://no.wikipedia.org/wiki/Hasvik', urldate='2026-12-16', keywords='litteratur')),
 ('wiki-difteri', dict(type='inreference', title='Difteri', booktitle='Wikipedia', url='https://no.wikipedia.org/wiki/Difteri', urldate='2026-12-16', keywords='litteratur')),
 ('kartverket-stedsnavn', dict(type='online', author='{Kartverket}', title='Sentralt stedsnavnregister', titleaddon='API', url='https://ws.geonorge.no/stedsnavn/v1/', urldate='2026-12-16', keywords='litteratur')),
 ('osm', dict(type='online', author='{OpenStreetMap-bidragsytere}', title='OpenStreetMap', titleaddon='Kartgrunnlag', url='https://www.openstreetmap.org', urldate='2026-12-16', keywords='litteratur')),
])
BIB.update(FAST)

# ---------------------------------------------------------------- personsider
def personside(p):
    n = p['nr']
    o = []
    liv = f" · {esc(p['liv'])}" if p['liv'] else ''
    o.append(r'\section[%s]{%s}\label{ane:%d}' % (esc(p['navn']), esc(p['navn']), n))
    o.append(r'\anelinje{Ane nr.~%d · %s%s}' % (n, esc(p['rolle']), liv))
    if p.get('foreldre'):
        f = re.sub(r'\((\d+)\)', lambda m: r'(\hyperref[ane:%s]{%s})' % (m.group(1), m.group(1)), esc(p['foreldre']))
        o.append(r'\noindent\textbf{Foreldre:} ' + f + r'\par\smallskip')
    o.append(esc(p['kort']) + '\n')
    if p.get('barn'):
        o.append(r'\noindent\textbf{Barn (kjente):}' + '\n' + r'\begin{multicols}{2}\small\begin{itemize}[nosep,leftmargin=*]')
        for b in p['barn']: o.append(r'\item ' + anelenker(h2l(b)))
        o.append(r'\end{itemize}\end{multicols}')
    o.append(r'\begin{hendelser}')
    for dato, hva, kilde, url, s in p['hendelser']:
        tag = {'S': r'\ok', 'B': 'B', 'T': 'T'}[s]
        o.append(f'{esc(dato)} & {esc(hva)} & {cite(kilde, url, n, dato)} & {tag} \\\\')
    o.append(r'\end{hendelser}')
    if p['usikkert']:
        o.append(r'\subsection*{Usikkert / ukjent}' + '\n' + r'\begin{itemize}')
        for u in p['usikkert']: o.append(r'\item ' + esc(u))
        o.append(r'\end{itemize}')
    if p.get('bilder'):
        o.append(r'\subsection*{Utsnitt fra kildene}')
        for f, c in p['bilder']:
            avs = ''
            if "<br><span class='avs'>" in c:
                c, a = c.split("<br><span class='avs'>", 1)
                avs = html.unescape(re.sub(r'</span>$', '', a)).replace('Avskrift: ', '', 1)
            o.append(r'\utsnitt{%s}{%s}{%s}' % (f, esc(html.unescape(c)), esc(avs)))
    return '\n'.join(o) + '\n\\clearpage\n'

GEN = {1: 'Hovedpersonen', 2: 'Foreldre', 4: 'Besteforeldre', 8: 'Oldeforeldre', 16: 'Tippoldeforeldre'}
pers = []
for p in P:
    if p['nr'] in GEN:
        pers.append(r'\chapter{%s}' % GEN[p['nr']])
    pers.append(personside(p))
open(os.path.join(UT, 'personer.tex'), 'w').write('\n'.join(pers))

# ---------------------------------------------------------------- anetavle (TikZ)
tre = les('tre.html')
hode = tre[:tre.index('<div class="leg">')]
noder = []
for m in re.finditer(r'<div class="p g(\d)( m)?"(?: style="([^"]*)")?>(.*?)</div>\s*\n', hode, re.S):
    gen, kvinne, stil, inn = int(m.group(1)), bool(m.group(2)), m.group(3) or '', m.group(4)
    r = re.search(r'grid-row:(\d+)(?: / span (\d+))?', stil)
    start, span = (int(r.group(1)), int(r.group(2) or 1)) if r else (1, 16)
    nr = 2 ** (gen - 1) + (start - 1) // span
    navn = re.search(r'<b>(.*?)</b>', inn).group(1)
    tags = re.search(r'<span class="k">(.*?)</span>', inn, re.S)
    resten = re.sub(r'<a[^>]*>|</a>|<b>.*?</b>|<span class="k">.*?</span>', '', inn, flags=re.S)
    resten = re.sub(r'<span>(.*?)</span>', r'\1<br>', resten).strip()
    resten = re.sub(r'(<br>\s*)+$', '', resten)
    noder.append(dict(gen=gen, kvinne=kvinne, start=start, span=span, nr=nr, navn=navn,
                      tekst=h2l(resten).replace(r'\newline{}', r'\\'), tags=h2l(tags.group(1)) if tags else ''))
X = {1: 0, 2: 3.6, 3: 8.9, 4: 14.2, 5: 21.0}
W = {1: 3.2, 2: 4.9, 3: 4.9, 4: 6.4, 5: 6.4}
U = 1.22
t = [r'\begin{tikzpicture}[x=1cm,y=1cm]']
for g_, navn in ((1, '1. Hovedperson'), (2, '2. Foreldre'), (3, '3. Besteforeldre'), (4, '4. Oldeforeldre'), (5, '5. Tippoldeforeldre')):
    t.append(r'\node[gen] at (%.2f,0.75) {%s};' % (X[g_] + W[g_] / 2, navn))
for d in noder:
    y = -((d['start'] - 1) + d['span'] / 2) * U
    stil = 'pers' + (',kvinne' if d['kvinne'] else '')
    lenke = r'\hyperref[ane:%d]{\textbf{%s}}' % (d['nr'], esc(d['navn'])) if d['nr'] in NR else r'\textbf{%s}' % esc(d['navn'])
    st = r'\scriptsize' if d['gen'] == 5 else r'\footnotesize'
    innhold = lenke + (r'\\' + d['tekst'] if d['tekst'] else '') + (r'\\{\tavletag ' + d['tags'] + '}' if d['tags'] else '')
    t.append(r'\node[%s,text width=%.2fcm,font=%s] (a%d) at (%.2f,%.3f) {%s};' % (stil, W[d['gen']] - 0.25, st, d['nr'], X[d['gen']] + W[d['gen']] / 2, y, innhold))
for d in noder:
    for c in (2 * d['nr'], 2 * d['nr'] + 1):
        if any(e['nr'] == c for e in noder):
            t.append(r'\draw[linje] (a%d.east) -- ++(0.2,0) |- (a%d.west);' % (d['nr'], c))
t.append(r'\end{tikzpicture}')
open(os.path.join(UT, 'anetavle.tex'), 'w').write('\n'.join(t) + '\n')

# ---------------------------------------------------------------- linjene i kortversjon
i = tre.index('<div class="tekst">'); j = tre.index('</div>', i)
tekst = tre[i:j]
paras = re.findall(r'<p>(.*?)</p>', tekst, re.S)
open(os.path.join(UT, 'linjer.tex'), 'w').write('\n\n'.join(h2l(x) for x in paras) + '\n')

# ---------------------------------------------------------------- blokk-konvertering (steder, historie)
def tabell(tb):
    ths = re.findall(r'<th([^>]*)>(.*?)</th>', tb, re.S)
    spes = []
    for a, _ in ths:
        w = re.search(r'width:\s*(\d+)%', a)
        spes.append(r'p{%.2f\linewidth}' % (int(w.group(1)) / 100 - 0.02) if w else 'X')
    o = [r'\begin{xltabular}{\linewidth}{@{}%s@{}}' % ''.join('>{\\raggedright\\arraybackslash}' + s for s in spes), r'\toprule',
         ' & '.join(r'\textbf{%s}' % h2l(x) for _, x in ths) + r' \\ \midrule\endhead']
    for rad in re.findall(r'<tr>(.*?)</tr>', tb, re.S):
        tds = re.findall(r'<td[^>]*>(.*?)</td>', rad, re.S)
        if tds: o.append(' & '.join(h2l(x) for x in tds) + r' \\')
    o.append(r'\bottomrule\end{xltabular}')
    return '\n'.join(o)

def blokker(s, nivaa):
    o = []
    for m in re.finditer(r'<h2>(.*?)</h2>|<h3>(.*?)</h3>|<p( class="(\w+)")?>(.*?)</p>|<div class="fig"><img src="img/([^"]+)"(?: style="max-height:(\d+)mm")?><div class="cap">(.*?)</div></div>|<table class="hend">(.*?)</table>', s, re.S):
        if m.group(1): o.append(r'\%s{%s}' % (nivaa[0], h2l(m.group(1))))
        elif m.group(2): o.append(r'\%s{%s}' % (nivaa[1], h2l(m.group(2))))
        elif m.group(5) is not None:
            x = h2l(m.group(5))
            o.append(r'{\small %s\par}' % x if m.group(4) == 'small' else x)
        elif m.group(6):
            h = m.group(7) or '120'
            o.append(r'\kart{%s}{%smm}{%s}' % (m.group(6), h, h2l(m.group(8))))
        else: o.append(tabell(m.group(9)))
    return '\n\n'.join(o) + '\n'

def rygh_cites(s):
    s = re.sub(r'Rygh b\. (\d+) s\. (\d+)', r'\\cite[s.~\2]{rygh\1}', s)
    s = re.sub(r'Bygdebok s\. (\d+)', r'\\cite[s.~\1]{olsen1965}', s)
    return s

st = blokker(les('steder.html'), ('section', 'subsection'))
st = rygh_cites(st)
st = st.replace('Koordinater fra Kartverkets stedsnavnregister.', r'Koordinater fra Kartverkets stedsnavnregister \parencite{kartverket-stedsnavn}; kartgrunnlag \parencite{osm}.')
open(os.path.join(UT, 'steder.tex'), 'w').write(st)

hi = les('historie.html')
hi = re.sub(r'<p class="small">Kilder:.*?</p>', '', hi, flags=re.S)
deler = re.split(r'(?=<h3>)', hi)
SNL = {'1.': 'snl-finnmarks-historie', '2.': 'snl-finnmarks-historie', '3.': 'snl-hasvik', '5.': 'snl-finnmarks-historie', '7.': 'snl-hasvik'}
for idx, d in enumerate(deler):
    m = re.match(r'<h3>(\d\.)', d)
    if not m: continue
    d = d.replace('(SNL, <i>Finnmarks historie</i>)', '@@snl-finnmarks-historie@@')
    d = d.replace('(SNL, <i>lofotfisket</i>)', '@@snl-lofotfisket@@')
    d = d.replace('(SNL, <i>tvangsevakueringen av Finnmark og Nord-Troms</i>)', '@@snl-tvangsevakuering@@')
    d = d.replace('(SNL, <i>Hasvik</i>)', '@@snl-hasvik@@')
    if m.group(1) in SNL: d = d.replace('(SNL)', '@@%s@@' % SNL[m.group(1)])
    d = d.replace('Wikipedia sier at', 'Wikipedia @@@wiki-hasvik@@ sier at')
    d = d.replace('døde fire av ti pasienter som fikk difteri»', 'døde fire av ti pasienter som fikk difteri» @@wiki-difteri@@')
    deler[idx] = d
hi = ''.join(deler)
hi = hi.replace('Fakta om samfunnet er hentet fra Store norske leksikon (SNL) og Wikipedia.', 'Fakta om samfunnet er hentet fra Store norske leksikon (SNL) og Wikipedia (se referanselista).')
ht = blokker(hi, ('section', 'subsection'))
ht = re.sub(r'@@@([\w-]+)@@', r'\\parencite{\1}', ht)   # (wiki-hasvik)
ht = re.sub(r'@@([\w-]+)@@', r'\\parencite{\1}', ht)
assert '@@' not in ht
open(os.path.join(UT, 'historie.tex'), 'w').write(ht)

# ---------------------------------------------------------------- tidslinje
tl = les('tidslinje.html')
intro = re.search(r'<p class="kort">(.*?)</p>', tl, re.S).group(1)
o = [h2l(intro).replace('Navn lenker til personsidene.', 'Navn lenker til personsidene.'), '',
     r'\begin{tidslinje}']
for rad in re.findall(r'<tr>(<td.*?)</tr>', tl, re.S):
    tds = [h2l(x) for x in re.findall(r'<td[^>]*>(.*?)</td>', rad, re.S)]
    o.append(' & '.join(tds) + r' \\')
o.append(r'\end{tidslinje}')
open(os.path.join(UT, 'tidslinje.tex'), 'w').write('\n'.join(o) + '\n')

# ---------------------------------------------------------------- etterkommertavle (forest)
et = les('etterkommer.html')
eintro = re.search(r'<p class="kort">(.*?)</p>', et, re.S).group(1)
eslutt = re.search(r'<p class="small">(.*?)</p>', et, re.S).group(1)
rader = [(int(m.group(1)), bool(m.group(2)), h2l(m.group(3))) for m in re.finditer(r'<div class="g g(\d)( hl)?">(.*?)</div>', et)]
def bygg(i, niva):
    ut = []
    while i < len(rader) and rader[i][0] == niva:
        lvl, hl, txt = rader[i]
        barn, i = bygg(i + 1, niva + 1)
        ut.append('[{%s}%s%s]' % (txt, ', linja' if hl else '', ' ' + ' '.join(barn) if barn else ''))
    return ut, i
tre_, _ = bygg(0, 1)
f = [h2l(eintro), '', r'\begin{center}\begin{forest} etterkommer', *tre_, r'\end{forest}\end{center}', '', r'{\small ' + h2l(eslutt) + r'\par}']
open(os.path.join(UT, 'etterkommere.tex'), 'w').write('\n'.join(f) + '\n')

# ---------------------------------------------------------------- aneliste (bok)
A = [r'\begin{xltabular}{\linewidth}{@{}r>{\raggedright\arraybackslash}X>{\raggedright\arraybackslash}p{3.6cm}r@{}}',
     r'\toprule \textbf{Nr.} & \textbf{Navn} & \textbf{Levetid} & \textbf{Side} \\ \midrule\endhead', r'\bottomrule\endfoot']
for p in P:
    if p['nr'] in GEN and p['nr'] > 1: A.append(r'\addlinespace[3pt]')
    A.append(r'%d & \hyperref[ane:%d]{%s}\newline{\footnotesize\color{graa}%s} & {\small %s} & \pageref{ane:%d} \\' % (p['nr'], p['nr'], esc(p['navn']), esc(p['rolle']), esc(p['liv']), p['nr']))
A.append(r'\end{xltabular}')
open(os.path.join(UT, 'aneliste.tex'), 'w').write('\n'.join(A) + '\n')

# ---------------------------------------------------------------- personregister
alle = sorted(P, key=lambda p: p['navn'].split()[0] + p['navn'])
r = [r'\begin{multicols}{2}\small\noindent']
for p in alle:
    r.append(r'\hyperref[ane:%d]{%s} (%d)\dotfill\pageref{ane:%d}\\' % (p['nr'], esc(p['navn']), p['nr'], p['nr']))
r.append(r'\end{multicols}')
open(os.path.join(UT, 'register.tex'), 'w').write('\n'.join(r) + '\n')

# ---------------------------------------------------------------- lenkeliste (K-numre)
L = [r'\begin{lenkeliste}']
for url, (nr, k, dato, aner) in LENKER.items():
    L.append(r'\lenkepost{%d}{%s%s}{%s}{%s}' % (nr, esc(k), (', ' + esc(dato)) if dato and dato not in ('–',) else '',
             ', '.join(str(a) for a in sorted(aner)), url.replace('%', r'\%').replace('#', r'\#')))
L.append(r'\end{lenkeliste}')
open(os.path.join(UT, 'lenker.tex'), 'w').write('\n'.join(L) + '\n')

# ---------------------------------------------------------------- bib
def bibverdi(v): return v.replace('&', r'\&').replace('%', r'\%').replace('#', r'\#') if not v.startswith('http') else v
b = ['% Generert av lag_latex.py. Ikke rediger for hånd.\n']
for key, e in BIB.items():
    e = dict(e); typ = e.pop('type')
    if 'author' in e and e['author'].startswith('{'): e['author'] = '{' + e['author'] + '}'
    felt = ',\n'.join(f'  {k:<10} = {{{bibverdi(v)}}}' for k, v in e.items())
    b.append(f'@{typ}{{{key},\n{felt}\n}}\n')
open(os.path.join(HER, 'kilder.bib'), 'w').write('\n'.join(b))
print(len(P), 'personer,', len(BIB), 'bib-poster,', len(noder), 'noder i tavla')
