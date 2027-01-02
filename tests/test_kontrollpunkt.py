import json
import os
from pathlib import Path
import runpy
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/kontrollpunkt.py"


class Test(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d = Path(tmp.name)
        env = patch.dict(os.environ, HOME=tmp.name)
        env.start()
        self.addCleanup(env.stop)
        self.m = runpy.run_path(str(SCRIPT))

    def test_bevarer_begge(self):
        fil = self.d/"plan"
        data = json.loads((ROOT/"examples/forskningsleder.json").read_text())
        data["oppdrag"][0].update(lest=[[1, 2]], neste="les 3", agent_id="a")
        fil.write_text(json.dumps(data))
        a, b = [self.m["lagre"](fil, self.d) for _ in range(2)]
        self.assertNotEqual(a, b)
        self.assertEqual(json.loads(a.read_text())["plan"], data)
        self.assertEqual(b.stat().st_mode & 0o777, 0o600)
        fil.write_text("{}")
        with self.assertRaises(KeyError):
            self.m["lagre"](fil, self.d)
        self.assertEqual(len(list(self.d.glob("*.json"))), 2)
