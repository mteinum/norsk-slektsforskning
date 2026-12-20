"""Beregn dekning per kilde, serie og forskningsspørsmål fra en lokal JSON-logg."""
import argparse
import json
from pathlib import Path

TILSTANDER = ("original", "sperret", "defekt", "transkripsjon", "ulest")


def rapport(logg):
    if not isinstance(logg, list):
        raise ValueError("Forventer liste")
    sett = set()
    for bok in logg:
        nøkler = ("kilde", "serie", "spørsmål", "enhet")
        nøkkel = tuple(bok[k] for k in nøkler)
        if not all(isinstance(x, str) and x.strip() for x in nøkkel):
            raise ValueError("Tom nøkkel")
        if nøkkel in sett or bok["enhet"] not in ("bilde", "side"):
            raise ValueError("Duplikat eller ukjent enhet")
        sett.add(nøkkel)
        start, slutt = bok["fra"], bok["til"]
        tall = {start, slutt + 1}
        intervaller = []
        for a, b, status in [(start, slutt, "ulest"), *bok["logg"]]:
            if type(a) is not int or type(b) is not int or not 1 <= start <= a <= b <= slutt:
                raise ValueError("Ugyldig intervall")
            if status not in TILSTANDER:
                raise ValueError("Ukjent status")
            tall.update((a, b + 1))
            intervaller.append((a, b, status))
        # Del bare ved intervallgrenser. En senere sperre opphever ikke en lesning.
        grenser = sorted(tall)
        deler = []
        for a, etter in zip(grenser, grenser[1:]):
            status = min((s for x, y, s in intervaller if x <= a <= y),
                         key=TILSTANDER.index)
            if deler and deler[-1][2] == status:
                deler[-1][1] = etter - 1
            else:
                deler.append([a, etter - 1, status])
        lest = sum(b - a + 1 for a, b, s in deler if s == "original")
        antall = slutt - start + 1
        yield dict(zip(nøkler, nøkkel), lest=lest, antall=antall,
                   prosent=round(100 * lest / antall, 2), intervaller=deler)


def vis(logg, modus):
    for rad in rapport(logg):
        if modus == "rapport":
            yield rad
            continue
        for a, b, s in rad.pop("intervaller"):
            if s == "original" or (modus == "neste" and s in ("sperret", "defekt")):
                continue
            yield dict(rad, fra=a, til=b, status=s)
            if modus == "neste":
                return


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("fil", type=Path)
    valg = p.add_mutually_exclusive_group()
    for flagg, navn in [("rapport", "rapport"), ("hull", "hull"), ("neste-oppdrag", "neste")]:
        valg.add_argument("--" + flagg, dest="modus", action="store_const", const=navn)
    try:
        args = p.parse_args()
        logg = json.loads(args.fil.read_text(encoding="utf-8"))
        print(json.dumps(list(vis(logg, args.modus or "rapport")), ensure_ascii=False, indent=2))
    except (OSError, ValueError, TypeError, KeyError) as e:
        p.error(str(e))


if __name__ == "__main__":
    main()
