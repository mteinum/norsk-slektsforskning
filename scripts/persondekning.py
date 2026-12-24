"""Oppsummer lesedekning per person og kildetype i en lokal JSON-logg."""
import argparse
from collections import defaultdict
import json
from pathlib import Path

from kildedekning import rapport


def oppsummer(bøker):
    if not bøker:
        return "ikke registrert"
    if all(b["lest"] == b["antall"] for b in bøker):
        return "lest"
    if any(b["lest"] for b in bøker):
        return "delvis"
    statuser = {s for b in bøker for _, _, s in b["intervaller"]}
    if "transkripsjon" in statuser:
        return "avskrift"
    return "ulest" if "ulest" in statuser else "blokkert"


def oversikt(personer):
    if not isinstance(personer, list):
        raise ValueError("Forventer liste over personer")
    sett = set()
    resultat = []
    for p in personer:
        ident = p["person"].strip()
        if not ident or ident in sett:
            raise ValueError("Tom eller gjentatt person-ID")
        sett.add(ident)
        typer = p.get("typer", [])
        if not isinstance(typer, list):
            raise ValueError("typer må være en liste")
        grupper = defaultdict(list)
        for navn in typer:
            grupper[navn.strip().casefold()] = []
        kilder = p.get("kilder", [])
        for rad, bok in zip(rapport(kilder), kilder):
            grupper[bok["type"].strip().casefold()].append(rad)
        if "" in grupper:
            raise ValueError("Tom kildetype")
        dekning = {navn: {"status": oppsummer(bøker), "kilder": bøker}
                   for navn, bøker in sorted(grupper.items())}
        profil = {k: p[k] for k in ("fra", "til", "sted", "fylke", "yrke") if k in p}
        resultat.append(dict(profil, person=ident, dekning=dekning))
    return resultat


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("fil", type=Path)
    a = p.parse_args()
    try:
        print(json.dumps(oversikt(json.loads(a.fil.read_text(encoding="utf-8"))),
                         ensure_ascii=False, indent=2))
    except (KeyError, OSError, AttributeError, TypeError, ValueError) as e:
        p.error(str(e))
