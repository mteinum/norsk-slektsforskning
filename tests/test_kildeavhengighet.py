import json
import runpy
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MOD = runpy.run_path(str(ROOT / "scripts/kildeavhengighet.py"))


class Tester(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((ROOT / "examples/kildeavhengighet.json").read_text(encoding="utf-8"))
        self.run_case = MOD["analyser"]

    def test_transitiv(self):
        r = self.run_case(self.data)
        self.assertEqual(r["grupper"], {"A": ["A", "B", "C"]})
        self.assertEqual(r["uten"]["A"], [])
        self.assertEqual(r["uavklart"], ["D"])

    def test_flere(self):
        self.data["kilder"].extend([{"id": "E", "original": True}, {"id": "F", "fra": ["E", "C"]}])
        self.assertEqual(self.run_case(self.data)["uten"]["A"], ["E", "F"])

    def test_sirkel(self):
        self.data["kilder"][0] = {"id": "A", "fra": ["C"]}
        with self.assertRaises(ValueError):
            self.run_case(self.data)
