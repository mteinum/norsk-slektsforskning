import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import json
from soknekontroll import kontroller, geo


class TestSokn(unittest.TestCase):
    def status(self, **felt):
        data = json.loads(geo["REGISTER"].read_text(encoding="utf-8"))
        return kontroller(data, dict({"sted":"Tana", "aar":1850, "prestegjeld":"nesseby"},
                                     **felt))["status"]

    def test_grenser(self):
        self.assertEqual(self.status(), "samsvar")
        self.assertEqual(self.status(sokn="Annet"), "avvik")
        self.assertEqual(self.status(aar=1846), "kontroller")
        self.assertEqual(self.status(aar=1600), "ukjent")

    def test_navnelikhet(self):
        self.assertEqual(self.status(sted="Kåfjord", aar=1932), "kontroller")
        self.assertEqual(self.status(sted="Kåfjord", aar=1932, fylke="Finnmark"), "kontroller")
        with self.assertRaises(ValueError):
            self.status(aar=True)
