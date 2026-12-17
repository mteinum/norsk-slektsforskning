# Eksempel: genererer personsider (én side per person) som HTML-fragment.
# Alle personer, datoer og kildeid-er her er oppdiktet. Bytt dem ut med egne data.
#
# Datamodell:
#   person(nr, navn, rolle, liv, kort, hendelser, usikkert, foreldre)
#   hendelser: [(dato, hva kilden sier, kilde, url eller None, sikkerhet)]
#   sikkerhet: "S" = samtidig kilde, "B" = bygdebok, "T" = tolkning
#   BILDER[nr]: [(filnavn, bildetekst)]  (bildetekst kan ha "<br><span class='avs'>Avskrift: …</span>")
#   BARN[(far, mor)]: [tekst per barn]
import html, re

DA = "https://www.digitalarkivet.no/en/"
def ft(pid): return DA + "census/person/" + pid          # folketelling
def kb(db, pid): return DA + f"view/{db}/{pid}"          # kirkebok m.m.

P = []
def person(nr, navn, rolle, liv, kort, hendelser, usikkert=None, foreldre=None):
    P.append(dict(nr=nr, navn=navn, rolle=rolle, liv=liv, kort=kort, hendelser=hendelser,
                  usikkert=usikkert or [], foreldre=foreldre))

person(1, "Ola Nordmann", "Hovedpersonen", "",
 "Sønn av Per Nordmann og Kari Hansdatter. Opplysninger om levende personer hentes ikke fra arkivene.",
 [("–", "«Per Nordmann … 1 sønn: Ola.»", "Bygdebok for Eksempelbygd, s. 100", None, "B")],
 foreldre="Per Nordmann (2) og Kari Hansdatter (3)")

person(2, "Per Nordmann", "Far", "01.02.1900 – 03.04.1980",
 "Født på Eksempelgården som sønn av fiskeren Nils Nordmann. Fisker og småbruker.",
 [("01.02.1900", "Født på Eksempelgården", "FT 1910", ft("pf00000000000001"), "S"),
  ("15.06.1900", "Døpt «Per». Foreldre: Nils Nordmann og Anna Olsdatter", "Kirkebok Eksempelbygd 1890–1910", kb(255, "pd00000000000001"), "S"),
  ("03.04.1980", "Død, bosted Eksempelbygd", "Døde 1951–2017", kb(387, "pc00000000000001"), "S")],
 ["Bygdeboka sier at han hadde en tvillingbror. Han er ikke i folketellingene og kan ha dødd som spedbarn (T)."],
 foreldre="Nils Nordmann (4) og Anna Olsdatter (5)")

person(3, "Kari Hansdatter", "Mor", "10.05.1905 – 11.12.1990",
 "Født i Nabobygd som datter av Hans Olsen og Marte Pedersdatter.",
 [("10.05.1905", "Født i Nabobygd", "FT 1910", ft("pf00000000000002"), "S")],
 foreldre="Hans Olsen (6) og Marte Pedersdatter (7)")

BARN = {(2, 3): ["Ola, f. 1930 (ane nr. 1)"]}
BILDER = {2: [("k_per_daap1900.jpg",
               "Kirkebok Eksempelbygd 1890–1910, s. 12 nr. 3: dåpen til Per"
               "<br><span class='avs'>Avskrift: «3 | 1/2 | 15/6 | Per | ægte | Fisker Nils Nordmann og Hustru Anna Olsdatter»</span>")]}

for p in P:
    p["barn"] = next((v for k, v in BARN.items() if p["nr"] in k), [])
    p["bilder"] = BILDER.get(p["nr"], [])

def lenk(t):  # (N) -> lenke til ane nr. N
    return re.sub(r"\((\d+)\)", lambda m: f'(<a href="#ane{m.group(1)}">{m.group(1)}</a>)', html.escape(t))

def kilde(k, u):
    return f'<a href="{u}">{html.escape(k)}</a>' if u else html.escape(k)

def side(p):
    merke = {"S": "✓", "B": "B", "T": "T"}
    rows = "".join(f"<tr><td>{d}</td><td>{html.escape(h)}</td><td>{kilde(k, u)}</td><td>{merke[s]}</td></tr>"
                   for d, h, k, u, s in p["hendelser"])
    barn = "".join(f"<li>{b}</li>" for b in p["barn"])
    us = "".join(f"<li>{html.escape(u)}</li>" for u in p["usikkert"])
    imgs = "".join(f"<div class='fig'><img src='img/{f}'><div class='cap'>{c}</div></div>" for f, c in p["bilder"])
    liv = (" · " + p["liv"]) if p["liv"] else ""
    return (f'<section class="person" id="ane{p["nr"]}">\n'
            f'<div class="nr">Ane nr. {p["nr"]} · {html.escape(p["rolle"])}{liv}</div>\n'
            f'<h2>{html.escape(p["navn"])}</h2>\n'
            + (f'<p><b>Foreldre:</b> {lenk(p["foreldre"])}</p>\n' if p.get("foreldre") else "")
            + f'<p>{html.escape(p["kort"])}</p>\n'
            + (f'<p><b>Barn:</b></p><ul>{barn}</ul>\n' if barn else "")
            + f'<table class="hend"><tr><th>Når</th><th>Hva kilden sier</th><th>Kilde</th><th></th></tr>{rows}</table>\n'
            + (f'<h3>Usikkert / ukjent</h3><ul>{us}</ul>\n' if us else "")
            + (f'<h3>Utsnitt fra kildene</h3>{imgs}\n' if imgs else "")
            + "</section>")

if __name__ == "__main__":
    open("personer.html", "w").write("".join(side(p) for p in sorted(P, key=lambda p: p["nr"])))
    print(len(P), "personer")
