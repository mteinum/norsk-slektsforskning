"""Lag søkelenker og filtrer lokale katalogposter for sjeleregistre."""
import argparse
import json
import re
from pathlib import Path
from urllib.parse import urlencode

ORD = ("sjeleregister", "sjæleregister", "sjeleregisteret", "designation",
       "fortegnelse", "mandtal", "mandtalsregister", "manntall")


def sok(steder, fra, til, katalog=None):
    if not steder or not all(s.strip() for s in steder) or not 1 <= fra <= til <= 9999:
        raise ValueError("Angi sted og gyldig tidsrom")
    steder = list(dict.fromkeys(s.strip() for s in steder))
    lenker = ["https://www.digitalarkivet.no/search/sources?" +
              urlencode({"s": f"{sted} {ordet}"}) for sted in steder for ordet in ORD]
    treff = []
    if katalog is not None:
        if not isinstance(katalog, list):
            raise ValueError("Katalog skal være en liste")
        for rad in katalog:
            start, slutt = rad["fra"], rad["til"]
            if type(start) != int or type(slutt) != int or start > slutt:
                raise ValueError("Ugyldig katalogperiode")
            if slutt < fra or til < start:
                continue
            if rad["sted"].strip().casefold() not in {s.casefold() for s in steder}:
                continue
            tittel = rad["tittel"].casefold()
            direkte = re.search(r"sj[æe]le?regist", tittel)
            if direkte or any(ordet in tittel for ordet in ORD):
                treff.append(dict(rad, grunn="titteltreff" if direkte else "kontroller innhold"))
    return {"periode": [fra, til], "kildesøk": lenker,
            "lokale_kandidater": treff if katalog is not None else None}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("sted", nargs="+")
    p.add_argument("--fra", type=int, required=True)
    p.add_argument("--til", type=int, required=True)
    p.add_argument("--katalog", type=Path)
    a = p.parse_args()
    try:
        data = json.loads(a.katalog.read_text(encoding="utf-8")) if a.katalog else None
        print(json.dumps(sok(a.sted, a.fra, a.til, data), ensure_ascii=False, indent=2))
    except (ValueError, KeyError, TypeError, AttributeError, OSError) as e:
        p.error(str(e))


if __name__ == "__main__":
    main()
