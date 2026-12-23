import json
import runpy
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MOD = runpy.run_path(str(ROOT / "scripts/personidentitet.py"))


class Tester(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((ROOT / "examples/personidentitet.json").read_text(encoding="utf-8"))
        self.run_case = MOD["analyser"]

    def test_variant(self):
        r = self.run_case(self.data)
        self.assertEqual(r["prioriter"], ["far", "født"])
        self.assertEqual(r["felt"][-1]["status"], "mulig variant")

    def test_lokale(self):
        for p, n in zip(self.data["kandidater"], ["Øvingsby", "Harjoituskylä"]):
            p["felt"]["gård"] = [n, "K3"]
        r = self.run_case(self.data)
        self.assertNotIn("gård", r["prioriter"])

    def test_identisk_id(self):
        self.data["kandidater"][1]["id"] = "A"
        with self.assertRaises(ValueError):
            self.run_case(self.data)
