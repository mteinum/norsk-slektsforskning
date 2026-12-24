import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from sjoinnrullering import plan


class TestMaritim(unittest.TestCase):
    def test_spor(self):
        r = plan("Tromsø", 1890, 1892, "001A", "Eksempel")
        self.assertIn("001A", r["kontroller"][0])
        self.assertEqual(next(iter(r["katalog"])), "mannskapsliste")
        self.assertNotIn("Eksempel", str(r["katalog"]))
        self.assertIn("Troms%C3%B8", str(r["katalog"]))

    def test_militaer(self):
        self.assertEqual(next(iter(plan("A", 1, 2, militaer=True)["katalog"])), "sjølegd")
        with self.assertRaises(ValueError):
            plan("A", 2, 1)
