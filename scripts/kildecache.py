#!/usr/bin/env python3
"""Lokal kildecache: lagrer lovlig hentede originalbilder én gang, med kontrollsum og metadata.

Formål: hindre at flere agenter henter samme bilde flere ganger, og gjøre det etterprøvbart hvilken
fil en transkripsjon bygger på.

Struktur (i prosjektet, standard `kildecache/`):
  kildecache/
    index.json                    {nøkkel: {sha256, fil, arkiv, referanse, url, bildeid, hentet, merknad}}
    filer/<sha256[:2]>/<sha256>.<ext>

Nøkkel: bildeid hvis den finnes (f.eks. «8001/45» eller «C0000000_00012»), ellers url.

Bruk:
  kildecache.py DIR finn  NØKKEL                 # skriver sti hvis den finnes (exit 1 ellers)
  kildecache.py DIR legg  FIL --nokkel N [--arkiv A] [--referanse R] [--url U] [--merknad M]
  kildecache.py DIR kontroller                   # sjekker kontrollsummer
Lagre bare materiale som kan lagres lovlig (åpne arkivbilder for privat forskning). Ikke lagre
sesjonsdata, informasjonskapsler eller innloggingsbeskyttet materiale.
"""
import argparse, datetime, hashlib, json, os, shutil, sys


def _index(d):
    p = os.path.join(d, "index.json")
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {}


def _lagre_index(d, idx):
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "index.json"), "w", encoding="utf-8") as f:
        json.dump(dict(sorted(idx.items())), f, ensure_ascii=False, indent=1)
        f.write("\n")


def sha256(fil):
    h = hashlib.sha256()
    with open(fil, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def finn(d, nøkkel):
    post = _index(d).get(nøkkel)
    if not post:
        return None
    sti = os.path.join(d, post["fil"])
    return sti if os.path.exists(sti) else None


def legg(d, fil, nøkkel, arkiv="", referanse="", url="", merknad="", dato=None):
    sum_ = sha256(fil)
    ext = os.path.splitext(fil)[1].lower() or ".bin"
    rel = os.path.join("filer", sum_[:2], sum_ + ext)
    mål = os.path.join(d, rel)
    os.makedirs(os.path.dirname(mål), exist_ok=True)
    if not os.path.exists(mål):
        shutil.copyfile(fil, mål)
    idx = _index(d)
    gammel = idx.get(nøkkel)
    if gammel and gammel["sha256"] != sum_:
        raise ValueError(f"{nøkkel} finnes med annen kontrollsum ({gammel['sha256'][:12]}); bruk en ny nøkkel")
    idx[nøkkel] = {"sha256": sum_, "fil": rel, "arkiv": arkiv, "referanse": referanse, "url": url,
                   "merknad": merknad, "hentet": dato or datetime.date.today().isoformat()}
    _lagre_index(d, idx)
    return mål


def kontroller(d):
    feil = []
    for n, p in _index(d).items():
        sti = os.path.join(d, p["fil"])
        if not os.path.exists(sti):
            feil.append(f"{n}: fil mangler")
        elif sha256(sti) != p["sha256"]:
            feil.append(f"{n}: kontrollsum stemmer ikke")
    return feil


def main(argv=None):
    a = argparse.ArgumentParser()
    a.add_argument("dir")
    s = a.add_subparsers(dest="kmd", required=True)
    f = s.add_parser("finn"); f.add_argument("nokkel")
    l = s.add_parser("legg"); l.add_argument("fil"); l.add_argument("--nokkel", required=True)
    for k in ("arkiv", "referanse", "url", "merknad"):
        l.add_argument("--" + k, default="")
    s.add_parser("kontroller")
    x = a.parse_args(argv)
    if x.kmd == "finn":
        sti = finn(x.dir, x.nokkel)
        if sti:
            print(sti); return 0
        return 1
    if x.kmd == "legg":
        print(legg(x.dir, x.fil, x.nokkel, x.arkiv, x.referanse, x.url, x.merknad)); return 0
    feil = kontroller(x.dir)
    print("\n".join(feil) or "ok")
    return 1 if feil else 0


if __name__ == "__main__":
    sys.exit(main())
