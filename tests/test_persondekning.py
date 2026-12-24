import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import json
from persondekning import oversikt


class TestPersondekning(unittest.TestCase):
    def setUp(self):
        self.p = json.loads((Path(__file__).resolve().parents[1] /
                             "examples/persondekning.json").read_text(encoding="utf-8"))[0]

    def test_personer(self):
        a, b = oversikt([self.p, dict(self.p, person="P2", kilder=[])])
        self.assertEqual(a["dekning"]["kirkebok"]["status"], "delvis")
        self.assertEqual(a["dekning"]["kirkebok"]["kilder"][0]["lest"], 5)
        self.assertEqual(b["dekning"]["kirkebok"]["status"], "ikke registrert")
        self.assertEqual(a["dekning"]["skifte"]["status"], "ikke registrert")

    def test_status(self):
        for s, ventet in [("transkripsjon","avskrift"), ("original","lest"),
                          ("sperret","blokkert"), ("defekt","blokkert"), ("ulest","ulest")]:
            self.p["kilder"][0]["logg"] = [[1, 10, s]]
            self.assertEqual(oversikt([self.p])[0]["dekning"]["kirkebok"]["status"], ventet)

    def test_duplikat(self):
        with self.assertRaises(ValueError):
            oversikt([self.p, self.p])
        self.p["kilder"] *= 2
        with self.assertRaises(ValueError):
            oversikt([self.p])
