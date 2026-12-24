import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from sjeleregister import sok


class TestSjeleregister(unittest.TestCase):
    def test_katalog(self):
        r = dict(sted="Å", fra=1750, til=1769, tittel="Sjæleregistre")
        k = [r, dict(r, tittel="Mandtalsregister"), dict(r, til=1768),
             dict(r, sted="B"), dict(r, tittel="Skifte")]
        svar = sok(["å"], 1769, 1770, k)
        self.assertEqual([x["grunn"] for x in svar["lokale_kandidater"]],
                         ["titteltreff", "kontroller innhold"])
        self.assertIn("%C3%A5", svar["kildesøk"][0])

    def test_uten_katalog(self):
        self.assertIsNone(sok(["A"], 1, 2)["lokale_kandidater"])
        with self.assertRaises(ValueError):
            sok(["A"], 3, 2)
