"""Kjør slektskontroller lokalt på en betrodd personer.py eller en JSON-eksport."""
import argparse
from collections import Counter
import contextlib
import io
import json
import os
from pathlib import Path
import runpy
import sys
import tempfile


def les(sti):
    if sti.suffix == ".json":
        data = json.loads(sti.read_text(encoding="utf-8"))
        return {"P": data} if isinstance(data, list) else data
    # Enkelte eldre personer.py skriver en relativ HTML-fil ved import.
    fil, her = sti.resolve(), Path.cwd()
    with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
        try:
            os.chdir(tmp)
            return runpy.run_path(str(fil))
        finally:
            os.chdir(her)


def valider(data):
    if not isinstance(data, dict) or not isinstance(data.get("P"), list) or not data["P"]:
        raise ValueError("Forventet en ikke-tom personliste P")
    sett = set()
    for p in data["P"]:
        nr = p["nr"]
        if type(nr) is not int or nr < 1 or nr in sett:
            raise ValueError("Ugyldig eller gjentatt nr i P")
        sett.add(nr)
        if not isinstance(p.get("hendelser", []), list):
            raise ValueError(f"Ugyldig hendelsesliste for nr. {nr}")
        for i, h in enumerate(p.get("hendelser", []), 1):
            if (not isinstance(h, (list, tuple)) or len(h) < 5
                    or not all(isinstance(x, str) for x in h[:3])
                    or not isinstance(h[3], (str, type(None))) or h[4] not in ("S", "B", "T")):
                raise ValueError(f"Ugyldig hendelse nr. {nr}/H{i}")


def alle():
    import kronologikontroll
    import kildekonsistens
    import beviskonsistens
    return {"kronologi": kronologikontroll.kontroller, "kilder": kildekonsistens.kontroller,
            "bevis": beviskonsistens.kontroller}


def sjekk(data, rapporter=(), kontroller=None):
    valider(data)
    kontroller = kontroller or alle()
    funn = [dict(kontroll=navn, **rad) for navn, kontroll in kontroller.items()
            for rad in kontroll(data, rapporter)]
    return dict(personer=len(data["P"]), kontroller=list(kontroller),
                antall=Counter(f["klasse"] for f in funn), funn=funn)


def kjør(kontroller):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--personer", type=Path, default=Path("kode/personer.py"))
    ap.add_argument("--format", choices=("tekst", "json"), default="tekst")
    ap.add_argument("--streng", action="store_true", help="Gi også returkode 1 ved avvik og manuelle funn")
    if "bevis" in kontroller:
        ap.add_argument("--rapport", type=Path, action="append", default=[],
                        help="Markdown med vurderingsmarkører eller JSON-liste. Kan gjentas.")
    a = ap.parse_args()
    try:
        data = les(a.personer)
        resultat = sjekk(data, getattr(a, "rapport", []), kontroller)
        funn = resultat["funn"]
    except (OSError, SyntaxError, ValueError, TypeError, KeyError, AttributeError, IndexError) as e:
        ap.error(str(e))
    antall = resultat["antall"]
    if a.format == "json":
        print(json.dumps(resultat, ensure_ascii=False, indent=2))
    else:
        print(f"{len(data['P'])} personer. {len(funn)} funn. Kontroller: {', '.join(kontroller)}")
        for f in funn:
            print(f"{f['klasse']} [{f['kode']}] {f['sted']} – {f['tekst']}")
    return int(bool(antall["feil"] or (a.streng and funn)))


def funn(kode, sted, tekst, klasse="avvik"):
    return dict(kode=kode, sted=sted, tekst=tekst, klasse=klasse)


if __name__ == "__main__":
    sys.exit(kjør(alle()))
