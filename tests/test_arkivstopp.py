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

    def test_stopp(self):
        from urllib.error import HTTPError
        for kode in (401, 403, 429, 503, 404):
            with self.subTest(kode=kode), patch("time.sleep"), patch(
                "urllib.request.urlopen", side_effect=HTTPError("u", kode, "", {}, None)
            ) as nett:
                for _ in range(2):
                    with self.assertRaises(ValueError):
                        self.m["hent"]("u")
                self.assertEqual(nett.call_count, 2 if kode == 404 else 1)
                self.m["stoppfil"]().unlink(missing_ok=True)

    def test_sperret(self):
        with self.assertRaises(ValueError):
            self.m["bildeurl"]("Sperret bilde")
        self.assertTrue(self.m["stoppfil"]().exists())
