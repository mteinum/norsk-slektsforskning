import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
S = ROOT / "scripts"


def modul(navn):
    return runpy.run_path(str(S / (navn + ".py")))


class Tester(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.rot = Path(d.name)

    def test_opphav(self):
        grupper = runpy.run_path(str(ROOT / "assets/latex/anetabell.py"))["opphavsgrupper"]
        a = dict(gruppe="A", kilde="X", grunn="Informant", støtter_kobling=True, uavhengig=True)
        b = dict(a, gruppe="B", støtter_kobling=False)
        self.assertEqual(grupper({"opphav":[a, dict(a, kilde="Y"), b]}), {"a"})
        self.assertFalse(grupper({"opphav":["X","Y"]}, True))
        self.assertEqual(len(grupper({"opphav":[a, dict(b, støtter_kobling=True)]})), 2)

    def test_tips(self):
        p = self.rot / "tips.csv"
        p.write_text("id,kilde,påstand\nA,T1,test\n", encoding="utf-8")
        logg = modul("forskningslogg")
        r = logg["importer"](p)
        self.assertEqual(logg["kontroller"](r), {"eksternt": 1})
        with self.assertRaises(ValueError):
            logg["kontroller"](r+r)
        r[0]["status"] = "godkjent"
        with self.assertRaises(ValueError):
            logg["kontroller"](r)

    def test_kandidat(self):
        k = modul("forskningslogg")["kontroller"]
        r = dict(type="kandidat", id="A", kilde="X", medlemmer=["A","B"], kobling="åpen")
        self.assertEqual(k([r]), {"kandidat":1})
        with self.assertRaises(ValueError):
            k([dict(r, nr=1)])

    def test_runde_uten_nye_hendelser(self):
        p = self.rot / "p.py"
        p.write_text("P=[]")
        logg = self.rot / "runde.json"
        logg.write_text(json.dumps([dict(id="T", type="blokkert", kilde="K", visning="V", årsak="403")]))
        def mål(op, *arg):
            return subprocess.check_output([sys.executable, S / "rundemaaling.py", op, self.rot / "start",
                                            "--data", p, *arg])
        mål("start")
        self.assertEqual(json.loads(mål("slutt", "--funn", logg))["loggposter"], {"blokkert":1})

    def test_tilgang(self):
        a = modul("arkivbilde")
        self.assertEqual(a["status"](403), "DENIED")
        self.assertEqual(a["status"](400), "BAD_REQUEST")
        from unittest.mock import patch
        with patch("pathlib.Path.home", return_value=self.rot), self.assertRaisesRegex(ValueError, "RESTRICTED"):
            a["bildeurl"]("Sperret bilde media.digitalarkivet.no/image/123")
        with self.assertRaises(ValueError):
            a["ny_url"]({"images":["https://example.org"]}, 0, 1500)

    def test_bevar_ved_feil(self):
        f = self.rot / "f"
        f.write_bytes(b"gammel")
        with self.assertRaises(ValueError):
            modul("arkivbilde")["lagre"](b"<html>", f, "ny")
        self.assertEqual(f.read_bytes(), b"gammel")

    def test_valg(self):
        f = modul("nettleservalg")["valgt_url"]
        u = "https://arkiv.example/side"
        d = ["arkiv.example"]
        self.assertEqual(f(u,d,lambda s:"3"), ("3",d[0]))
        self.assertIsNone(f(u,d,lambda s:"flere")[0])
        self.assertIsNone(f(u+"?secret=x", d, self.fail)[0])
        self.assertIsNone(f(u, ["annet.example"], self.fail)[0])

    def test_cache(self):
        c = modul("kildecache")
        p = self.rot / "fil"
        p.write_bytes(b"x")
        fil = c["legg"](self.rot,str(p),"arkiv/1/utsnitt")
        f = modul("oppdragspakke")["tilgjengelig"]
        self.assertEqual(f(self.rot,"arkiv/1"), ["arkiv/1/utsnitt"])
        self.assertFalse(f(self.rot,"arkiv/10"))
        Path(fil).write_bytes(b"y")
        with self.assertRaises(ValueError):
            f(self.rot,"arkiv/1")

    def test_sti(self):
        f = modul("blindlesning")["forurenset_sti"]
        self.assertTrue(f("/tmp/claude-123/scratchpad/mappe"))
        self.assertFalse(f("/tmp/les-123"))
