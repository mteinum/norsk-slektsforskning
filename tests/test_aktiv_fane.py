"""Aktiv fane etter eksplisitt godkjenning, testet med simulerte faner (ingen nettleser kontaktes)."""
import contextlib, io, json, os, runpy, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch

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
        self.assertEqual(Path(fil).read_text(), "4242")
        m["slipp"](fil)
        self.assertFalse(os.path.exists(fil))
        self.assertFalse(os.path.exists(os.path.dirname(fil)))

    def test_ugyldig_id_avvises(self):
        self.assertTrue(m["kontroller_fane"]("1; do shell script", self.D, Simulert({}, 0)).startswith("stopp"))

    def test_eksisterende_modi_uendret(self):
        self.assertEqual(m["velg"](manuell=True, chrome=True)[0], "manuell")
        self.assertEqual(m["velg"]()[0], "manuell")


HEMMELIG = "https://sok.riksarkivet.se/bildvisning/R0001?token=HEMMELIGTOKEN123&q=levende#frag-ABC"


class VertsnavnBareAppleScript(unittest.TestCase):
    """AppleScript skal returnere bare vertsnavn; ingen URL-deler skal vises eller lagres."""
    D = ["riksarkivet.se"]
    DELER = ("HEMMELIGTOKEN123", "levende", "frag-ABC", "bildvisning", "https://")

    def test_applescript_henter_ikke_full_url_ut_av_chrome(self):
        for skript in (m["AS_AKTIV"], m["AS_FANE"]):
            self.assertIn("my vert(URL of", skript)
            self.assertNotIn("{id, URL}", skript)
            self.assertNotIn("then return URL of", skript)

    @unittest.skipUnless(shutil.which("osascript") and sys.platform == "darwin", "krever osascript")
    def test_applescript_handler_gir_bare_vert(self):
        fasit = {HEMMELIG: "sok.riksarkivet.se", "https://u:p@a.b.no:8080/x?y=1": "a.b.no",
                 "https://h.no?q=1": "h.no", "https://h.no#f": "h.no", "about:blank": "", "": ""}
        for url, vert in fasit.items():
            r = subprocess.run(["osascript", "-e", m["AS_VERT"] + 'return my vert("%s")' % url],
                               capture_output=True, text=True, timeout=15)
            self.assertEqual(r.stdout.strip(), vert, url)

    def _kjør_main(self, argv, fake):
        ut, feil = io.StringIO(), io.StringIO()
        with patch.object(sys, "argv", ["nettleservalg.py"] + argv), patch("platform.system", return_value="Darwin"), \
                patch("shutil.which", return_value="/usr/bin/osascript"), patch.object(subprocess, "run", fake), \
                contextlib.redirect_stdout(ut), contextlib.redirect_stderr(feil):
            m["main"]()
        return ut.getvalue(), feil.getvalue()

    def _fake(self, svar_aktiv, svar_fane=None, stderr="", kode=0):
        def fake(cmd, **kw):
            skript = cmd[-1]
            tekst = svar_aktiv if "active tab of front window" in skript else (svar_fane if svar_fane is not None else svar_aktiv.split(", ", 1)[-1])
            return subprocess.CompletedProcess(cmd, kode, stdout=tekst + "\n", stderr=stderr)
        return fake

    def _sjekk_ingen_lekkasje(self, *tekster):
        for t in tekster:
            for del_ in self.DELER:
                self.assertNotIn(del_, t)

    def test_aktiv_fane_skriver_bare_id_til_fil_og_vert_til_stdout(self):
        ut, feil = self._kjør_main(["--aktiv-fane", "--domener", "riksarkivet.se"], self._fake("77, sok.riksarkivet.se"))
        d = json.loads(ut)
        self.assertEqual(d["domene"], "sok.riksarkivet.se")
        self._sjekk_ingen_lekkasje(ut, feil)
        self.assertEqual(oct(os.stat(d["fanefil"]).st_mode & 0o777), "0o600")
        self.assertEqual(Path(d["fanefil"]).read_text(), "77")
        # kontroll og slipp
        ut2, feil2 = self._kjør_main(["--kontroller-fane", d["fanefil"], "--domener", "riksarkivet.se"], self._fake("77, sok.riksarkivet.se"))
        self.assertEqual(json.loads(ut2)["status"], "ok")
        self._kjør_main(["--slipp", d["fanefil"]], self._fake(""))
        self.assertFalse(os.path.exists(d["fanefil"]))

    def test_forsvar_i_dybden_selv_om_chrome_skulle_gi_full_url(self):
        ut, feil = self._kjør_main(["--aktiv-fane", "--domener", "riksarkivet.se"], self._fake("78, " + HEMMELIG))
        d = json.loads(ut)
        self.assertEqual(d["domene"], "sok.riksarkivet.se")
        self._sjekk_ingen_lekkasje(ut, feil, Path(d["fanefil"]).read_text())
        self._kjør_main(["--slipp", d["fanefil"]], self._fake(""))

    def test_avvist_domene_og_navigert_fane_viser_bare_vert(self):
        ut, feil = self._kjør_main(["--aktiv-fane", "--domener", "riksarkivet.se"],
                                   self._fake("5, https://evil.example.com/a?token=HEMMELIGTOKEN123#frag-ABC"))
        self.assertIn("evil.example.com", ut)
        self._sjekk_ingen_lekkasje(ut, feil)
        fil = m["lagre_midlertidig"]("5")
        ut, feil = self._kjør_main(["--kontroller-fane", fil, "--domener", "riksarkivet.se"],
                                   self._fake("5, x", svar_fane="https://evil.example.com/bildvisning/?token=HEMMELIGTOKEN123#frag-ABC"))
        self.assertIn("navigert", ut)
        self._sjekk_ingen_lekkasje(ut, feil)
        self.assertFalse(os.path.exists(fil))     # stopp sletter fanefila

    def test_feilmeldinger_inneholder_ikke_url(self):
        # osascript feiler med stderr som inneholder en URL
        ut, feil = self._kjør_main(["--aktiv-fane", "--domener", "riksarkivet.se"],
                                   self._fake("", stderr="execution error: " + HEMMELIG + " (-1728)", kode=1))
        self._sjekk_ingen_lekkasje(ut, feil)
        # unntak med URL i meldingen
        def kaster(_):
            raise RuntimeError("feil ved " + HEMMELIG)
        fid, grunn = m["aktiv_fane"](self.D, kaster)
        self.assertIsNone(fid); self._sjekk_ingen_lekkasje(grunn)
        self._sjekk_ingen_lekkasje(m["kontroller_fane"]("9", self.D, kaster))

    def test_gjenbruk_etter_fokusbytte(self):
        ut, _ = self._kjør_main(["--aktiv-fane", "--domener", "arkiv.example"],
                                self._fake("42, arkiv.example"))
        fil = json.loads(ut)["fanefil"]
        self.addCleanup(m["slipp"], fil)

        def sjekk(cmd, **kw):
            self.assertNotIn("active tab", cmd[-1])
            self.assertIn('is "42"', cmd[-1])
            return self._fake("99, annet.example", "arkiv.example")(cmd, **kw)

        for _ in range(2):
            ut, _ = self._kjør_main(["--kontroller-fane", fil, "--domener", "arkiv.example"], sjekk)
            self.assertEqual(json.loads(ut)["status"], "ok")

    def test_manuell_eller_manglende_domene_kontakter_ikke_chrome(self):
        fil = m["lagre_midlertidig"]("42")
        self.addCleanup(m["slipp"], fil)
        def avvis(*args, **kwargs):
            self.fail("Chrome ble kontaktet")
        for ekstra in ([], ["--manuell", "--domener", "arkiv.example"]):
            ut, _ = self._kjør_main(["--kontroller-fane", fil] + ekstra, avvis)
            self.assertTrue(json.loads(ut)["status"].startswith("stopp"))
            self.assertTrue(os.path.exists(fil))

    def test_chrome_js_følger_valgt_id_ved_vindusbytte(self):
        skript = (ROT / "scripts" / "chrome-js.sh").read_text()
        self.assertNotIn("front window whose", skript)
        self.assertIn("repeat with w in windows", skript)
        self.assertIn("if (id of t as text) is tid then", skript)
        self.assertNotIn("as integer", skript)
        self.assertNotIn("active tab", skript)

    def test_nb_leser_bruker_leseren_og_ikke_bildetjenesten(self):
        skript = (ROT / "scripts" / "nb-leser.sh").read_text()
        self.assertIn("chrome-js.sh", skript)
        self.assertIn("if (id of t as text) is tid then", skript)
        self.assertIn("www.nb.no/items/", skript)
        for forbudt in ("services/image", "fetch(", "active tab", "curl"):
            self.assertNotIn(forbudt, skript)

    def test_lukket_fane_stopper(self):
        fil = m["lagre_midlertidig"]("6")
        ut, _ = self._kjør_main(["--kontroller-fane", fil, "--domener", "riksarkivet.se"], self._fake("6, x", svar_fane=""))
        self.assertIn("lukket", ut)
        self.assertFalse(os.path.exists(fil))

    def test_domene_returnerer_aldri_sti_eller_query(self):
        for verdi in (HEMMELIG, "sok.riksarkivet.se", "https://u:p@sok.riksarkivet.se:8080/x?y"):
            self.assertEqual(m["domene"](verdi), "sok.riksarkivet.se")
        self.assertFalse(m["domene_godkjent"]("https://evil.com/?r=riksarkivet.se", self.D))
        self.assertFalse(m["domene_godkjent"]("evil.com", self.D))


if __name__ == "__main__":
    unittest.main()
