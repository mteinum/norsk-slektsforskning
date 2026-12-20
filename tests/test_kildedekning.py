from pathlib import Path
import runpy
import unittest

vis = runpy.run_path(str(Path(__file__).parents[1] / "scripts/kildedekning.py"))["vis"]
BOK = {"kilde":"K1", "serie":"dåp", "spørsmål":"A", "enhet":"side", "fra":8, "til":14,
       "logg":[[8,10,"original"],[9,11,"original"],[10,12,"sperret"],[13,13,"transkripsjon"]]}


class Dekning(unittest.TestCase):
    def test_overlapp(self):
        r, = vis([BOK], "rapport")
        self.assertEqual((r["lest"], r["antall"]), (4,7))
        self.assertEqual([h["status"] for h in vis([BOK], "hull")],
                         ["sperret","transkripsjon","ulest"])

    def test_spørsmål(self):
        b = dict(BOK, spørsmål="B", logg=[])
        self.assertEqual([r["lest"] for r in vis([BOK,b],"rapport")], [4,0])

    def test_neste(self):
        self.assertEqual(next(vis([BOK],"neste"))["fra"], 13)
        self.assertFalse(list(vis([dict(BOK, logg=[[8,14,"defekt"]])],"neste")))

    def test_feil(self):
        for bøker in ([BOK,BOK], [dict(BOK, logg=[[1,9,"original"]])]):
            with self.assertRaises(ValueError):
                list(vis(bøker,"rapport"))
