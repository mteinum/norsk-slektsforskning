import hashlib
from pathlib import Path
import runpy
import subprocess
import tempfile
import unittest

FIL = Path(__file__).resolve().parents[1] / "assets/prosjekt/test_personvern.py"


class Manifest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.rot = Path(tmp.name)
        self.git("init", "-q")
        (self.rot / ".gitignore").write_text("privat/\n")
        (self.rot / "privat").mkdir()
        self.fil = self.rot / "privat/ø fil.txt"
        self.fil.write_bytes(b"ok")
        self.man = self.rot / "privat/MANIFEST.md"
        self.rad = "| `privat/ø fil.txt` | " + hashlib.sha256(b"ok").hexdigest() + " | 2026-01-01 | test |\n"
        self.man.write_text(self.rad)
        self.sjekk = runpy.run_path(str(FIL))["kontroller"]
        self.sjekk.__globals__["ROT"] = self.rot

    def git(self, *args):
        subprocess.run(["git", *args], cwd=self.rot, check=True)

    def test_godkjent_og_endret(self):
        self.sjekk()
        self.git("add", "-f", "privat")
        self.sjekk()
        self.fil.write_bytes(b"ny")
        with self.assertRaises(ValueError):
            self.sjekk()
        self.git("add", "-u")
        self.fil.write_bytes(b"ok")
        with self.assertRaises(ValueError):
            self.sjekk()

    def test_duplikat_og_falsk_manifest(self):
        self.git("add", "-f", "privat")
        self.man.write_text(self.rad * 2)
        with self.assertRaises(ValueError):
            self.sjekk()
        self.git("add", "-u")
        with self.assertRaises(ValueError):
            self.sjekk()

    def test_ekstra_fil_og_symlenke(self):
        ekstra = self.rot / "privat/ny fil"
        ekstra.write_bytes(b"x")
        self.git("add", "-f", "privat")
        with self.assertRaises(ValueError):
            self.sjekk()
        ekstra.unlink()
        self.git("add", "-u")
        self.fil.unlink()
        self.fil.symlink_to(self.man)
        with self.assertRaises(ValueError):
            self.sjekk()
