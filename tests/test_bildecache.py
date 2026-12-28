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

    def test_gjenbruk_og_skade(self):
        os.environ["SLEKT_KILDECACHE"] = str(self.d)
        bilde = self.d / "da-42-3.jpg"
        bilde.write_bytes(b"\xff\xd8\xfftest\xff\xd9")
        with patch("urllib.request.urlopen", side_effect=AssertionError), patch("builtins.print"):
            self.m["main"]("full", "42", "3", self.d/"ny.jpg")
            self.assertEqual(bilde.read_bytes(), (self.d/"ny.jpg").read_bytes())
            bilde.write_bytes(b"\xff\xd8\xffendret\xff\xd9")
            with self.assertRaisesRegex(ValueError, "kontrollsum"):
                self.m["main"]("full", "42", "3", self.d/"ny.jpg")

    def test_første_henting_og_nytt_oppslag(self):
        import hashlib
        os.environ["SLEKT_KILDECACHE"] = str(self.d)
        data = b"\xff\xd8\xfftest\xff\xd9"
        def last(modus, kilde, nummer, ut, *_):
            ut.write_bytes(data)
            return hashlib.sha256(data).hexdigest(), "abc"
        self.m["med_cache"](last)("full", "42", "4", self.d/"en.jpg")
        with patch("builtins.print"):
            rad = self.m["med_cache"](self.fail)("full", "42", "4", self.d/"to.jpg")
        self.assertEqual(rad["fil_id"], "abc")
        self.assertEqual((self.d/"to.jpg").read_bytes(), data)
