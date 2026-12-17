"""Tester for permanente hendelses- og kilde-ID-er (scripts/hendelses_id.py)."""
import os, json, copy, tempfile, unittest, importlib.util

ROT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location("hid", os.path.join(ROT, "scripts", "hendelses_id.py"))
hid = importlib.util.module_from_spec(spec); spec.loader.exec_module(hid)


def data():
    return [
        {"nr": 1, "hendelser": [("01.01.1900", "Født på Eksempelgården", "FT 1900", "https://e.x/1", "S"),
                                ("1920", "Fisker", "FT 1920", "https://e.x/2", "S")]},
        {"nr": 2, "hendelser": [("05.05.1870", "Døpt «Ola»", "Kirkebok Eksempelbygd 1860–80", None, "S"),
                                ("1875", "Hjemme hos foreldrene", "FT 1875", "https://e.x/3", "S")]},
    ]


def ider(par):
    return {(nr, h[2]): eid for eid, sid, nr, h in par}


class Ider(unittest.TestCase):
    def test_unike_og_formatert(self):
        reg = hid.tom(); par = hid.koble(reg, data())
        eids = [p[0] for p in par]
        self.assertEqual(len(eids), len(set(eids)))
        self.assertTrue(all(e.startswith("EVT-") and len(e) == 10 for e in eids))
        self.assertEqual(len({p[1] for p in par}), 4)

    def test_stabil_ved_regenerering(self):
        reg = hid.tom(); a = ider(hid.koble(reg, data()))
        b = ider(hid.koble(reg, data()))
        self.assertEqual(a, b)

    def test_stabil_ved_tekstendring(self):
        reg = hid.tom(); a = ider(hid.koble(reg, data()))
        # versjon 2: en større tekstendring kobles bare etter eksplisitt bekreftelse
        ny = ("1920", "Fisker og småbruker", "FT 1920", "https://e.x/2", "S")
        d = data(); d[0]["hendelser"][1] = ny
        with self.assertRaises(hid.TvetydigKobling):
            hid.koble(copy.deepcopy(reg), d)
        self.assertEqual(a, ider(hid.koble(reg, d, koblinger={a[(1, "FT 1920")]: hid.hash_for(1, ny)})))

    def test_stabil_ved_datoendring(self):
        reg = hid.tom(); a = ider(hid.koble(reg, data()))
        d = data(); d[1]["hendelser"][0] = ("05.06.1870", "Døpt «Ola»", "Kirkebok Eksempelbygd 1860–80", None, "S")
        self.assertEqual(a, ider(hid.koble(reg, d)))

    def test_stabil_ved_omsortering(self):
        reg = hid.tom(); a = ider(hid.koble(reg, data()))
        d = data(); d.reverse(); d[0]["hendelser"].reverse()
        self.assertEqual(a, ider(hid.koble(reg, d)))

    def test_slettet_id_gjenbrukes_ikke(self):
        reg = hid.tom(); a = ider(hid.koble(reg, data()))
        d = data(); del d[0]["hendelser"][1]
        hid.koble(reg, d)
        borte = a[(1, "FT 1920")]
        self.assertIn(borte, reg["pensjonert"])
        d.append({"nr": 3, "hendelser": [("1901", "Ny", "Ny kilde", None, "T")]})
        ny = ider(hid.koble(reg, d))[(3, "Ny kilde")]
        self.assertNotIn(ny, a.values())

    def test_samme_kilde_flere_hendelser(self):
        d = data(); d[0]["hendelser"].append(("1920", "Ugift", "FT 1920", "https://e.x/2", "S"))
        reg = hid.tom(); par = hid.koble(reg, d)
        sid = [p[1] for p in par if p[3][2] == "FT 1920"]
        self.assertEqual(len(set(sid)), 1)
        self.assertEqual(len({p[0] for p in par if p[3][2] == "FT 1920"}), 2)

    def test_deterministisk_lagring(self):
        reg = hid.tom(); hid.koble(reg, data())
        f = os.path.join(tempfile.mkdtemp(), "ider.json")
        self.assertTrue(hid.lagre(reg, f))
        reg2 = hid.last(f); hid.koble(reg2, data())
        self.assertFalse(hid.lagre(reg2, f), "uendrede data skal ikke gi ny fil")

    def test_dataformat_uendret(self):
        d = data(); før = copy.deepcopy(d)
        hid.koble(hid.tom(), d)
        self.assertEqual(d, før)


if __name__ == "__main__":
    unittest.main()
