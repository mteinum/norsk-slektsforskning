# Eksempel: kopier til kilder_prosjekt.py i prosjektets latex-mappe og tilpass.
# lag_latex.py leser fila hvis den finnes. Alle navn og nøkler her er oppdiktet.
#
# Kildetekstene i personer.py («kilde»-feltet) gjøres om til biblatex-henvisninger.
# Malen kjenner selv: «Avis: …», «FT 1900 …», «Kirkebok/Ministerialbok Sted 1850–70, …»,
# «Tingbok N, X sorenskriveri, …», «Bygdebok s. …», «Gravminner (Slekt og Data) …», «Døde 1951 …».
# Alt annet beskrives her.
from collections import OrderedDict

DA = 'Arkivverket, Digitalarkivet'
BYGDEBOK = 'bygdebok-eksempel'      # bib-nøkkel for «Bygdebok s. …»
TAVLE_HOVED = 'Ola'                 # overskrift for 1. generasjon i A3-tavla

# Tekstbytter i kildeteksten før tolkning, og visningsnavn for kirkebøker
KILDE_ERSTATT = [('Kirkebok Eksempelbygd (gml. navn)', 'Kirkebok Eksempelbygd')]
KB_TITLER = {'Eksempelbygd': 'Eksempelbygd (Nordland)'}

def KB_JUSTER(ord_, sted, y1):
    """Rett opp sted/ord for kirkebøker som har skiftet navn."""
    return ord_, sted

REGLER = [
    # (regex som matcher starten av kildeteksten, funksjon(match) -> [(bibkey, postnote)])
    (r'Panteregister Eksempelbygd tinglag, (.*)', lambda m: [('panteregister-eksempel', m.group(1))]),
    (r'Lokalhistorisk bok \(Nordmann 1990\), (.*)', lambda m: [('nordmann1990', m.group(1))]),
]

# Historiekapitlet (historie.html): bytt løpende kildemerker til @@bibkey@@ (blir \parencite)
SNL_KAPITTEL = {'1.': 'snl-eksempelbygd'}   # «(SNL)» i kapittel 1 viser til denne posten
HISTORIE_ERSTATT = [('(SNL, <i>Eksempelbygd</i>)', '@@snl-eksempelbygd@@')]
HISTORIE_SLUTT = []

BIB = OrderedDict([
 ('bygdebok-eksempel', dict(type='book', author='Eksempelsen, Per', title='Bygdebok for Eksempelbygd', date='1960', note='Lest i Nasjonalbibliotekets Bokhylla', keywords='litteratur')),
 ('panteregister-eksempel', dict(type='misc', author='{Eksempel sorenskriveri}', title='Panteregister for Eksempelbygd tinglag', titleaddon='Panteregister', organization=DA, url='https://media.digitalarkivet.no/view/00000/1', keywords='tinglysing')),
 ('nordmann1990', dict(type='book', author='Nordmann, Kari', title='Lokalhistorie for Eksempelbygd', date='1990', keywords='litteratur')),
 ('snl-eksempelbygd', dict(type='inreference', title='Eksempelbygd', booktitle='Store norske leksikon', url='https://snl.no/', urldate='2026-12-17', keywords='litteratur')),
 ('tingbok1', dict(type='misc', author='{Eksempel sorenskriveri}', title='Tingbok nr. 1', titleaddon='Justisprotokoll', organization=DA, url='https://media.digitalarkivet.no/view/00000/1', keywords='tinglysing')),
])
