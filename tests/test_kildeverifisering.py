import hashlib
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))
import kildeverifisering as kv


class Verifisering(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.rot = Path(tmp.name)
        rå = b"\xff\xd8\xfftest\xff\xd9"
        (self.rot / "a.jpg").write_bytes(rå)
        bok = dict(boktype="klokkerbok", signatur="A")
        side = dict(trykt_side="2", bilde_id="abc")
        self.r = dict(bok, **side, kilde_id="12", visningsnummer=4, manifest_indeks=3,
                      fil="a.jpg", sha256=hashlib.sha256(rå).hexdigest(), original_lest=True)
        self.d = dict(katalog={"12":dict(bok,bilder={"4":side})},poster=[self.r])

    def feil(self):
        return kv.kontroller(self.d,self.rot)[-1]["avvik"]

    @patch.object(kv.arkivbilde, "hent")
    def test_lokalt(self, hent):
        self.assertFalse(self.feil())
        hent.assert_not_called()
        self.r.update(manifest_indeks=4, boktype="ministerialbok", trykt_side="4")
        self.assertEqual(self.feil(), ["indeks","boktype","trykt_side"])

    def test_duplikat(self):
        self.d["poster"].append(dict(self.r,visningsnummer=5))
        self.assertIn("identisk fil på ulike oppslag", self.feil())

    def test_sperre(self):
        self.d["plassholdere"] = [self.r["sha256"]]
        self.assertIn("kjent plassholder", self.feil())
        (self.rot / "a.jpg").write_bytes(b"<html>")
        self.assertIn("kontrollsum", self.feil())

    @patch.object(kv.arkivbilde, "hent", return_value=b"Sperret bilde")
    def test_nett(self, hent):
        with patch("pathlib.Path.home", return_value=self.rot), self.assertRaisesRegex(ValueError,"RESTRICTED"):
            kv.kontroller(self.d,self.rot,"12",True)
        hent.assert_called_once_with("https://media.digitalarkivet.no/view/12/4")
