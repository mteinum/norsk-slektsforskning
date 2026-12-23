"""Kontroller skifter med eksakte beløp og alternative arvelodder."""
import argparse
import json
from pathlib import Path

from fractions import Fraction


def positiv(n):
    return type(n) is int and n > 0


def analyser(data):
    mellom, minste = data["enhet"]
    if not all(map(positiv, [mellom, minste, data["år"]])) or not data["område"].strip():
        raise ValueError("Sjekk år, område og enheter")

    def sum_sk(beløp):
        a, b, c = beløp
        if any(type(x) is not int or x < 0 for x in beløp):
            raise ValueError("Bruk hele, positive beløp eller null")
        return (a*mellom + b)*minste + c

    netto = sum_sk(data["bo"])
    arv = {}
    for rad in data["poster"]:
        verdi = sum_sk(rad["sum"])
        if rad["type"] == "arv":
            k = rad["id"]
            arv[k] = arv.get(k, 0) + verdi
        elif rad["type"] in ("gjeld", "arbeid", "utgift"):
            netto -= verdi
        else:
            raise ValueError("Ukjent posttype")
    modeller = []
    for r in data["regler"]:
        if r["område"] != data["område"] or not r["fra"] <= data["år"] <= r["til"]:
            continue
        v = r["vekter"]
        if not r["kilde"].strip() or not v or not all(map(positiv, v.values())):
            raise ValueError("Kilde og positive vekter kreves")
        if netto < 0:
            continue
        lodd = {k: Fraction(netto * w, sum(v.values())) for k, w in v.items()}
        rest = {k: str(lodd.get(k, 0) - arv.get(k, 0)) for k in sorted(set(v) | set(arv))}
        modeller.append(dict(kilde=r["kilde"], lodd={k: str(x) for k, x in lodd.items()},
                             rest=rest, utenfor=sorted(set(arv)-set(v))))
    return dict(netto=netto, ufordelt=netto-sum(arv.values()), modeller=modeller,
                status="underskudd" if netto < 0 else "prøvd" if modeller else "ingen passende regel")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fil", type=Path, help="Lokal JSON-fil")
    args = parser.parse_args()
    try:
        data = json.loads(args.fil.read_text(encoding="utf-8"))
        print(json.dumps(analyser(data), ensure_ascii=False, indent=2))
    except (ValueError, KeyError, OSError, TypeError, AttributeError) as error:
        parser.error(str(error))
