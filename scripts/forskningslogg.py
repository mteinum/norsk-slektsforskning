"""Kontroller lokale kandidatfamilier og tell etterprøvbare resultater i én runde."""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path

TYPER = {"rettelse", "original", "avvik", "negativt", "kandidat", "eksternt", "blokkert"}


def krav(rad, felt):
    if not isinstance(rad, dict) or any(not isinstance(rad.get(k), str) or not rad[k].strip() for k in felt):
        raise ValueError("Forventet tekst i feltene " + ", ".join(felt))


def importer(sti):
    with sti.open(encoding="utf-8-sig", newline="") as fil:
        rader = list(csv.DictReader(fil))
    if not rader:
        raise ValueError("Tom import")
    for r in rader:
        krav(r, ("id", "kilde", "påstand"))
    return [{"type": "eksternt", "id": r["id"], "kilde": r["kilde"],
             "påstand": r["påstand"], "status": "ukontrollert"} for r in rader]


def kontroller(rader):
    if not isinstance(rader, list):
        raise ValueError("Forventet liste")
    sett = set()
    negative = {}
    antall = Counter()
    for r in rader:
        krav(r, ("type", "id", "kilde"))
        t = r["type"]
        nøkkel = r["id"].strip().casefold()
        if t not in TYPER or nøkkel in sett:
            raise ValueError("Ukjent type eller gjentatt ID")
        sett.add(nøkkel)
        if t == "kandidat":
            if set(r) != {"type", "id", "kilde", "medlemmer", "kobling"}:
                raise ValueError("Kandidatfamilier skal bare ha lokale koder og en åpen kobling")
            personer = r["medlemmer"]
            if (r["kobling"] != "åpen" or not isinstance(personer, list) or len(personer) < 2
                    or any(not isinstance(p, str) or not p.isalpha() for p in personer)
                    or len({p.casefold() for p in personer}) != len(personer)):
                raise ValueError("Ugyldig kandidatfamilie")
        elif t == "eksternt":
            krav(r, ("påstand",))
            if r.get("status") != "ukontrollert":
                raise ValueError("Eksterne tips kan ikke godkjennes gjennom import")
        elif t == "negativt":
            krav(r, ("søkt", "omfang", "hull", "forventning"))
            negative[nøkkel] = r
        elif t == "rettelse":
            krav(r, ("erstatter", "årsak", "referanse", "resultat"))
            gammel = negative.pop(r["erstatter"].strip().casefold(), None)
            if gammel is None or gammel["kilde"] != r["kilde"]:
                raise ValueError("Rettelse krever et tidligere, aktivt negativt søk i samme kilde")
        elif t == "blokkert":
            krav(r, ("visning", "årsak"))
        else:
            krav(r, ("referanse", "resultat"))
        antall[t] += 1
    if antall["rettelse"]:
        antall["negativt"] = len(negative)
    return dict(sorted(antall.items()))


def gjeldende(rader):
    """Behold hele historikken på disk, men trekk tilbake korrigerte nulltreff."""
    kontroller(rader)
    utgår = {r["erstatter"].strip().casefold() for r in rader if r["type"] == "rettelse"}
    return [r for r in rader if r["id"].strip().casefold() not in utgår]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fil", type=Path)
    parser.add_argument("--importer", type=Path, metavar="NY_JSON")
    a = parser.parse_args()
    try:
        data = importer(a.fil) if a.importer else json.loads(a.fil.read_text(encoding="utf-8"))
        summer = kontroller(data)
        if a.importer:
            with a.importer.open("x", encoding="utf-8") as ut:
                json.dump(data, ut, ensure_ascii=False, indent=2)
        print(json.dumps(summer, ensure_ascii=False))
    except (OSError, ValueError, csv.Error) as e:
        parser.error(str(e))
