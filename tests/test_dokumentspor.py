import json
import runpy
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MOD = runpy.run_path(str(ROOT / "scripts/dokumentspor.py"))


class Tester(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((ROOT / "examples/dokumentspor.json").read_text(encoding="utf-8"))
        self.run_case = MOD["analyser"]

    def test_sak(self):
        r = self.run_case(self.data)
        self.assertEqual(r[0]["status"], "avstem sak")
        self.assertEqual(r[1]["år"], [1764, 1765, 1766])
        self.assertEqual(r[-1]["spor"], "vedlagt attest")

    def test_lest(self):
        self.data.update(type="skifte", lest=["regning"])
        self.assertEqual(self.run_case(self.data)[0]["status"], "lest")

    def test_ukjent(self):
        self.data["type"] = "ukjent"
        with self.assertRaises(KeyError):
            self.run_case(self.data)
