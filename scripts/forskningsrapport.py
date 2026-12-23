"""Lag lesbare forskningsrapporter i HTML og PDF."""
import argparse
import json
from pathlib import Path

from html import escape

DELER = {"tidslinje": "Tidslinje", "forbindelse": "Slektslinjer", "konflikt": "Åpne spørsmål",
         "kilde": "Kilder og avhengighet", "historikk": "Endret vurdering",
         "arkiv": "Arkivsaker", "neste": "Neste undersøkelser"}


def analyser(data, mål="familie"):
    if mål not in {"familie", "fag"}:
        raise ValueError("Ukjent målgruppe")
    deler = {}
    for r in data["poster"]:
        if mål == "familie" and r.get("familie") is not True:
            continue
        tittel = DELER[r["type"]]
        tekst = r["tekst"].strip()
        if "fra" in r or "til" in r:
            tekst = f'{r["fra"]} → {r["til"]} · {tekst}'
        deler.setdefault(tittel, []).append(tekst)
    return {k: deler[k] for k in DELER.values() if k in deler}


def html(deler):
    start = """<!doctype html><html lang="no"><meta charset="utf-8">
<title>Forskningsrapport</title>
<style>body{max-width:42em;margin:3em auto;padding:0 1em;font:18px/1.55 Georgia;color:#183747}
h2{font:600 1.12em sans-serif;color:#815321;break-after:avoid}
p{border-left:3px solid #baccca;padding-left:1em;overflow-wrap:anywhere}</style>
<h1>Forskningsrapport</h1>"""
    return start + "".join("<h2>" + escape(k) + "</h2>" +
                           "".join("<p>" + escape(s) + "</p>" for s in v)
                           for k, v in deler.items()) + "</html>"


def pdf(deler, fil):
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import SimpleDocTemplate, Paragraph
    from reportlab.lib.pagesizes import A4

    stil = getSampleStyleSheet()
    stil["BodyText"].fontSize = 11
    stil["BodyText"].leading = 16
    innhold = [Paragraph("Forskningsrapport", stil["Title"])]
    for k, v in deler.items():
        innhold.append(Paragraph(escape(k), stil["Heading2"]))
        for s in v:
            innhold.append(Paragraph(escape(s.replace("→", "->")), stil["BodyText"]))
    SimpleDocTemplate(fil, pagesize=A4).build(innhold)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("fil", type=Path)
    p.add_argument("--ut", type=Path, required=True)
    p.add_argument("--maalgruppe", choices=["familie", "fag"], default="familie")
    a = p.parse_args()
    resultat = analyser(json.loads(a.fil.read_text(encoding="utf-8")), a.maalgruppe)
    if not resultat or a.ut.suffix not in {".html", ".pdf"}:
        p.error("Krever synlige poster og ny .html eller .pdf")
    with a.ut.open("xb") as f:
        if a.ut.suffix == ".pdf":
            pdf(resultat, f)
        else:
            f.write(html(resultat).encode("utf-8"))
