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

    def test_delt_pause_etter_feil(self):
        with patch("time.time", return_value=100), patch("time.sleep") as vent:
            with self.assertRaises(ValueError):
                self.m["med_pause"](int)("feil")
            with patch("time.time", return_value=102):
                runpy.run_path(str(SCRIPT))["med_pause"](int)("1")
            vent.assert_called_once_with(4)
