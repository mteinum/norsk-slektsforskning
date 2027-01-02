#!/usr/bin/env python3
"""Hent én åpen JPEG fra Digitalarkivet eller lag ett lokalt utsnitt."""
import argparse
import json
import os
from pathlib import Path
import re
import runpy
import subprocess
import sys
import tempfile


def fil(rot, mappe, navn, endelse):
    if not re.fullmatch(r"[\w-]+\." + endelse, navn):
        raise ValueError("Bruk et enkelt filnavn med riktig endelse.")
    sti = rot / mappe / navn
    if sti.parent.is_symlink() or sti.is_symlink():
        raise ValueError("Symbolsk lenke er ikke tillatt.")
    return sti


def kjør(a):
    if a.valg == "hent":
        bilde = runpy.run_path(str(Path(__file__).with_name("arkivbilde.py")))
        with bilde["bildeko"]():
            return utfør(a, bilde)
    return utfør(a)


def utfør(a, bilde=None):
    rot = a.prosjekt
    if not rot.is_absolute() or rot.resolve() != rot or Path.cwd() != rot:
        raise ValueError("Kjør fra prosjektroten med absolutt prosjektsti.")
    hent = a.valg == "hent"
    mål = fil(rot, "kildecache" if hent else "utsnitt", a.ut, "jpg")
    if mål.exists():
        raise ValueError("Utfilen finnes allerede.")
    mål.parent.mkdir(mode=0o700, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=mål.parent) as tmp:
        ut = Path(tmp) / "resultat.jpg"
        if hent:
            manifest = fil(rot, "kildecache", a.manifest, "json")
            if not 1 <= a.bredde <= 8000:
                raise ValueError("Velg bredde 1–8000.")
            url = bilde["ny_url"](json.loads(manifest.read_text(encoding="utf-8")), a.indeks, a.bredde)
            sha = bilde["lagre"](bilde["hent"](url), ut, "ny")
            resultat = {"indeks": a.indeks, "bildenummer": a.indeks + 1,
                        "fil_id": url.split("/image/")[1].split("/")[0], "sha256": sha}
        else:
            kilde = fil(rot, "kildecache", a.bilde, "jpg")
            if not re.fullmatch(r"[1-9]\d{0,4}x[1-9]\d{0,4}\+\d{1,5}\+\d{1,5}", a.utsnitt):
                raise ValueError("Bruk BREDDExHØYDE+X+Y uten mellomrom.")
            with kilde.open("rb") as inn, ut.open("xb") as utfil:
                subprocess.run(["magick", "jpeg:-", "-crop", a.utsnitt, "+repage", "jpeg:-"],
                               stdin=inn, stdout=utfil, check=True, timeout=60)
            resultat = {"utsnitt": a.utsnitt}
        ut.chmod(0o600)
        os.link(ut, mål)
    if hent:
        bilde["logg_bilde"](url, "ny", a.indeks + 1, sha)
    print(json.dumps(dict(resultat, fil=a.ut), ensure_ascii=False))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("prosjekt", type=Path)
    valg = p.add_subparsers(dest="valg", required=True)
    h = valg.add_parser("hent")
    h.add_argument("manifest")
    h.add_argument("indeks", type=int)
    h.add_argument("bredde", type=int)
    h.add_argument("ut")
    u = valg.add_parser("utsnitt")
    u.add_argument("bilde")
    u.add_argument("utsnitt")
    u.add_argument("ut")
    try:
        kjør(p.parse_args())
    except (OSError, ValueError, KeyError, TypeError, IndexError, subprocess.SubprocessError) as e:
        sys.exit(f"Stopp: {e}")
