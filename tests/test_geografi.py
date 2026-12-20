import json
from pathlib import Path
import runpy
import unittest

mod = runpy.run_path(str(Path(__file__).parents[1] / "scripts/historisk-geografi.py"))
data = json.loads(mod["REGISTER"].read_text(encoding="utf-8"))


def spor(sted, år, fylke=None):
    return [r["prestegjeld"] for r in mod["finn"](data, sted, år, "fodsel", fylke)["kirkelige_spor"]]


class Geografi(unittest.TestCase):
    def test_kilder(self):
        for r in data["steder"]:
            self.assertTrue(data["kilder"][r["fylke"]].startswith("https://"))
            self.assertLessEqual(r["fra"], r["til"])

    def test_grenser(self):
        self.assertEqual(spor("Tana",1861), [["Nesseby"],["Tana"]])
        self.assertEqual(spor("Buolbmát",1911), [["Nesseby"]])
        self.assertEqual(spor("Meløy",1903), [["Meløy"]])

    def test_flertydig(self):
        self.assertEqual(len(spor("reisa",1900)), 2)
        self.assertEqual(spor("Kåfjord",1931,"Troms"), [["Lyngen"]])
        self.assertEqual(spor("Seida",1911), [["Nesseby","Tana"]])

    def test_utenfor(self):
        self.assertEqual(spor("Hasvik",1600), [])

    def test_sivile_grenser(self):
        for år, kommune in [(1913,"Tana"), (1914,"Gamvik")]:
            r = mod["finn"](data,"Gamvik",år,"eiendom")
            self.assertEqual(r["sivile_spor"][0]["distrikt"], kommune)
            self.assertEqual(r["kirkelige_spor"][0]["prestegjeld"], ["Tana"])
