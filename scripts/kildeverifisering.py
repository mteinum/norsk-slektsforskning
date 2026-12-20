"""Sammenhold henvisninger, metadata og lokale bilder. Nett er eksplisitt."""
import argparse
import hashlib
import json
from pathlib import Path
import re

import arkivbilde


def kontroller(data, rot, valgt=None, nett=False):
    funn, sett = [], {}
    rader = [r for r in data["poster"] if valgt is None or str(r["kilde_id"]) == valgt]
    if not rader or (nett and len(rader) != 1):
        raise ValueError("Velg én post for nett eller sjekk kilde-ID")

    def grupper(nøkkel, verdi, feil):
        if sett.setdefault(nøkkel, verdi) != verdi:
            feil.append(nøkkel[0])

    for r in rader:
        k, n = str(r["kilde_id"]), r["visningsnummer"]
        if not re.fullmatch("[0-9]+", k) or type(n) is not int or n < 1:
            raise ValueError("Ugyldig kilde eller visningsnummer")
        feil = []
        indeks = r["manifest_indeks"]
        if type(indeks) is not int or indeks != n - 1:
            feil.append("indeks")
        url = f"https://media.digitalarkivet.no/view/{k}/{n}"
        if r.get("url", url) != url:
            feil.append("lenke")
        bok = data["katalog"][k]
        meta = bok.get("bilder", {}).get(str(n), {})
        for kilde, felt in [(bok, "boktype"), (bok, "signatur"), (meta, "trykt_side"), (meta, "bilde_id")]:
            if not kilde.get(felt) or r.get(felt) != kilde[felt]:
                feil.append(felt)
        if "manifest" in bok:
            manifest = json.loads((rot / bok["manifest"]).read_text(encoding="utf-8"))
            if n > len(manifest["images"]) or manifest["images"][n-1].split("/")[-1] != r.get("bilde_id"):
                feil.append("manifest")
        if nett:
            side = arkivbilde.hent(url).decode("utf-8", "replace")
            if arkivbilde.bildeurl(side).split("/")[-1] != r.get("bilde_id"):
                feil.append("bilde-ID fra nett")
        if "innførsel" in r:
            grupper(("ulik henvisning", k, r["innførsel"]), n, feil)
        if "hendelse" in r:
            grupper(("vurder felles opphav", r["hendelse"]), k, feil)
        if r.get("fil"):
            rå = (rot / r["fil"]).read_bytes()
            sha = hashlib.sha256(rå).hexdigest()
            if sha != r.get("sha256"):
                feil.append("kontrollsum")
            if not (rå.startswith(b"\xff\xd8\xff") and rå.endswith(b"\xff\xd9")
                    or rå.startswith(b"\x89PNG\r\n\x1a\n") and rå.endswith(b"IEND\xae\x42\x60\x82")):
                feil.append("ukjent eller ufullstendig bilde")
            if sha in data.get("plassholdere", []):
                feil.append("kjent plassholder")
            grupper(("identisk fil på ulike oppslag", sha), (k, n), feil)
        else:
            feil.append("mangler lokal fil")
        if r.get("original_lest") is not True:
            feil.append("visuell kontroll gjenstår")
        funn.append({"url": url, "avvik": feil})
    return funn


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("register", type=Path)
    utvalg = p.add_mutually_exclusive_group()
    utvalg.add_argument("--kilde")
    utvalg.add_argument("--alle", action="store_true")
    modus = p.add_mutually_exclusive_group()
    modus.add_argument("--offline", action="store_true")
    modus.add_argument("--metadata", action="store_true", help="Slå opp én visning på nett")
    a = p.parse_args()
    try:
        data = json.loads(a.register.read_text(encoding="utf-8"))
        r = kontroller(data, a.register.parent, a.kilde, a.metadata)
        print(json.dumps(r, indent=2, ensure_ascii=False))
        return int(any(post["avvik"] for post in r))
    except (ValueError, OSError, TypeError, KeyError, AttributeError) as e:
        p.error(str(e))


if __name__ == "__main__":
    raise SystemExit(main())
