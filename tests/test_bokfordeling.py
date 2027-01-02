import json
import os
from pathlib import Path
import runpy
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/forskningsleder.py"


class Test(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d = Path(tmp.name)
        env = patch.dict(os.environ, HOME=tmp.name)
        env.start()
        self.addCleanup(env.stop)
        self.m = runpy.run_path(str(SCRIPT))

    def test_bind(self):
        d = json.loads((ROOT/"examples/bokfordeling.json").read_text())
        a, b = d["oppdrag"]
        f = self.m["analyser"]
        self.assertEqual(f(d)["plan"], [])
        a["status"] = "venter"
        b["status"] = "aktiv"
        self.assertTrue(f(d)["konflikt"])
        b["status"] = "klar"
        b["bok"] = "bind-2"
        self.assertEqual(f(d)["plan"], ["B"])
        b["bok"] = "bind-1"
        a["status"] = "ferdig"
        self.assertEqual(f(d)["bokfordeling"], {"bind-1": "arkivar"})
