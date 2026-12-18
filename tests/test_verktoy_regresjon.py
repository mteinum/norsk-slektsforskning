import contextlib
import io
from pathlib import Path
import runpy
import sys
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

S = Path(__file__).resolve().parents[1] / "scripts"


def kjor(navn, *args):
    with patch.object(sys, "argv", [navn, *map(str, args)]), contextlib.redirect_stdout(io.StringIO()):
        runpy.run_path(str(S / (navn + ".py")), run_name="__main__")


class Verktøy(unittest.TestCase):
    def test_hjelp_skriver_ikke(self):
        with tempfile.TemporaryDirectory() as d:
            fil = Path(d) / "register.csv"
            for cmd in ("init", "add", "set", "list", "check", "md"):
                kjor("arkivbestilling", fil, cmd, "--help")
                self.assertFalse(fil.exists())

    def test_ugyldig_id_endrer_ikke_registeret(self):
        with tempfile.TemporaryDirectory() as d:
            fil = Path(d) / "register.csv"
            kjor("arkivbestilling", fil, "add", "A")
            før = fil.read_bytes()
            for args in [("add",), ("add", "-x"), ("set", "A", "ID=B"), ("add", "B", "ID=A")]:
                with self.assertRaises(SystemExit):
                    kjor("arkivbestilling", fil, *args)
                self.assertEqual(fil.read_bytes(), før)

    def test_aktiv_fane_id(self):
        m = runpy.run_path(str(S / "nettleservalg.py"))
        self.assertIn("id of active tab of front window", m["AS_AKTIV"])
        for id_, ventet in [("com.google.Chrome", None), ("5921", "5921")]:
            self.assertEqual(m["aktiv_fane"](["example.org"], lambda _: id_ + ", example.org")[0], ventet)

    def test_korte_linjer(self):
        m = runpy.run_path(str(S / "blindlesning.py"))
        self.assertEqual(m["diplomatisk"]("## Diplomatisk\n`Anno 1801 døbt`\n`Niels`\n`i Eksempelvik`\n\nKommentar om `Niels`"),
                         ["Anno 1801 døbt", "Niels", "i Eksempelvik"])

    @patch("urllib.request.urlopen")
    def test_datoer_og_http400(self, åpne):
        with contextlib.redirect_stderr(io.StringIO()) as feil:
            for args in [("19000101 19001231",), ("19000229", "19001231"), ("19010101", "19000101")]:
                with self.assertRaises(SystemExit):
                    kjor("nb-avis-periode", "test", *args)
            åpne.assert_not_called()
            åpne.side_effect = HTTPError("", 400, "", {}, None)
            with self.assertRaises(SystemExit):
                kjor("nb-avis-periode", "test", "19000101", "19001231")
            self.assertIn("HTTP 400", feil.getvalue())
