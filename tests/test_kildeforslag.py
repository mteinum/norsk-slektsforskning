import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from kildeforslag import forslag, plan


class TestForslag(unittest.TestCase):
    p = dict(person="P1", fra=1740, til=1801, sted="Alta", fylke="Finnmark", yrke="fisker")

    def test_tid_sted_yrke(self):
        r = forslag(self.p)
        self.assertEqual(r[0]["type"], "sjøinnrullering")
        d = {x["type"]: x["grunn"] for x in r}
        self.assertIn("sjeleregister", d)
        self.assertIn("1801", d["folketelling"])
        self.assertNotIn("1865", d["folketelling"])
        self.assertNotIn("evakuering", d)
        for fylke, ventet in [("Troms", True), ("Vestland", False)]:
            r = forslag(dict(self.p, fra=1920, til=1944, fylke=fylke, yrke="bonde"))
            self.assertEqual("evakuering" in [x["type"] for x in r], ventet)
            self.assertIn("tingbok", [x["type"] for x in r])

    def test_dekning(self):
        dekn = {"skifte":{"status":"lest"}, "kirkebok":{"status":"avskrift"},
                "annet":{"status":"blokkert"}}
        r = forslag(dict(self.p, dekning=dekn))
        self.assertEqual(r[0]["type"], "kirkebok")
        self.assertNotIn("skifte", [x["type"] for x in r])
        self.assertIn("parallellserie", r[-1]["tiltak"])

    def test_feil(self):
        for p in [dict(self.p, fra=1802), dict(self.p, kilder=[])]:
            with self.assertRaises(ValueError):
                plan([p])
