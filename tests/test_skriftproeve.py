import json
import runpy
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MOD = runpy.run_path(str(ROOT / "scripts/skriftproeve.py"))


class Tester(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((ROOT / "examples/skriftproeve.json").read_text(encoding="utf-8"))
        self.run_case = MOD["analyser"]

    def test_kontroll(self):
        r = self.run_case(self.data)
        self.assertEqual(r["kontroll"][0]["feil"], [["T", "F", 90]])
        self.assertEqual(len(r["uavklart"]), 1)

    def test_lekkasje(self):
        sjekk = runpy.run_path(str(ROOT / "scripts/blindlesning.py"))["_lekkasjer"]
        self.assertFalse(sjekk(["Riber"], "Transkriber", False))
        self.assertTrue(sjekk(["Riber"], "Ri ber", False))
        self.assertTrue(sjekk(["Riber"], "Ribers.jpg"))

    def test_plansje(self):
        import tempfile
        try:
            from PIL import Image
        except ImportError:
            self.skipTest("Pillow")
        with tempfile.TemporaryDirectory() as d:
            rot = Path(d)
            Image.new("RGB", (20, 20)).save(rot / "x.png")
            for t in self.data["tegn"]:
                t["bilde"] = "x.png"
            MOD["plansje"](self.data, rot / "sak.json", rot / "ut")
            self.assertTrue((rot / "ut/leseark.pdf").read_bytes().startswith(b"%PDF"))
