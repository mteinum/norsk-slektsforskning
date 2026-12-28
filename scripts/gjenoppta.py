"""Lag leseliste fra et kontrollpunkt eller en oppdatert oppdragsplan."""
import argparse
import json
from pathlib import Path
import runpy


def rest(j):
    start, slutt = j["fra"], j["til"]
    neste = start
    for a, b in sorted(j.get("lest", [])):
        if type(a) is not int or type(b) is not int or not start <= a <= b <= slutt:
            raise ValueError("Ugyldig leseintervall")
        if neste < a:
            yield [neste, a - 1]
        neste = max(neste, b + 1)
    if neste <= slutt:
        yield [neste, slutt]


def fortsett(data, avsluttet=()):
    if "plan" in data:
        if data.get("versjon") != 1:
            raise ValueError("Ukjent kontrollpunkt")
        data = data["plan"]
    status = runpy.run_path(str(Path(__file__).with_name("forskningsleder.py")))["analyser"](data)
    if status["konflikt"] or status["over_grense"]:
        raise ValueError("Avklar oppdragskonflikt før videreføring")
    kjent = {j["id"] for j in data["oppdrag"] if j["status"] in ("aktiv", "venter")}
    if set(avsluttet) - kjent:
        raise ValueError("Ukjent eller inaktivt oppdrag")
    for j in data["oppdrag"]:
        if j["id"] not in kjent:
            continue
        hull = list(rest(j))
        if not hull:
            tiltak = "kontroller levering"
        elif j["id"] in status["stopp"]:
            tiltak = "stopp ved budsjett"
        elif j["id"] not in avsluttet:
            tiltak = "sjekk agentstatus"
        else:
            tiltak = "fortsett i samme reservasjon"
        yield dict(id=j["id"], agent=j["agent"], agent_id=j.get("agent_id"),
                   serie=j["serie"], arbeidsfil=j.get("arbeidsfil"), neste=j.get("neste"),
                   ulest=hull, tiltak=tiltak)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("fil", type=Path)
    p.add_argument("--avsluttet", action="append", default=[], metavar="OPPDRAG")
    a = p.parse_args()
    try:
        print(json.dumps(list(fortsett(json.loads(a.fil.read_text(encoding="utf-8")),
                                      a.avsluttet)), ensure_ascii=False, indent=2))
    except (OSError, ValueError, TypeError, KeyError) as e:
        p.error(str(e))
