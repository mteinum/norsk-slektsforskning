"""Kontroller både Git-indeksen og arbeidskopien uten å logge private filnavn."""
import datetime
import hashlib
from pathlib import Path
import re
import subprocess
import unittest

ROT = Path(__file__).resolve().parents[1]
MANIFEST = "privat/MANIFEST.md"


def git(*args):
    r = subprocess.run(["git", "-C", str(ROT), *args], capture_output=True)
    if r.returncode:
        raise ValueError("Git-kontroll feilet. Sjekk repo og regelen privat/ i .gitignore.")
    return r.stdout


def les_manifest(data):
    rader = {}
    for n, linje in enumerate(data.decode("utf-8").splitlines(), 1):
        if not linje.strip().startswith("|"):
            continue
        felt = [c.strip().strip("`") for c in linje.strip().strip("|").split("|")]
        if felt[0].casefold() in ("sti", "fil", "filsti") or all(re.fullmatch("[-:]+", c) for c in felt):
            continue
        if len(felt) != 4:
            raise ValueError(f"Feil antall felt i manifestlinje {n}")
        sti, sha, dato, kategori = felt
        if (not sti.startswith("privat/") or sti == MANIFEST or sti in rader
                or any(x in ("", ".", "..") for x in sti.split("/"))
                or not re.fullmatch("[0-9a-f]{64}", sha) or not kategori):
            raise ValueError(f"Ugyldig eller gjentatt rad i manifestlinje {n}")
        try:
            datetime.date.fromisoformat(dato)
        except ValueError:
            raise ValueError(f"Ugyldig dato i manifestlinje {n}") from None
        rader[sti] = sha
    return rader


def kontroller():
    git("check-ignore", "--no-index", "-q", "privat/ny fil.txt")
    indeks = {}
    for post in git("ls-files", "--stage", "-z", "--", "privat").split(b"\0"):
        if not post:
            continue
        info, sti = post.split(b"\t", 1)
        modus, objekt, steg = info.split()
        if modus not in (b"100644", b"100755") or steg != b"0":
            raise ValueError("Symlenke, undermodul eller uløst konflikt i privat/")
        indeks[sti.decode("utf-8")] = objekt.decode("ascii")
    if not indeks:
        return
    if MANIFEST not in indeks:
        raise ValueError("Private filer i Git-indeksen uten sporet manifest")
    for sti in indeks:
        fil = ROT
        for delsti in sti.split("/"):
            fil = fil / delsti
            if fil.is_symlink():
                raise ValueError("Symlenke i privat sti")
        if not fil.is_file():
            raise ValueError("Sporet privat fil mangler")
    data = git("cat-file", "blob", indeks.pop(MANIFEST))
    if data != (ROT / MANIFEST).read_bytes():
        raise ValueError("Manifestet i arbeidskopien avviker fra Git-indeksen")
    rader = les_manifest(data)
    if rader.keys() != indeks.keys():
        raise ValueError("Manifest og Git-indeks har ulike private filer")
    for sti, objekt in indeks.items():
        if hashlib.sha256(git("cat-file", "blob", objekt)).hexdigest() != rader[sti]:
            raise ValueError("Indeksert innhold avviker fra godkjent SHA-256")
        with (ROT / sti).open("rb") as f:
            h = hashlib.sha256()
            for blokk in iter(lambda: f.read(1024 * 1024), b""):
                h.update(blokk)
        if h.hexdigest() != rader[sti]:
            raise ValueError("Privat arbeidskopi avviker fra godkjent SHA-256")


class Personvern(unittest.TestCase):
    def test_privatområde(self):
        try:
            kontroller()
        except (OSError, UnicodeError):
            self.fail("Kunne ikke lese privat fil eller Git-indeks")
        except ValueError as feil:
            self.fail(str(feil))
