"""Kontroller registrert sokn og prestegjeld for en liste hendelser."""
import argparse
import json
from pathlib import Path
import runpy

geo = runpy.run_path(str(Path(__file__).with_name("historisk-geografi.py")))


def kontroller(data, hendelse):
    h = hendelse
    if type(h["aar"]) != int or not 1 <= h["aar"] <= 9999 or not h["sted"].strip():
        raise ValueError("Ugyldig sted eller år")
    norm = geo["norm"]
    krav = {k: norm(h[k]) for k in ("sokn", "prestegjeld") if h.get(k)}
    spor = geo["finn"](data, h["sted"], h["aar"], h.get("hendelse", "fodsel"),
                      h.get("fylke"))["kirkelige_spor"]
    status = "ukjent" if not spor else "kontroller"
    if len(spor) == 1 and krav:
        rad = spor[0]
        valg = {"sokn": [rad["sokn"]] if rad["sokn"] else [],
                "prestegjeld": rad["prestegjeld"]}
        if rad["grad"] != "kontroller" and all(len(valg[k]) == 1 for k in krav):
            status = ("samsvar" if all(norm(valg[k][0]) == v for k, v in krav.items())
                      else "avvik")
    return {"hendelse": h, "status": status, "kandidater": spor}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("fil", type=Path)
    p.add_argument("--register", type=Path, default=geo["REGISTER"])
    a = p.parse_args()
    try:
        register = json.loads(a.register.read_text(encoding="utf-8"))
        rader = json.loads(a.fil.read_text(encoding="utf-8"))
        if not isinstance(rader, list):
            raise ValueError("Forventer liste")
        print(json.dumps([kontroller(register, h) for h in rader], ensure_ascii=False, indent=2))
    except (ValueError, KeyError, OSError, AttributeError, TypeError) as e:
        p.error(str(e))
