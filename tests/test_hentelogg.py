import json
import os
from pathlib import Path
import runpy
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/arkivbilde.py"


class Test(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d = Path(tmp.name)
        env = patch.dict(os.environ, HOME=tmp.name)
        env.start()
        self.addCleanup(env.stop)
        self.m = runpy.run_path(str(SCRIPT))

    def test_logg(self):
        fil = self.d/"logg"
        os.environ["SLEKT_HENTELOGG"] = str(fil)
        for n in (1, 2):
            self.m["logg_bilde"]("https://example.org/image/abc/full", "ny", n, "sum", "privat")
        self.assertNotIn("privat", fil.read_text())
        self.assertEqual([json.loads(r)["bildenummer"] for r in fil.read_text().splitlines()], [1, 2])
        self.assertEqual(fil.stat().st_mode & 0o777, 0o600)
