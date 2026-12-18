#!/usr/bin/env python3
"""Lag en liten oppdragspakke til en spesialistagent, og klargjør bilder for blindlesning.

  oppdragspakke.py ny DIR --sporsmal "…" [--agent paleographer] [--avgrensning "…"]
  oppdragspakke.py bilde DIR KILDE.jpg [--utsnitt BxH+X+Y] [--cache CACHEDIR --nokkel N]
  oppdragspakke.py kilde DIR --id SRC-000123 [--referanse "…"] [--url U] [--cache-nokkel N]
  oppdragspakke.py observasjon DIR --tekst "…" [--event EVT-000045] [--kilde SRC-…]

Struktur:
  DIR/oppdrag.md  kilder.json  observasjoner.json  bilder/  transkripsjoner/  resultater/
  DIR/.fasit/     (ikke for agenten) kobling mellom nøytrale bildenavn og kilde/cache-nøkkel

Blindlesning: `bilde` lager nøytrale filer i bilder/:
  side-N.jpg            lenke (symlink) til originalen, ikke en kopi
  utsnitt-N.jpg         beskåret (hvis --utsnitt)
  utsnitt-N-2x.jpg      forstørret 2× (Lanczos)
  utsnitt-N-kontrast.jpg  normalisert kontrast
Originalen endres aldri. Krever ImageMagick (`magick`) for utsnitt og forstørrelse.
Gi aldri en blind paleograf innholdet i transkripsjoner/ eller .fasit/.
"""
import argparse, json, os, shutil, subprocess, sys


def _json(p, standard):
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else standard


def _skriv(p, data):
    with open(p, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.write("\n")


def ny(d, spørsmål, agent="", avgrensning=""):
    for u in ("bilder", "transkripsjoner", "resultater", ".fasit"):
        os.makedirs(os.path.join(d, u), exist_ok=True)
    with open(os.path.join(d, "oppdrag.md"), "w", encoding="utf-8") as f:
        f.write(f"# Oppdrag\n\n**Agent:** {agent or '–'}\n\n**Spørsmål:** {spørsmål}\n\n"
                f"**Avgrensning:** {avgrensning or '–'}\n\n**Lever:** resultat i standardformatet "
                f"(research-protocol.md) i `resultater/` eller som svar.\n")
    for fil, std in (("kilder.json", []), ("observasjoner.json", [])):
        if not os.path.exists(os.path.join(d, fil)):
            _skriv(os.path.join(d, fil), std)
    return d


def _neste(d):
    n = 1
    while os.path.exists(os.path.join(d, "bilder", f"side-{n}.jpg")):
        n += 1
    return n


def bilde(d, kilde, utsnitt=None, cache=None, nøkkel=None):
    kilde = os.path.abspath(kilde)
    if cache and nøkkel:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import kildecache
        sti = kildecache.finn(cache, nøkkel) or kildecache.legg(cache, kilde, nøkkel)
        kilde = os.path.abspath(sti)
    n = _neste(d)
    b = os.path.join(d, "bilder")
    side = os.path.join(b, f"side-{n}.jpg")
    os.symlink(kilde, side)
    laget = [side]
    if utsnitt:
        u = os.path.join(b, f"utsnitt-{n}.jpg")
        subprocess.run(["magick", kilde, "-crop", utsnitt, "+repage", u], check=True)
        subprocess.run(["magick", u, "-filter", "Lanczos", "-resize", "200%", os.path.join(b, f"utsnitt-{n}-2x.jpg")], check=True)
        subprocess.run(["magick", u, "-colorspace", "Gray", "-normalize", "-sharpen", "0x1", os.path.join(b, f"utsnitt-{n}-kontrast.jpg")], check=True)
        laget += [u, os.path.join(b, f"utsnitt-{n}-2x.jpg"), os.path.join(b, f"utsnitt-{n}-kontrast.jpg")]
    fasit = _json(os.path.join(d, ".fasit", "bilder.json"), {})
    fasit[f"side-{n}"] = {"original": kilde, "cache_nokkel": nøkkel or "", "utsnitt": utsnitt or ""}
    _skriv(os.path.join(d, ".fasit", "bilder.json"), fasit)
    return laget


def legg_til(d, fil, post):
    p = os.path.join(d, fil)
    data = _json(p, [])
    data.append(post)
    _skriv(p, data)


def tilgjengelig(cache, nøkkel):
    """Del verifiserte nøkler, aldri private filstier eller identifiserende merknader."""
    from pathlib import Path
    import hashlib
    rot = Path(cache).resolve()
    resultat = []
    for navn, post in _json(rot / "index.json", {}).items():
        if navn != nøkkel and not navn.startswith(nøkkel + "/"):
            continue
        fil = (rot / post["fil"]).resolve()
        if rot not in fil.parents or not fil.is_file():
            raise ValueError("Manglende eller ugyldig cachefil")
        with fil.open("rb") as f:
            h = hashlib.sha256()
            for bit in iter(lambda: f.read(65536), b""):
                h.update(bit)
        if h.hexdigest() != post["sha256"]:
            raise ValueError("Cachefilen har endret seg")
        resultat.append(navn)
    return sorted(resultat)


def main(argv=None):
    a = argparse.ArgumentParser()
    s = a.add_subparsers(dest="k", required=True)
    x = s.add_parser("ny"); x.add_argument("dir"); x.add_argument("--sporsmal", required=True)
    x.add_argument("--agent", default=""); x.add_argument("--avgrensning", default="")
    x = s.add_parser("bilde"); x.add_argument("dir"); x.add_argument("kilde"); x.add_argument("--utsnitt")
    x.add_argument("--cache"); x.add_argument("--nokkel")
    x = s.add_parser("kilde"); x.add_argument("dir"); x.add_argument("--id", required=True)
    x.add_argument("--referanse", default=""); x.add_argument("--url", default=""); x.add_argument("--cache-nokkel", default="")
    x.add_argument("--cache", help="List verifiserte nøkler i vanlig oppdragspakke")
    x = s.add_parser("observasjon"); x.add_argument("dir"); x.add_argument("--tekst", required=True)
    x.add_argument("--event", default=""); x.add_argument("--kilde", default="")
    v = a.parse_args(argv)
    if v.k == "ny":
        print(ny(v.dir, v.sporsmal, v.agent, v.avgrensning))
    elif v.k == "bilde":
        print("\n".join(bilde(v.dir, v.kilde, v.utsnitt, v.cache, v.nokkel)))
    elif v.k == "kilde":
        rad = {"source_id": v.id, "referanse": v.referanse, "url": v.url, "cache_nokkel": v.cache_nokkel}
        if v.cache:
            with open(os.path.join(v.dir, "oppdrag.md"), encoding="utf-8") as f:
                if "paleographer" in f.read().casefold():
                    a.error("Kildeliste skal ikke følge blindleser")
            if not v.cache_nokkel.strip("/ "):
                a.error("Oppgi --cache-nokkel")
            rad["tilgjengelig"] = tilgjengelig(v.cache, v.cache_nokkel.rstrip("/"))
        legg_til(v.dir, "kilder.json", rad)
    else:
        legg_til(v.dir, "observasjoner.json", {"event_id": v.event, "source_id": v.kilde, "tekst": v.tekst})
    return 0


if __name__ == "__main__":
    sys.exit(main())
