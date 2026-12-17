import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import unittest
from unittest.mock import patch

ROT = Path(__file__).resolve().parents[1]
SKRIPT = ROT / "scripts" / "nettleservalg.py"
velg = runpy.run_path(str(SKRIPT))["velg"]


class Nettleservalg(unittest.TestCase):
    def test_ingen_automatisk_applescript(self):
        with patch.dict(os.environ, {"TAB": "123"}), patch("platform.system", return_value="Darwin"), patch("shutil.which", return_value="/bin/x"):
            self.assertEqual(velg()[0], "manuell")

    def test_chrome_foran_applescript(self):
        self.assertEqual(velg(chrome=True, applescript=True)[0], "chrome")

    def test_manuell_overstyrer_alt(self):
        self.assertEqual(velg(manuell=True, chrome=True, applescript=True)[0], "manuell")

    def test_ikke_mac(self):
        for system in ("Windows", "Linux"):
            with patch("platform.system", return_value=system):
                self.assertEqual(velg(applescript=True)[0], "manuell")

    @patch("platform.system", return_value="Darwin")
    @patch("shutil.which", return_value=None)
    def test_mangler_program(self, *_):
        with patch.dict(os.environ, {"TAB": "123"}):
            self.assertEqual(velg(applescript=True)[0], "manuell")

    @patch("platform.system", return_value="Darwin")
    @patch("shutil.which", return_value="/bin/x")
    def test_gyldig_fane_uten_kall_eller_lekkasje(self, *_):
        with patch.dict(os.environ, {"TAB": "987654"}), patch("subprocess.Popen", side_effect=AssertionError):
            svar = velg(applescript=True)
            self.assertEqual(svar[0], "applescript")
            self.assertNotIn("987654", str(svar))

    @patch("platform.system", return_value="Darwin")
    @patch("shutil.which", return_value="/bin/x")
    def test_ugyldig_fane(self, *_):
        for tab in ("", "0", "00", "-1", "1;foo", " 1", "abc"):
            with patch.dict(os.environ, {"TAB": tab}):
                self.assertEqual(velg(applescript=True)[0], "manuell")

    def test_cli_fra_prosjektmappe(self):
        for args, kanal in [([], "manuell"), (["--chrome"], "chrome")]:
            data = subprocess.check_output([sys.executable, str(SKRIPT), *args], cwd=ROT.parent)
            self.assertEqual(json.loads(data)["kanal"], kanal)

    def test_oppstart(self):
        tekst = (ROT / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn('${CLAUDE_SKILL_DIR}/scripts/nettleservalg.py', tekst)
        for flagg in ("--manuell", "--chrome", "--applescript"):
            self.assertIn(flagg, tekst)
        self.assertNotIn("screencapture -l", tekst)
