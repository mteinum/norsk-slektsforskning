"""Planlegg oppslag i maritime kilder uten å sende personopplysninger."""
import argparse
import json
from urllib.parse import urlencode


def plan(distrikt, fra, til, patent=None, skip=None, militaer=False):
    if not distrikt.strip() or not 1 <= fra <= til <= 9999:
        raise ValueError("Kontroller distrikt og år")
    if any(v is not None and not v.strip() for v in (patent, skip)):
        raise ValueError("Tomt patentnummer eller skipsnavn")
    sivilt = ["annotasjonsrulle", "hovedrulle", "mønstringsprotokoll",
              "sjømannskontor", "skipperprotokoll", "styrmannsprotokoll"]
    militært = ["sjølegd", "sjøinnrullering", "sjømilitær rulle"]
    serier = militært + sivilt if militaer else sivilt + militært
    if skip:
        serier.insert(0, "mannskapsliste")
    arbeid = []
    if patent:
        arbeid.append(f"Slå opp {patent} i riktig distrikt og rulletype. Følg henvisninger begge veier.")
    if skip:
        arbeid.append(f"Skill {skip} fra navnelike fartøy ved havn, skipper og dato.")
    arbeid.extend(["Kontroller fødested og alder mot rullen. Noter overføring og nytt nummer.",
                   "Sammenhold på- og avmønstring med skipets mannskapsliste. Marker åpne reiser."])
    return {"periode": [fra, til], "kontroller": arbeid,
            "katalog": {s: "https://www.digitalarkivet.no/search/sources?" +
                        urlencode({"s": f"{distrikt} {s}"}) for s in serier}}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("distrikt")
    p.add_argument("fra", type=int)
    p.add_argument("til", type=int)
    p.add_argument("--patent")
    p.add_argument("--skip")
    p.add_argument("--militaer", action="store_true")
    try:
        print(json.dumps(plan(**vars(p.parse_args())), ensure_ascii=False, indent=2))
    except ValueError as e:
        p.error(str(e))
