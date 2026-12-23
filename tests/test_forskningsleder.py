import json
import runpy
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MOD = runpy.run_path(str(ROOT / "scripts/forskningsleder.py"))


class Tester(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((ROOT / "examples/forskningsleder.json").read_text(encoding="utf-8"))
        self.run_case = MOD["analyser"]

    def test_grense(self):
        r = self.run_case(self.data)
        self.assertEqual((r["oppslag"], r["unike"]), (3, 2))
        self.assertFalse(r["plan"])

    def test_venter(self):
        self.data["oppdrag"][0]["status"] = "venter"
        self.assertFalse(self.run_case(self.data)["plan"])

    def test_lås(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "plan.json"
            self.data["oppdrag"][0]["status"] = "ferdig"
            p.write_text(json.dumps(self.data), encoding="utf-8")
            MOD["behandle"](p, "B")
            with self.assertRaises(ValueError):
                MOD["behandle"](p, "B")
