import json
import runpy
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MOD = runpy.run_path(str(ROOT / "scripts/skifteberegning.py"))


class Tester(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((ROOT / "examples/skifteberegning.json").read_text(encoding="utf-8"))
        self.run_case = MOD["analyser"]

    def test_eksakt(self):
        r = self.run_case(self.data)
        self.assertEqual(r["modeller"][0]["rest"]["A"], "32")
        self.assertEqual(r["modeller"][1]["rest"]["A"], "-96")

    def test_mark(self):
        self.data.update(enhet=[6, 16], bo=[3, 3, 2], poster=[], år=1800)
        r = self.run_case(self.data)
        self.assertEqual((r["netto"], r["modeller"]), (338, []))

    def test_brøk(self):
        self.data.update(bo=[0, 0, 1], poster=[])
        self.assertEqual(self.run_case(self.data)["modeller"][0]["lodd"]["A"], "2/3")

    def test_underskudd(self):
        self.data["bo"] = [0, 0, 0]
        self.assertEqual(self.run_case(self.data)["status"], "underskudd")
