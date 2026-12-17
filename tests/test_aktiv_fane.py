"""Aktiv fane etter eksplisitt godkjenning, testet med simulerte faner (ingen nettleser kontaktes)."""
import os, runpy, unittest
from pathlib import Path

ROT = Path(__file__).resolve().parents[1]
m = runpy.run_path(str(ROT / "scripts" / "nettleservalg.py"))


class Simulert:
    """Simulerer Chrome: faner {id: url}, aktiv fane-id. Registrerer alle AppleScript-kall."""
    def __init__(self, faner, aktiv):
        self.faner, self.aktiv, self.kall = dict(faner), aktiv, []

    def __call__(self, skript):
        self.kall.append(skript)
        if "active tab of front window" in skript:
            return f"{self.aktiv}, {self.faner[self.aktiv]}"
        for fid, url in self.faner.items():
            if f'is "{fid}"' in skript:
                return url
        return ""


class AktivFane(unittest.TestCase):
    D = ["riksarkivet.se", "digitalarkivet.no"]

    def test_godkjent_domene_gir_bare_aktiv_fane(self):
        s = Simulert({11: "https://sok.riksarkivet.se/bildvisning/X", 12: "https://mail.example.com/"}, 11)
        fid, dom = m["aktiv_fane"](self.D, s)
        self.assertEqual((fid, dom), ("11", "sok.riksarkivet.se"))
        self.assertEqual(len(s.kall), 1)
        self.assertNotIn("every tab", s.kall[0])
        self.assertNotIn("12", s.kall[0])

    def test_feil_domene_avvises(self):
        s = Simulert({5: "https://www.example.com/"}, 5)
        fid, grunn = m["aktiv_fane"](self.D, s)
        self.assertIsNone(fid)
        self.assertIn("ikke er godkjent", grunn)

    def test_lignende_domene_avvises(self):
        self.assertFalse(m["domene_godkjent"]("https://riksarkivet.se.evil.com/", self.D))
        self.assertFalse(m["domene_godkjent"]("https://notriksarkivet.se/", self.D))
        self.assertTrue(m["domene_godkjent"]("https://lbiiif.riksarkivet.se/x", self.D))

    def test_kontroll_stopper_ved_lukket_eller_navigert_fane(self):
        s = Simulert({11: "https://sok.riksarkivet.se/a"}, 11)
        self.assertEqual(m["kontroller_fane"]("11", self.D, s), "ok")
        s.faner[11] = "https://www.example.org/"
        self.assertIn("navigert", m["kontroller_fane"]("11", self.D, s))
        del s.faner[11]
        self.assertIn("lukket", m["kontroller_fane"]("11", self.D, s))

    def test_feil_fra_chrome_gir_manuell(self):
        def feiler(_):
            raise RuntimeError("Not authorized to send Apple events")
        fid, grunn = m["aktiv_fane"](self.D, feiler)
        self.assertIsNone(fid)
        self.assertIn("Fikk ikke", grunn)

    def test_fane_id_lagres_midlertidig_og_slettes(self):
        fil = m["lagre_midlertidig"]("4242")
        self.assertEqual(oct(os.stat(fil).st_mode & 0o777), "0o600")
        self.assertEqual(open(fil).read(), "4242")
        m["slipp"](fil)
        self.assertFalse(os.path.exists(fil))
        self.assertFalse(os.path.exists(os.path.dirname(fil)))

    def test_ugyldig_id_avvises(self):
        self.assertTrue(m["kontroller_fane"]("1; do shell script", self.D, Simulert({}, 0)).startswith("stopp"))

    def test_eksisterende_modi_uendret(self):
        self.assertEqual(m["velg"](manuell=True, chrome=True)[0], "manuell")
        self.assertEqual(m["velg"]()[0], "manuell")


if __name__ == "__main__":
    unittest.main()
