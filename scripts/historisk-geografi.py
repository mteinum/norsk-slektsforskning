"""Finn mulige arkivskapere for et sted i et bestemt år."""
import argparse
import json
from pathlib import Path
import unicodedata

REGISTER = Path(__file__).resolve().parents[1] / "references/nordnorge.json"
SERIER = {
    "fodsel": ["døpte", "fødselsmeldinger", "dødfødte"],
    "vielse": ["lysning", "viede"],
    "dod": ["døde og begravede"],
    "flytting": ["innflyttede", "utflyttede"],
    "skifte": ["skifteprotokoll", "dødsfallsprotokoll"],
    "eiendom": ["matrikkel", "panteregister", "pantebok"],
}


def norm(s):
    return unicodedata.normalize("NFC", s.strip().casefold())


def finn(data, sted, aar, hendelse, fylke=None):
    if data["versjon"] != 1:
        raise ValueError("Ukjent registerversjon")
    treff = []
    for rad in data["steder"]:
        if fylke and norm(fylke) != rad["fylke"]:
            continue
        if norm(sted) not in map(norm, rad["navn"]) or not rad["fra"] <= aar <= rad["til"]:
            continue
        treff.append(dict(rad, kilde=data["kilder"][rad["fylke"]]))
    sivile = [r for r in data.get("sivile", [])
              if (not fylke or norm(fylke) == r["fylke"])
              and norm(sted) in map(norm, r["navn"]) and r["fra"] <= aar <= r["til"]]
    råd = []
    if len(treff) != 1 or any(r["grad"] == "kontroller" for r in treff):
        råd.append("Uavklart. Kontroller fylke, grend og grenser i hendelsesåret.")
    if hendelse == "fodsel":
        råd.append("Avklar lege- og jordmordistrikt særskilt. Sjekk sene meldinger.")
    if hendelse in ("skifte", "eiendom"):
        råd.append("Avklar tinglag og sorenskriveri separat fra kirkelig tilhørighet.")
    if hendelse == "eiendom":
        råd.append("Les kolonneoverskriftene. Krev kilde for overgang fra matr.nr. til gnr.")
    return {"kirkelige_spor": treff, "sivile_spor": sivile, "lister": SERIER[hendelse], "råd": råd,
            "navnekilde_tana": data.get("navnekilde")}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--sted", required=True)
    p.add_argument("--aar", required=True, type=int)
    p.add_argument("--fylke")
    p.add_argument("--hendelse", choices=SERIER, default="fodsel")
    p.add_argument("--register", type=Path, default=REGISTER)
    a = p.parse_args()
    try:
        data = json.loads(a.register.read_text(encoding="utf-8"))
        print(json.dumps(finn(data, a.sted, a.aar, a.hendelse, a.fylke),
                         ensure_ascii=False, indent=2))
    except (KeyError, TypeError, ValueError, OSError, AttributeError) as e:
        p.error(str(e))


if __name__ == "__main__":
    main()
