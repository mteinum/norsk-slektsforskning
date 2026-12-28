"""Finn mulige hull i norske folketellinger. Kjør bare betrodde personer.py."""
import argparse
import contextlib
from datetime import date
import io
import os
import tempfile
import json
from pathlib import Path
import re
import runpy
import sys

# Referansedato, uavhengig av når skjemaet ble fylt ut.
DATO = {d.year: d for d in map(date.fromisoformat, (
    "1801-02-01", "1865-12-31", "1875-12-31", "1891-01-01",
    "1900-12-03", "1910-12-01", "1920-12-01"))}
FT = re.compile(r"\b(?:ft|folket[æe]l[lj]ing(?:en|a)?)\s*[-.:]?\s*"
                r"(\d{4}\b(?:\s*(?:/|,|og|&)\s*\d{4}\b)*)", re.I)


def intervall(tekst):
    """Min og maks dato. Kvalifiserte årstall behandles som usikre."""
    t = tekst.split("(")[0].strip().lower()
    if t in ("", "?"):
        return None, None, True
    m = re.fullmatch(r"(ca\.?|før|etter)?\s*(?:(\d{1,2})\.(\d{1,2})\.)?"
                     r"(\d{4})(?:/(\d{2}|\d{4}))?\s*(\[?\?\]?)?", t)
    if not m:
        raise ValueError("ukjent datoformat")
    pref, dag, mnd, år, alt, tvil = m.groups()
    y = int(år)
    z = int(år[:2] + alt if alt and len(alt) == 2 else alt or år)
    if z < y:
        raise ValueError("omvendt årsintervall")
    fra = date(y, int(mnd or 1), int(dag or 1))
    til = date(z, int(mnd or 12), int(dag or 31))
    if pref == "før":
        return None, date.fromordinal(fra.toordinal() - 1), True
    if pref == "etter":
        return date.fromordinal(til.toordinal() + 1), None, True
    return fra, til, bool(pref or alt or tvil)


def loggstatus(sti):
    if not sti:
        return {}
    # Bruk samme validering som forskningsloggen. Andre oppdrag kan stå i samme fil.
    rader = json.loads(sti.read_text(encoding="utf-8"))
    rader = runpy.run_path(str(Path(__file__).with_name("forskningslogg.py")))["gjeldende"](rader)
    ut = {}
    for r in rader:
        if "ft_år" not in r:
            continue
        nr, år = r.get("nr"), r["ft_år"]
        if type(nr) is not int or type(år) is not int or år not in DATO:
            raise ValueError("Kontroller nr og ft_år i loggen")
        if r["type"] in ("negativt", "blokkert", "original", "avvik"):
            ut.setdefault((nr, år), set()).add(r["type"])
    return ut


def dekning(personer, år=DATO, logg=None, utvalg=None):
    rader, varsler, sett = [], [], set()
    for p in personer:
        nr = p["nr"]
        if type(nr) is not int or nr in sett:
            raise ValueError("Ugyldig eller gjentatt personnummer i P")
        sett.add(nr)
        if utvalg and nr not in utvalg:
            continue
        try:
            liv = re.split(r"\s*[–—]\s*|\s*-\s*", p.get("liv") or "", maxsplit=1)
            if len(liv) != 2:
                raise ValueError("mangler livsintervall")
            f1, f2, usikker = intervall(liv[0])
            d1, d2, uavklart = intervall(liv[1])
            if not f1 or not f2 or (d2 and d2 < f1):
                raise ValueError("mangler fødselsår eller har ugyldig livsintervall")
        except ValueError as e:
            varsler.append(f"Nr. {nr} utelatt – {e}")
            continue
        kilder = {}
        for h in p["hendelser"]:
            for treff in FT.findall(h[2] or ""):
                for y in re.findall(r"\d{4}", treff):
                    kilder.setdefault(int(y), set()).add(h[4])
        for y in sorted(år):
            dato = DATO[y]
            if dato < f1 or (d2 and dato > d2):
                if y in kilder:
                    varsler.append(f"Nr. {nr} har FT {y} utenfor oppgitt livsintervall")
                continue
            merker = sorted(kilder.get(y, ()))
            spor = sorted((logg or {}).get((nr, y), ()))
            if "avvik" in spor or ("negativt" in spor and (merker or "original" in spor)):
                status = "avstem"
            elif "S" in merker:
                status = "registrert"
            elif "original" in spor:
                status = "i logg"
            elif "blokkert" in spor:
                status = "blokkert"
            elif "negativt" in spor:
                status = "uten treff"
            elif merker:
                status = "kontroller"
            else:
                status = "mangler"
            def alder(født):
                return y - født.year - ((dato.month, dato.day) < (født.month, født.day))
            lav, høy = max(0, alder(f2)), alder(f1)
            rader.append(dict(nr=nr, år=y, dato=str(dato), alder=str(høy) if lav == høy else f"{lav}–{høy}",
                              usikker=usikker or uavklart or dato < f2 or not d1 or dato >= d1,
                              status=status, merker=merker, logg=spor))
    if utvalg and set(utvalg) - sett:
        raise ValueError("Ukjent nummer i --nr")
    return dict(rader=sorted(rader, key=lambda r: (r["nr"], r["år"])), varsler=varsler)


def rapport(data, oppdrag=False):
    if oppdrag:
        print("Til norwegian-archivist. Sjekk søkelogg og lokale utsnitt først.")
        print("Avklar bosted og dekning. Les huslisten og personene i sammenheng.")
        print("Oppgi originalreferanse, rolle, yrke og eventuelle språkrubrikker.")
        print("Dokumenter søkeomfang, hull og tilgang. Vurder identiteten separat.")
    else:
        print("| Nr. | Telledato | Alder | Livsdata usikre | Status | Kildemerker |")
        print("|---:|---|---|---|---|---|")
    for r in data["rader"]:
        if oppdrag:
            verb = {"mangler": "Søk", "kontroller": "Kontroller original", "avstem": "Avstem kilder"}
            if r["status"] in verb:
                forbehold = " (sjekk livsdata først)" if r["usikker"] else ""
                print(f"- {verb[r['status']]} for nr. {r['nr']} i FT {r['år']}{forbehold}.")
        else:
            print(f"| {r['nr']} | {r['dato']} | {r['alder']} | {'ja' if r['usikker'] else 'nei'} "
                  f"| {r['status']} | {', '.join(r['merker']) or '–'} |")
    for v in data["varsler"]:
        print(v, file=sys.stderr)


def les_personer(sti):
    # Eldre maler skriver HTML i arbeidsmappen også ved import.
    her = Path.cwd()
    fil = sti.resolve()
    with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
        try:
            os.chdir(tmp)
            return runpy.run_path(str(fil))["P"]
        finally:
            os.chdir(her)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--personer", type=Path, default=Path("kode/personer.py"))
    ap.add_argument("--nr", type=int, nargs="+")
    ap.add_argument("--aar", type=int, nargs="+", choices=DATO, default=DATO)
    ap.add_argument("--logg", type=Path, help="Valgfri JSON-logg med nr og ft_år")
    ap.add_argument("--format", choices=["markdown", "json", "oppdrag"], default="markdown")
    a = ap.parse_args()
    try:
        p = les_personer(a.personer)
        data = dekning(p, set(a.aar), loggstatus(a.logg), a.nr)
    except (OSError, KeyError, ValueError, IndexError, TypeError) as e:
        ap.error(str(e))
    if a.format == "json":
        print(json.dumps(data, ensure_ascii=False, indent=2))
    else:
        rapport(data, a.format == "oppdrag")


if __name__ == "__main__":
    main()
