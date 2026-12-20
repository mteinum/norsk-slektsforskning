"""Søkeformer og kontroll av dokumenterte flytteledd på Nordkalotten."""
import argparse
import itertools
import json
from pathlib import Path

GRUPPER = [
    ("Henrik", "Hendrik", "Hindrik", "Hendric", "Heikki"),
    ("Isak", "Isaac", "Iisakki"),
    ("Johan", "Johannes", "Juho", "Juhani"),
    ("Anders", "Andreas", "Antti"),
    ("Anna", "Anne", "Anni"),
    ("Kaisa", "Caisa", "Kajsa", "Catharina", "Katarina"),
    ("Maria", "Marie", "Maija"),
    ("Isaksen", "Isaksson", "Isaacsson", "Iisakinpoika"),
    ("Isaksdatter", "Isaksdotter", "Isaacsdotter", "Iisakintytär"),
    ("Andersen", "Andersson", "Antinpoika"),
    ("Andersdatter", "Andersdotter", "Antintytär"),
]
LEDD = [
    ("fødsel", "Finn dåp, foreldre og sogn"),
    ("husstand", "Følg familien i husförhör eller rippikirja"),
    ("utflytting", "Kontroller utflytting og attest"),
    ("innflytting", "Kontroller norsk tilgangsliste og avreisested"),
    ("nettverk", "Sammenlign arbeid, bosteder og faddere"),
    ("familie", "Sjekk vielse, barn og forlovere"),
    ("ettertid", "Kontroller telling og skifte"),
]


def varianter(navn, ekstra=()):
    if not navn.strip():
        raise ValueError("Tomt navn")
    valg = []
    for ordet in navn.split():
        gruppe = next((g for g in GRUPPER if ordet.casefold() in map(str.casefold, g)), ())
        valg.append(tuple(dict.fromkeys([ordet, *gruppe])))
    former = (" ".join(deler) for deler in itertools.product(*valg))
    første = list(itertools.islice(former, 101))
    return {"søkeforslag": list(dict.fromkeys(første[:100] + list(ekstra))),
            "avkortet": len(første) > 100, "advarsel": "Søkeformer alene avgjør ingen identitet."}


def kjede(data):
    if not isinstance(data, dict) or set(data) - set(dict(LEDD)):
        raise ValueError("Ukjent ledd")
    oppdrag, spor = [], []
    for navn, oppgave in LEDD:
        rad = data.get(navn, {})
        for felt in ("kilde", "sted", "kobling"):
            if not isinstance(rad.get(felt, ""), str):
                raise ValueError("Ugyldig " + felt)
        if not rad.get("kilde", "").strip() or not rad.get("sted", "").strip():
            oppdrag.append([navn, oppgave])
        else:
            spor.append([navn, rad])
            if navn != "fødsel" and not rad.get("kobling", "").strip():
                oppdrag.append([navn, "Dokumenter forbindelsen til forrige ledd"])
    return {"spor": spor, "oppdrag": oppdrag}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--navn")
    p.add_argument("--variant", action="append", default=[])
    p.add_argument("--region", choices=["nordkalotten"], default="nordkalotten")
    p.add_argument("--aar", type=int)
    p.add_argument("--kjede", type=Path)
    a = p.parse_args()
    if not (a.navn or a.kjede):
        p.error("Oppgi --navn eller --kjede")
    try:
        ut = {"region": a.region, "søkeår": a.aar}
        if a.navn:
            ut.update(varianter(a.navn, a.variant))
        if a.kjede:
            ut.update(kjede(json.loads(a.kjede.read_text(encoding="utf-8"))))
        print(json.dumps(ut, ensure_ascii=False, indent=2))
    except (ValueError, OSError, AttributeError, TypeError) as e:
        p.error(str(e))


if __name__ == "__main__":
    main()
