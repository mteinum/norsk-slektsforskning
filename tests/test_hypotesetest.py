from pathlib import Path
import runpy
import unittest

vurder = runpy.run_path(str(Path(__file__).parents[1] / "scripts/hypotesetest.py"))["vurder"]


def rad(n, verdier, **felt):
    return dict(id=n, forventet=dict(zip("ABC", verdier)), **felt)


def testplan(*rader):
    return vurder(dict(modeller=list("ABC"), tester=rader))


class Hypoteser(unittest.TestCase):
    def test_teller(self):
        r = testplan(rad("økning","111"),rad("første","01?"),rad("skifte","abc"))
        self.assertEqual([x["id"] for x in r["prioritert"]], ["skifte","første"])
        self.assertEqual(r["tester"][1]["antall_par"], 1)

    def test_avskrift(self):
        r = testplan(*(rad(n,"01?",funn="1",kilde=n,opphav="F") for n in "xy"))
        self.assertEqual(r["felles_opphav"], {"F":["x","y"]})
        self.assertEqual(r["tester"][0]["avvik"], ["A"])
        self.assertFalse(r["prioritert"])

    def test_sirkel(self):
        with self.assertRaisesRegex(ValueError, "Sirkel"):
            testplan(rad("x","abc",bygger_på=["y"]),rad("y","abc",bygger_på=["x"]))

    def test_ufullstendig(self):
        with self.assertRaises(ValueError):
            testplan(rad("x","ab"))
