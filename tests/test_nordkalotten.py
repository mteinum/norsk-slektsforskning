from pathlib import Path
import runpy
import unittest

m = runpy.run_path(str(Path(__file__).parents[1] / "scripts/navnevarianter.py"))


class Nordkalotten(unittest.TestCase):
    def test_former(self):
        v = m["varianter"]("Heikki Iisakinpoika")["søkeforslag"]
        self.assertIn("Henrik Isaksen", v)
        self.assertIn("Hindrik Isaksson", v)
        self.assertNotIn("Henrik Isaksdatter", v)

    def test_lokale(self):
        r = m["varianter"]("Anni Øy", ["Anne Ö"])
        self.assertIn("Anne Øy", r["søkeforslag"])
        self.assertIn("Anne Ö", r["søkeforslag"])
        self.assertTrue(m["varianter"]("Anna " * 6)["avkortet"])

    def test_kobling(self):
        d = {"husstand":{"kilde":"K1","sted":"X"}}
        self.assertIn("forrige",m["kjede"](d)["oppdrag"][1][1])
        d["husstand"]["kobling"] = "K2 s. 4"
        self.assertEqual(len(m["kjede"](d)["oppdrag"]), 6)

    def test_skrivefeil(self):
        with self.assertRaises(ValueError):
            m["kjede"]({"flytting":{}})
