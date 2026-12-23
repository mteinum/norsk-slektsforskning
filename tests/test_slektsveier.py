import json
import runpy
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MOD = runpy.run_path(str(ROOT / "scripts/slektsveier.py"))


class Tester(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((ROOT / "examples/slektsveier.json").read_text(encoding="utf-8"))
        self.run_case = MOD["analyser"]

    def test_alternativer(self):
        r = self.run_case(self.data)
        self.assertEqual([len(r[k]["felles"]) for k in ("grunnlag", "hel", "halv")], [1, 2, 1])
        self.assertEqual(r["hel"]["felles"][0]["avstand"], [2, 2])
        self.assertIn("A", r["grunnlag"]["mangler"])

    def test_sirkel(self):
        self.data["ledd"].append(["X", "P", "bio"])
        with self.assertRaises(ValueError):
            self.run_case(self.data)

    def test_anesammenfall(self):
        self.data["ledd"].append(["P", "B", "bio"])
        self.assertIn("X", self.run_case(self.data)["grunnlag"]["anesammenfall"][0])
