import json
import os
from pathlib import Path
import runpy
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/forskningslogg.py"


class Test(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d = Path(tmp.name)
        env = patch.dict(os.environ, HOME=tmp.name)
        env.start()
        self.addCleanup(env.stop)
        self.m = runpy.run_path(str(SCRIPT))

    def test_historikk(self):
        sti = ROOT/"examples/rettet-sok.json"
        r = json.loads(sti.read_text())
        self.assertEqual(self.m["kontroller"](r), {"negativt":0, "rettelse":1})
        ft = runpy.run_path(str(SCRIPT.with_name("folketellingsdekning.py")))
        self.assertEqual(ft["loggstatus"](sti), {})
        for feil in (r[::-1], r+[dict(r[1], id="ny")], [r[0],dict(r[1], kilde="X")]):
            with self.assertRaises(ValueError):
                self.m["kontroller"](feil)
