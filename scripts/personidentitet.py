"""Sammenlign kandidater på tvers av språk og landegrenser."""
import argparse
import json
from pathlib import Path

import runpy
import unicodedata

NAVN = runpy.run_path(str(Path(__file__).with_name("navnevarianter.py")))


def norm(s):
    if not isinstance(s, str) or not s.strip():
        raise ValueError("Tom feltverdi")
    return unicodedata.normalize("NFC", " ".join(s.casefold().split()))


def analyser(data):
    a, b = data["kandidater"]
    if not a["id"] or not b["id"] or a["id"] == b["id"]:
        raise ValueError("Bruk to forskjellige ID-er")
    rader = []
    for k in sorted(set(a["felt"]) | set(b["felt"])):
        verdier = []
        for person in (a, b):
            if k not in person["felt"]:
                verdier.append(None)
            else:
                tekst, kilde = person["felt"][k]
                norm(kilde)
                verdier.append(norm(tekst))
        x, y = verdier
        status = "avvik"
        if None in verdier:
            status = "mangler"
        elif x == y:
            status = "samsvar"
        else:
            grupper = list(data.get("varianter", {}).get(k, []))
            if k in {"navn", "fornavn", "patronym"}:
                grupper.extend(NAVN["GRUPPER"])

            def lik(u, v):
                return u == v or any({u, v} <= set(map(norm, g)) for g in grupper)

            if lik(x, y) or (k == "navn" and len(x.split()) == len(y.split())
                             and all(lik(u, v) for u, v in zip(x.split(), y.split()))):
                status = "mulig variant"
        rader.append(dict(felt=k, status=status, a=a["felt"].get(k), b=b["felt"].get(k)))
    return dict(par=[a["id"], b["id"]], felt=rader, flytting=NAVN["kjede"](data.get("flytting", {})),
                prioriter=[r["felt"] for r in rader if r["status"] in {"avvik", "mangler"}])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fil", type=Path, help="Lokal JSON-fil")
    args = parser.parse_args()
    try:
        data = json.loads(args.fil.read_text(encoding="utf-8"))
        print(json.dumps(analyser(data), ensure_ascii=False, indent=2))
    except (ValueError, KeyError, OSError, TypeError, AttributeError) as error:
        parser.error(str(error))
