"""Lokale prøver uten Claude, nettverk eller ekte arkivdata."""
import json
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

S = Path(__file__).resolve().parents[1] / "scripts"


class Prosjekt(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.rot = Path(tmp.name).resolve()
        self.lokal = self.rot / ".claude/settings.local.json"
        self.delt = self.lokal.with_name("settings.json")

    def kall(self, *args, kode=0):
        r = subprocess.run([sys.executable, S / "installer-tillatelser.py", *args,
                            "--prosjekt", self.rot], capture_output=True, text=True)
        self.assertEqual(r.returncode, kode, r.stderr + r.stdout)
        return r.stdout

    def test_skrivefrie(self):
        for valg in ([], ["plan"], ["status"], ["kontroller"]):
            self.assertIn("WebSearch", self.kall(*valg, kode=int(valg == ["kontroller"])))
        self.assertEqual(list(self.rot.iterdir()), [])

    def test_profil(self):
        self.kall("install")
        regler = json.loads(self.lokal.read_text())["permissions"]
        self.assertEqual(self.lokal.stat().st_mode & 0o777, 0o600)
        self.assertIn("WebSearch", regler["allow"])
        for v in ("hiski.genealogia.fi", "www.nb.no", "nye.digitalarkivet.no", "sok.riksarkivet.se"):
            self.assertIn(f"WebFetch(domain:{v})", regler["allow"])
        for regel in regler["allow"]:
            self.assertNotIn(regel, ["WebFetch", "Bash", "Bash(python3 *)", "Bash(curl *)"])
            for navn in ("git push", "chrome-js.sh", "installer-tillatelser", "magick ", "osascript"):
                self.assertNotIn(navn, regel)
        self.assertIn("Bash(git * push *)", regler["ask"])
        self.assertFalse(self.delt.exists())
        self.kall("kontroller")

    def test_flett_og_gjenta(self):
        self.delt.parent.mkdir()
        self.delt.write_text('{"permissions":{"deny":["Bash(git push *)","WebFetch(domain:*.nb.no)"],"allow":["WebSearch"]}}')
        original = self.delt.read_bytes()
        self.lokal.write_text('{"env":{"X":"verdi"},"permissions":{"ask":["WebFetch(domain:finna.fi)"],"deny":["Read(./.env)"],"allow":["Read(./test)"]}}')
        self.kall("install")
        data = json.loads(self.lokal.read_text())
        self.assertEqual(data["env"], {"X": "verdi"})
        p = data["permissions"]
        self.assertIn("Read(./test)", p["allow"])
        self.assertEqual(p["deny"], ["Read(./.env)"])
        self.assertNotIn("WebSearch", p["allow"])
        self.assertNotIn("WebFetch(domain:finna.fi)", p["allow"])
        self.assertNotIn("WebFetch(domain:api.nb.no)", p["allow"])
        self.assertNotIn("Bash(git push *)", p["ask"])
        før = self.lokal.stat().st_ino
        self.kall("install")
        self.kall("kontroller")
        self.assertEqual(self.lokal.stat().st_ino, før)
        self.assertEqual(self.delt.read_bytes(), original)

    def test_avvis_ugyldig(self):
        self.lokal.parent.mkdir()
        for tekst in ("{", "[]", '{"permissions":null}', '{"a":1,"a":2}', '{"permissions":{"deny":"x"}}'):
            self.lokal.write_text(tekst)
            self.kall("install", kode=2)
            self.assertEqual(self.lokal.read_text(), tekst)

    def test_lenke(self):
        self.lokal.parent.mkdir()
        self.lokal.symlink_to(self.rot / "annen")
        self.kall("install", kode=2)
        self.assertTrue(self.lokal.is_symlink())

    def test_sporet_lokal_fil(self):
        self.lokal.parent.mkdir()
        self.lokal.write_text("{}")
        subprocess.run(["git", "init", "-q"], cwd=self.rot, check=True)
        subprocess.run(["git", "add", "-f", ".claude/settings.local.json"], cwd=self.rot, check=True)
        self.kall("install", kode=2)
        self.assertEqual(self.lokal.read_text(), "{}")

    def jobb(self, *args, kode=1):
        r = subprocess.run([sys.executable, "-I", S / "arkivjobb.py", self.rot, *args],
                           cwd=self.rot, capture_output=True, text=True)
        self.assertEqual(r.returncode, kode, r.stderr)
        return r.stderr

    def test_utsnitt_og_stier(self):
        for navn in ("../fil.jpg", "/tmp/x.jpg", "x.png", "x.json", ".jpg"):
            self.assertIn("filnavn", self.jobb("utsnitt", "a.jpg", "1x1+0+0", navn))
        self.assertIn("BREDDEx", self.jobb("utsnitt", "a.jpg", "1x2+0+0;foo", "b.jpg"))
        (self.rot / "utsnitt/b.jpg").write_bytes(b"original")
        self.assertIn("allerede", self.jobb("utsnitt", "a.jpg", "1x1+0+0", "b.jpg"))
        self.assertEqual((self.rot / "utsnitt/b.jpg").read_bytes(), b"original")

    @unittest.skipUnless(shutil.which("magick"), "krever ImageMagick")
    def test_faktisk_utsnitt(self):
        (self.rot / "kildecache").mkdir()
        bilde = self.rot / "kildecache/test.jpg"
        subprocess.run(["magick", "-size", "32x32", "xc:white", bilde], check=True)
        self.jobb("utsnitt", "test.jpg", "10x12+2+3", "rad.jpg", kode=0)
        fil = self.rot / "utsnitt/rad.jpg"
        self.assertEqual(subprocess.check_output(["magick", "identify", "-format", "%wx%h", fil]), b"10x12")

    def test_bred_sperre(self):
        self.delt.parent.mkdir()
        self.delt.write_text('{"permissions":{"deny":["WebFetch","WebSearch","Bash"]}}')
        self.kall("install")
        self.assertFalse(json.loads(self.lokal.read_text())["permissions"].get("allow"))
        self.kall("kontroller")

    def test_feil_vert(self):
        (self.rot / "kildecache").mkdir()
        (self.rot / "kildecache/m.json").write_text('{"images":["https://example.org/bilde"]}')
        self.assertIn("bildevert", self.jobb("hent", "m.json", "0", "200", "x.jpg"))

    def test_lokal_henting(self):
        from argparse import Namespace
        jobb = runpy.run_path(str(S / "arkivjobb.py"))
        bilde = runpy.run_path(str(S / "arkivbilde.py"))
        bilde["hent"] = lambda url: b"\xff\xd8\xfftest\xff\xd9"
        (self.rot / "kildecache").mkdir()
        (self.rot / "kildecache/m.json").write_text('{"images":["https://nye.digitalarkivet.no/api/media-file/image/abc"]}')
        with patch("pathlib.Path.cwd", return_value=self.rot), patch("runpy.run_path", return_value=bilde), patch("builtins.print"):
            jobb["kjør"](Namespace(prosjekt=self.rot, valg="hent", manifest="m.json",
                                   indeks=0, bredde=200, ut="a.jpg"))
        self.assertEqual((self.rot / "kildecache/a.jpg").stat().st_mode & 0o777, 0o600)
