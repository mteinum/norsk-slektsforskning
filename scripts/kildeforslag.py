"""Ranger mulige neste oppslag fra lokale personprofiler og lesestatus."""
import argparse
import json
from pathlib import Path
import re

TELLINGER = (1801, 1865, 1875, 1891, 1900, 1910, 1920)
TILTAK = {
    "delvis": (4, "Fortsett med uleste intervaller. Sjekk sperrer først."),
    "avskrift": (5, "Kontroller avskriften mot originalen."),
    "ulest": (2, "Åpne det planlagte utvalget."),
    "ikke registrert": (0, "Kontroller bevaring og tidligere søk."),
    "blokkert": (-2, "Se etter parallellserie eller arkivkopi."),
}


def forslag(p):
    fra, til = p["fra"], p["til"]
    if any(type(x) != int for x in (fra, til)) or not 1 <= fra <= til <= 9999:
        raise ValueError("Oppgi et gyldig tidsrom")
    sted = p["sted"].strip()
    if not sted:
        raise ValueError("Mangler sted")
    yrke = p.get("yrke", "").casefold()
    region = p.get("fylke", "").strip().casefold()
    typer = {"kirkebok": (4, f"Kontroller prestegjeld for {sted} ved hver hendelse."),
             "skifte": (3, f"Finn rett jurisdiksjon ved siste bosted omkring {til}.")}
    år = [str(x) for x in TELLINGER if fra <= x <= til]
    if år:
        typer["folketelling"] = (5, "Aktuelle tellingsår: " + ", ".join(år))
    if fra <= 1799 and til >= 1700:
        typer["sjeleregister"] = (5, f"Undersøk bevarte menighetslister for {sted} på 1700-tallet.")
    if fra <= 1701:
        typer["regnskap og skatt"] = (5, "Prøv eldre skattelister og gårdsregnskap.")
    if re.search(r"fisker|sjømann|sjøfolk|skipper|matros|styrmann|båtsmann|sjøfar", yrke):
        typer["sjøinnrullering"] = (7, f"Avklar innrulleringsdistrikt og havn ved {sted}.")
    if re.search(r"bonde|gårdbruker|gardbrukar|husmann|leilending", yrke):
        typer["tingbok"] = (6, f"Følg bygsel og eiendom i tinglaget for {sted}.")
    if region in ("finnmark", "troms", "troms og finnmark") and fra <= 1945 and til >= 1944:
        typer["evakuering"] = (6, "Kontroller bosted i 1944–45 før søk i evakueringslister.")
    if region in ("finnmark", "troms", "nordland", "troms og finnmark"):
        typer["soknehistorikk"] = (5, f"Prøv eldre sokn og stedsnavn ved {sted} i Nord-Norge.")
    dekning = p.get("dekning", {})
    if not isinstance(dekning, dict):
        raise ValueError("dekning må være et objekt")
    for navn in dekning:
        typer.setdefault(navn, (3, "Tidligere registrert i personens kildeplan."))
    svar = []
    for navn, (vekt, grunn) in typer.items():
        status = dekning[navn]["status"] if navn in dekning else "ikke registrert"
        if status == "lest":
            continue
        tillegg, tiltak = TILTAK[status]
        svar.append(dict(type=navn, status=status, grunn=grunn, tiltak=tiltak,
                         prioritet=vekt + tillegg))
    return sorted(svar, key=lambda r: (-r["prioritet"], r["type"]))


def plan(profiler):
    if not isinstance(profiler, list):
        raise ValueError("Forventer liste")
    resultat = []
    for profil in profiler:
        if "kilder" in profil or "typer" in profil:
            raise ValueError("Beregn persondekning først eller oppgi en enkel profil")
        resultat.append({"person": profil["person"], "forslag": forslag(profil)})
    return resultat


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("fil", type=Path)
    a = p.parse_args()
    try:
        print(json.dumps(plan(json.loads(a.fil.read_text(encoding="utf-8"))),
                         ensure_ascii=False, indent=2))
    except (KeyError, OSError, ValueError, TypeError, AttributeError) as e:
        p.error(str(e))
