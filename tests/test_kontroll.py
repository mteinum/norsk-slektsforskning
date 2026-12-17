"""Tester for slektskontroll.py og kildemodell.py med syntetiske data."""
import os, unittest, importlib.util

ROT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def last(navn):
    spec = importlib.util.spec_from_file_location(navn, os.path.join(ROT, "scripts", navn + ".py"))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


sk = last("slektskontroll")
km = last("kildemodell")


def koder(funn, klasse=None):
    return {x["kode"] for x in funn if klasse is None or x["klasse"] == klasse}


class Datoer(unittest.TestCase):
    def test_intervall(self):
        self.assertEqual(sk.intervall("17.03.1904"), ((1904, 3, 17), (1904, 3, 17)))
        self.assertEqual(sk.intervall("1904")[0], (1904, 1, 1))
        self.assertEqual(sk.intervall("ca. 1820"), ((1818, 1, 1), (1822, 12, 31)))
        self.assertEqual(sk.intervall("1813/15"), ((1813, 1, 1), (1815, 12, 31)))
        self.assertIsNone(sk.intervall("?"))
        self.assertEqual(sk.intervall("før 1875")[1], (1875, 12, 31))
        self.assertLess(sk.intervall("før 1875")[0][0], 1800)
        self.assertEqual(sk.intervall("etter 1900")[0], (1900, 1, 1))


class Kontroller(unittest.TestCase):
    def test_feil(self):
        P = [{"id": "a", "navn": "A", "fodt": "1900", "dod": "1890"},
             {"id": "b", "navn": "B", "fodt": "10.05.1900", "dapt": "01.05.1900", "vielser": [("1950", "c")], "dod": "1940"},
             {"id": "c", "navn": "C", "fodt": "1880", "far": "d", "mor": "e"},
             {"id": "d", "navn": "D", "fodt": "1885", "dod": "1950"},
             {"id": "e", "navn": "E", "fodt": "1850", "dod": "1870"}]
        f = koder(sk.kontroller(P), "feil")
        self.assertTrue({"fodt_etter_dod", "dap_for_fodsel", "vielse_etter_dod", "barn_for_forelder", "fodt_etter_mors_dod"} <= f)

    def test_omtrentlige_datoer_gir_ikke_falske_feil(self):
        P = [{"id": "a", "navn": "A", "fodt": "ca. 1820", "dapt": "1819"},
             {"id": "b", "navn": "B", "fodt": "1813/15", "dod": "1815"}]
        self.assertEqual(koder(sk.kontroller(P), "feil"), set())

    def test_posthumt_barn_er_avvik_ikke_feil(self):
        P = [{"id": "a", "navn": "A", "fodt": "15.08.1900", "far": "f"},
             {"id": "f", "navn": "F", "fodt": "1870", "dod": "01.01.1900"}]
        funn = sk.kontroller(P)
        self.assertIn("posthumt_barn", koder(funn, "avvik"))
        self.assertNotIn("fodt_lenge_etter_fars_dod", koder(funn))
        P[0]["fodt"] = "01.03.1901"
        self.assertIn("fodt_lenge_etter_fars_dod", koder(sk.kontroller(P), "feil"))

    def test_motstridende_fodselsdatoer(self):
        P = [{"id": "a", "navn": "A", "fodt_kilder": [("02.06.1878", "dåp"), ("02.06.1877", "FT"), ("1878", "FT")]}]
        self.assertIn("motstridende_fodselsdatoer", koder(sk.kontroller(P), "avvik"))
        P = [{"id": "a", "navn": "A", "fodt_kilder": [("02.06.1878", "dåp"), ("1878", "FT")]}]
        self.assertNotIn("motstridende_fodselsdatoer", koder(sk.kontroller(P)))

    def test_foreldrealder_og_overlapp_og_dublett(self):
        P = [{"id": "a", "navn": "Ola Ny", "fodt": "1900", "mor": "m"},
             {"id": "m", "navn": "M", "fodt": "1840"},
             {"id": "g", "navn": "G", "fodt": "1800", "vielser": [("1830", "h"), ("1840", "i")]},
             {"id": "h", "navn": "H", "fodt": "1805", "dod": "1850"},
             {"id": "i", "navn": "I", "fodt": "1810"},
             {"id": "x", "navn": "Ola  Ny", "fodt": "1900"}]
        m = koder(sk.kontroller(P), "manuell")
        self.assertTrue({"foreldrealder", "overlappende_ekteskap", "mulig_dublett"} <= m)

    def test_usikkerhet_som_forsvinner(self):
        P = [{"id": "a", "navn": "A", "mor": "m", "kobling_mor": "usikker"},
             {"id": "m", "navn": "M", "far": "g", "kobling_far": "sikker"},
             {"id": "g", "navn": "G"}]
        self.assertIn("usikkerhet_forsvinner", koder(sk.kontroller(P)))

    def test_mangler_kilde_og_vist_som_sikker(self):
        P = [{"id": "a", "navn": "A", "hendelser": [("1900", "Født", "")], "kobling_vist_som_sikker": True}]
        self.assertEqual(koder(sk.kontroller(P), "feil"), {"mangler_kilde", "usikker_vist_som_sikker"})


class Betegnelser(unittest.TestCase):
    def test_norske_betegnelser(self):
        self.assertEqual(sk.betegnelse(2), "Far")
        self.assertEqual(sk.betegnelse(5), "Farmor")
        self.assertEqual(sk.betegnelse(6), "Morfar")
        self.assertEqual(sk.betegnelse(10), "Farmors far")
        self.assertEqual(sk.betegnelse(15), "Mormors mor")
        self.assertEqual(sk.betegnelse(23), "Tippoldemor (farmors mormor)")
        self.assertEqual(sk.betegnelse(16), "Tippoldefar (farfars farfar)")

    def test_feil_betegnelse_fanges(self):
        P = [{"id": 10, "navn": "X", "rolle": "Farfars far", "forventet_rolle": sk.betegnelse(10)}]
        self.assertIn("slektskapsbetegnelse", koder(sk.kontroller(P), "feil"))


class Omregning(unittest.TestCase):
    def test_farslinje(self):
        self.assertEqual([sk.anenummer_i_barnets_tre(n) for n in (1, 2, 3, 4, 5, 6, 7, 8, 15)],
                         [2, 4, 5, 8, 9, 10, 11, 16, 23])

    def test_morslinje(self):
        self.assertEqual([sk.anenummer_i_barnets_tre(n, "mor") for n in (1, 2, 3, 4, 7)], [3, 6, 7, 12, 15])

    def test_ugyldig(self):
        with self.assertRaises(ValueError):
            sk.anenummer_i_barnets_tre(0)


class Kildemodell(unittest.TestCase):
    def siter(self, k):
        return [("ft1910", ""), ("ft1920", "")] if k == "FT 1910 og 1920" else [(k.split(",")[0].lower(), "")]

    def test_observasjoner_og_opphav(self):
        par = [("EVT-1", "SRC-1", 1, ("1900", "x", "FT 1910 og 1920", "u1", "S")),
               ("EVT-2", "SRC-2", 1, ("1954", "y", "Avis A, s. 7", "u2", "S")),
               ("EVT-3", "SRC-3", 1, ("1954", "y", "Avis B, s. 5", "u3", "S"))]
        obs = km.observasjoner(par, self.siter)
        t = km.statistikk(obs, {"avis a": "pressetekst", "avis b": "pressetekst"})
        self.assertEqual((t["hendelser"], t["kildeobservasjoner"], t["dokumenter"], t["opphav"]), (3, 4, 4, 3))
        self.assertEqual(km.uavhengige_opphav(["avis a", "avis b"], {"avis a": "p", "avis b": "p"}), 1)

    def test_samme_url_ulike_dokumenter(self):
        par = [("EVT-1", "SRC-1", 1, ("1900", "x", "Kirkebok X 1890–1900", "u", "S")),
               ("EVT-2", "SRC-1", 2, ("1900", "x", "Kirkebok X", "u", "S"))]
        siter = lambda k: [(k.lower(), "")]
        self.assertEqual(km.kontroller(km.observasjoner(par, siter))[0]["type"], "url_flere_dokumenter")
        par = [("EVT-1", "SRC-1", 1, ("1900", "x", "FT 1910 og 1920", "u", "S")),
               ("EVT-2", "SRC-1", 1, ("1910", "y", "FT 1910", "u", "S"))]
        self.assertEqual(km.kontroller(km.observasjoner(par, self.siter)), [])


if __name__ == "__main__":
    unittest.main()
