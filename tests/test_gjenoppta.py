import json
import os
from pathlib import Path
import runpy
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/gjenoppta.py"


class Test(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d = Path(tmp.name)
        env = patch.dict(os.environ, HOME=tmp.name)
        env.start()
        self.addCleanup(env.stop)
        self.m = runpy.run_path(str(SCRIPT))

    def test_gjenopptak(self):
        data = json.loads((ROOT/"examples/forskningsleder.json").read_text())
        jobb = data["oppdrag"][0]
        jobb.update(lest=[[3, 3], [1, 1]], agent_id="abc")
        f = self.m["fortsett"]
        self.assertEqual(list(f(data))[0]["tiltak"], "sjekk agentstatus")
        rad, = f(dict(versjon=1, plan=data), ["A"])
        self.assertEqual(rad["ulest"], [[2, 2]])
        self.assertIn("fortsett", rad["tiltak"])
        jobb["brukt"] = 10
        self.assertIn("stopp", list(f(data, ["A"]))[0]["tiltak"])
        jobb["status"] = "ferdig"
        self.assertEqual(list(f(data)), [])
        with self.assertRaises(ValueError):
            list(f(data, ["A"]))
