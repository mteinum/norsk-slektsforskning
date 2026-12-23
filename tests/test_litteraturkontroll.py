import json
import runpy
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MOD = runpy.run_path(str(ROOT / "scripts/litteraturkontroll.py"))


class Tester(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((ROOT / "examples/litteraturkontroll.json").read_text(encoding="utf-8"))
        self.run_case = MOD["analyser"]

    def test_ocr(self):
        r = self.run_case(self.data)
        self.assertEqual(r["tidligste_lest"], {"K1": ["B"]})
        self.assertEqual(r["uleste_notemål"], ["A"])
        self.assertEqual(r["utelatt"]["B"], ["P2"])
        self.assertEqual(r["sammenfall"][0]["felles_avvik"], ["år 1752"])

    def test_delt_år(self):
        self.data["poster"][-1]["år"] = 1900
        self.assertEqual(self.run_case(self.data)["tidligste_lest"]["K1"], ["B", "C"])

    def test_manglende_tekst(self):
        self.data["poster"][-1]["tekst"] = ""
        with self.assertRaises(ValueError):
            self.run_case(self.data)
