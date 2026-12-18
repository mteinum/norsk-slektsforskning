"""Regresjonstester for klassifisering av tekstendringer i hendelses-ID-er (A/B/C).

A = sikker språklig rettelse, B = mulig samme hendelse (manuell vurdering), C = ny/endret påstand.
Alle data er syntetiske.
"""
import os, unittest, importlib.util

ROT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location("hid", os.path.join(ROT, "scripts", "hendelses_id.py"))
hid = importlib.util.module_from_spec(spec); spec.loader.exec_module(hid)

X = "Kilde X"

A = [
    ("Døpt «Ola»", "Døpt «Ola.»"),
    ("Far var Ole Hansen", "far var ole hansen"),
    ("Far var Ole Hansen", "Far var Ole Hanssen"),
    ("Far var Ole Hansen", "Far var  Ole   Hansen ."),
    ("Han var døpt i kirken", "Han var døbt i kirken"),
    ("Bodde i Alta", "Bodde i Alta [?]"),
    ("«Henrik Bang», Havøsund", '"Henrik Bang", Havøsund [?]'),
    ("Oppført som eier av bollig", "Oppført som eier av bolig"),
    ("Døpt i Alta", "Døbt i Alta"),
]
B = [
    ("Far var Ole Hansen", "Far var da Ole Hansen"),          # innsatt småord
    ("Han bodde i en gård", "Han bodde i gård"),               # fjernet småord
    ("Han bodde på gården og var fisker", "Han var fisker og bodde på gården"),  # omordning
    ("Han bodde i Alta", "Han hadde sitt hjem i Alta"),        # omformulering uten sensitive ord
    ("Han var fisker", "Han var fisker og bonde"),             # nytt yrke innsatt (liten forbokstav): begrensning
]
C = [
    ("Far var Ole Hansen", "Far var Ole Johan Hansen"),        # innsatt navn
    ("Døpt i Alta", "Døpt i Alta 1791"),                       # innsatt årstall
    ("Hun bodde i Alta", "Hun bodde trolig i Alta"),           # usikkerhetsmarkør
    ("Hun bodde i Alta", "Hun bodde i Tromsø"),                # byttet sted
    ("Far var Ole Hansen", "Mor var Ole Hansen"),              # slektskapsord
    ("Fadder: Karen Olsdatter", "Fadder: Karin Olsdatter"),    # annet navn
    ("Fadder: Ole Hansen", "Fadder: Hansen"),                  # fjernet navn
    ("Døpt 1791", "Døpt 1792"),                                # årstall
    ("Alder 37 år", "Alder 38 år"),                            # alder
    ("Gift med Ola", "Ugift med Ola"),                         # sivilstand
    ("Gift med Ola", "Enke etter Ola"),
    ("Oppført", "Ikke oppført"),                               # negasjon
    ("Han var fisker", "Han var bonde"),                       # byttet yrke
    ("Svigerfar var Ola", "Farfar var Ola"),                   # slektskap
    ("Dokumentert som far", "Avkreftet som far"),              # bevisstyrke
    ("Han bodde i Alta", "Han bodde mulig i Alta"),
    ("Han var født i Alta", "Han var antatt født i Alta"),
    ("Han bodde i Alta", "Han bodde i Alta, 1500 kr"),
]


class Klassifisering(unittest.TestCase):
    def test_klasse_a(self):
        for a, b in A:
            with self.subTest(a=a, b=b):
                self.assertEqual(hid.klassifiser(a, b)[0], "A", hid.klassifiser(a, b))

    def test_klasse_b(self):
        for a, b in B:
            with self.subTest(a=a, b=b):
                self.assertEqual(hid.klassifiser(a, b)[0], "B", hid.klassifiser(a, b))

    def test_klasse_c(self):
        for a, b in C:
            with self.subTest(a=a, b=b):
                self.assertEqual(hid.klassifiser(a, b)[0], "C", hid.klassifiser(a, b))

    def test_begrunnelse_er_tekst(self):
        for a, b in A + B + C:
            kl, grunn = hid.klassifiser(a, b)
            self.assertTrue(isinstance(grunn, str) and grunn, (a, b))

    def test_tekstretting_bare_for_a(self):
        for a, b in A:
            with self.subTest(a=a, b=b):
                self.assertTrue(hid.tekstretting(a, b))
        for a, b in B + C:
            with self.subTest(a=a, b=b):
                self.assertFalse(hid.tekstretting(a, b))


def p7(*h):
    return [{"nr": 7, "hendelser": list(h)}]


class Vurdering(unittest.TestCase):
    def sjekk(self, gammel, ny):
        reg = hid.tom()
        eid = hid.koble(reg, p7(("01.01.1900", gammel, X, "https://e.x/1", "S")))[0][0]
        return eid, hid.analyser(reg, p7(("01.01.1900", ny, X, "https://e.x/1", "S"))), reg

    def test_lik_skrivemate_gir_ikke_automatisk_id(self):
        for a, b in [("Han var eier av gården", "Han var leier av gården"),
                     ("Registrert innvandring i 1843", "Registrert utvandring i 1843"),
                     ("Han bodde i byen", "Han bodde i bygden"),
                     ("Far var Ane", "Far var Anne")]:
            for gammel, ny in [(a, b), (b, a)]:
                with self.subTest(gammel=gammel, ny=ny):
                    eid, r, _ = self.sjekk(gammel, ny)
                    self.assertNotIn(eid, r["sterk"])
                    self.assertIn(eid, r["uavklart"])

    def test_innsatt_navn_arver_ikke_id(self):
        eid, r, _ = self.sjekk("Brudens far var Ole Hansen fra Alta", "Brudens far var Ole Johan Hansen fra Alta")
        self.assertNotIn(eid, r["sterk"])
        self.assertEqual(r["uavklart"][eid][0][0], "endret")

    def test_klasse_b_blir_svak(self):
        eid, r, _ = self.sjekk("Far var Ole Hansen", "Far var da Ole Hansen")
        self.assertNotIn(eid, r["sterk"])
        self.assertEqual(r["uavklart"][eid][0][0], "svak")

    def test_klasse_a_blir_sterk(self):
        eid, r, _ = self.sjekk("Far var Ole Hansen", "Far var Ole Hanssen")
        self.assertIn(eid, r["sterk"])

    def test_rapport_viser_klasse_og_begrunnelse(self):
        eid, r, reg = self.sjekk("Hun bodde i Alta", "Hun bodde trolig i Alta")
        tekst = hid.rapport(reg, r)
        self.assertIn("klasse C", tekst)
        self.assertIn("ny ID", tekst)
        self.assertIn("trolig", tekst)


if __name__ == "__main__":
    unittest.main()
