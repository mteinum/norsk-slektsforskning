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

    def test_felles_budsjett(self):
        data = json.loads((ROOT/"examples/agentgrenser.json").read_text())
        analyse = self.m["analyser"]
        self.assertEqual(analyse(data)["plan"], [])
        data["oppdrag"][0]["status"] = "ferdig"
        self.assertEqual(analyse(data)["plan"], [])
        data["agentgrenser"]["leser"] = 11
        self.assertEqual(analyse(data)["plan"], ["B"])
        data["agentgrenser"]["leser"] = 5
        self.assertIn("B", analyse(data)["stopp"])
        data["agentgrenser"]["leser"] = -1
        with self.assertRaises(ValueError):
            analyse(data)
