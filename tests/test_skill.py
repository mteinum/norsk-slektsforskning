"""Tester for skill-repoet. Kjør: python3 -m unittest discover -s tests -v"""
import os, re, sys, csv, runpy, tempfile, subprocess, unittest, py_compile, importlib.util

HER = os.path.dirname(os.path.abspath(__file__))
ROT = os.path.dirname(HER)


def last(navn, sti):
    spec = importlib.util.spec_from_file_location(navn, sti)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


class Syntaks(unittest.TestCase):
    def test_python_kompilerer(self):
        for d, _, filer in os.walk(ROT):
            if "/.git" in d:
                continue
            for f in filer:
                if f.endswith(".py"):
                    py_compile.compile(os.path.join(d, f), doraise=True)

    def test_shell_syntaks(self):
        for f in os.listdir(os.path.join(ROT, "scripts")):
            if f.endswith(".sh"):
                r = subprocess.run(["zsh", "-n", os.path.join(ROT, "scripts", f)], capture_output=True)
                self.assertEqual(r.returncode, 0, f"{f}: {r.stderr.decode()}")


class IngenFamiliedata(unittest.TestCase):
    """Generelle filer skal ikke inneholde prosjektspesifikke navn.
    Navnene som skal sperres, ligger i tests/sperreliste.local (én per linje, ikke i git)
    eller i miljøvariabelen SLEKT_SPERRELISTE (kommaseparert)."""

    def sperreliste(self):
        ord_ = [s.strip() for s in os.environ.get("SLEKT_SPERRELISTE", "").split(",") if s.strip()]
        f = os.path.join(HER, "sperreliste.local")
        if os.path.exists(f):
            ord_ += [l.strip() for l in open(f, encoding="utf-8") if l.strip() and not l.startswith("#")]
        return ord_

    def test_ingen_sperrede_ord(self):
        ord_ = self.sperreliste()
        if not ord_:
            self.skipTest("ingen sperreliste (tests/sperreliste.local eller SLEKT_SPERRELISTE)")
        treff = []
        for d, _, filer in os.walk(ROT):
            if "/.git" in d or "/tests" in d or "__pycache__" in d:
                continue
            for f in filer:
                if f in ("LICENSE",) or f.endswith((".jpg", ".png", ".pdf")):
                    continue
                if f == "README.md":
                    continue  # README nevner forfatteren og GitHub-brukeren
                t = open(os.path.join(d, f), encoding="utf-8", errors="ignore").read().lower()
                for o in ord_:
                    if o.lower() in t:
                        treff.append(f"{os.path.relpath(os.path.join(d, f), ROT)}: {o}")
        self.assertEqual(treff, [])


class Arkivbestilling(unittest.TestCase):
    def setUp(self):
        self.m = last("arkivbestilling", os.path.join(ROT, "scripts", "arkivbestilling.py"))
        self.dir = tempfile.mkdtemp()
        self.fil = os.path.join(self.dir, "r.csv")

    def kjør(self, *a):
        return subprocess.run([sys.executable, os.path.join(ROT, "scripts", "arkivbestilling.py"), self.fil, *a], capture_output=True, text=True)

    def test_na_grenser(self):
        rader = [{"ID": "AB01", "Institusjon": "Arkivverket", "Status": "Identifisert", "Dato sendt": ""}]
        sak = dict(ID="AB01", Del="1", Skjema="Generell", Tid="1900", Sted="By",
                   Politisak="Nei", Merknad="", Kort="å"*230, Innsyn="i"*300, Kilder="k"*200)
        self.assertFalse(self.m.na_sjekk(rader, [sak]))
        for k in ("Kort", "Innsyn", "Kilder"):
            self.assertTrue(self.m.na_sjekk(rader, [{**sak, k: sak[k]+"x"}]))
        self.assertTrue(self.m.na_sjekk(rader, [dict(sak, Kort="a"*229+"😀")]))
        self.assertTrue(self.m.na_sjekk(rader, [dict(sak, Innsyn="")]))
        self.assertTrue(self.m.na_sjekk(rader, [dict(sak, Politisak="ukjent")]))
        self.assertFalse(self.m.na_sjekk(rader, [dict(sak, Kilder="")]))

    def test_na_dekning_og_sendestatus(self):
        r = {"ID": "AB-01", "Institusjon": "Nasjonalarkivet", "Status": "Utkast klart", "Dato sendt": ""}
        sak = dict(ID="AB-01", Del="1", Skjema="Skifte", Tid="1900", Sted="By",
                   Politisak="Nei", Merknad="", Kort="Bo", Innsyn="Kopi", Kilder="")
        self.assertTrue(self.m.na_sjekk([r], []))
        self.assertTrue(self.m.na_sjekk([r], [sak, sak]))
        self.assertFalse(self.m.na_sjekk([r], [sak, dict(sak, Del="2", Innsyn="Annen sak")]))
        self.assertTrue(self.m.na_sjekk([dict(r, Status="Sendt", **{"Dato sendt": "2026-12-01"})], [sak]))
        self.assertFalse(self.m.na_sjekk([dict(r, Institusjon="Museum")], []))

    def test_flyt_og_sjekk(self):
        self.assertEqual(self.kjør("init").returncode, 0)
        self.assertEqual(self.kjør("add", "X-01", "Institusjon=Arkiv", "Dokumentbeskrivelse=D", "Prioritet=1").returncode, 0)
        self.assertEqual(self.kjør("check").returncode, 0)
        self.kjør("set", "X-01", "Status=Sendt")
        r = self.kjør("check")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("uten Dato sendt", r.stdout)
        self.kjør("set", "X-01", "Dato sendt=2026-01-02")
        self.assertEqual(self.kjør("check").returncode, 0)

    def test_ugyldig_status_og_dato(self):
        self.kjør("init")
        self.kjør("add", "X-02", "Institusjon=A", "Dokumentbeskrivelse=D", "Prioritet=1", "Status=Ferdig", "Dato sendt=2.1.2026")
        r = self.kjør("check")
        self.assertIn("ugyldig status", r.stdout)

    def test_deterministisk(self):
        self.kjør("init")
        self.kjør("add", "B", "Institusjon=A", "Dokumentbeskrivelse=D", "Prioritet=1")
        self.kjør("add", "A", "Institusjon=A", "Dokumentbeskrivelse=D", "Prioritet=1")
        rader = list(csv.DictReader(open(self.fil, encoding="utf-8")))
        self.assertEqual([r["ID"] for r in rader], ["A", "B"])


class Bevisvurdering(unittest.TestCase):
    def setUp(self):
        self.m = last("bevisvurdering", os.path.join(ROT, "scripts", "bevisvurdering.py"))

    def test_gyldig(self):
        f, a = self.m.valider({"kildetype": "O", "bevis": 4, "identitet": 4, "begrunnelse": "lest"}, "S")
        self.assertEqual((f, a), ([], []))

    def test_mangler_og_ugyldig(self):
        f, _ = self.m.valider({"kildetype": "X", "bevis": 7})
        self.assertTrue(any("kildetype" in x for x in f))
        self.assertTrue(any("bevis" in x for x in f))
        self.assertTrue(any("begrunnelse" in x for x in f))

    def test_katalog_kan_ikke_gi_direkte_bevis_uten_advarsel(self):
        _, a = self.m.valider({"kildetype": "K", "bevis": 4, "begrunnelse": "x"}, "S")
        self.assertTrue(a)

    def test_samtidig_men_usikker_identitet(self):
        _, a = self.m.valider({"kildetype": "A", "bevis": 4, "identitet": 2, "begrunnelse": "x"}, "S")
        self.assertTrue(any("identiteten" in x for x in a))
        self.assertEqual(self.m.samlet({"bevis": 4, "identitet": 2}), 2)


class Gjelder(unittest.TestCase):
    def test_gjelder_valideres(self):
        bv = runpy.run_path(os.path.join(ROT, "scripts", "bevisvurdering.py"))
        v = {"kildetype": "O", "bevis": 4, "begrunnelse": "x", "gjelder": "h:0123abcd"}
        self.assertEqual(bv["valider"](v)[0], [])
        v["gjelder"] = "EVT-1"
        self.assertTrue(bv["valider"](v)[0])


class Kildeavhengighet(unittest.TestCase):
    def setUp(self):
        self.m = last("bevisvurdering", os.path.join(ROT, "scripts", "bevisvurdering.py"))

    def test_felles_opphav_teller_en_gang(self):
        v = [{"avhengighetstype": "felles_opphav", "opphav": "tapsliste X"},
             {"avhengighetstype": "felles_opphav", "opphav": "tapsliste X"},
             {"avhengighetstype": "avledet", "opphav": "tapsliste X"}]
        self.assertEqual(self.m.uavhengige(v), 1)

    def test_uavhengige_telles_hver(self):
        v = [{"avhengighetstype": "original", "kilde_id": "SRC-1"}, {"avhengighetstype": "uavhengig", "kilde_id": "SRC-2"},
             {"avhengighetstype": "ukjent", "kilde_id": "SRC-3"}]
        self.assertEqual(self.m.uavhengige(v), 2)

    def test_ugyldig_type_og_dato(self):
        f, a = self.m.valider({"kildetype": "B", "bevis": 2, "begrunnelse": "x", "avhengighetstype": "kanskje", "vurdert": "17.12.2026"})
        self.assertTrue(any("avhengighetstype" in x for x in f))
        self.assertTrue(any("vurdert" in x for x in f))
        _, a = self.m.valider({"kildetype": "B", "bevis": 2, "begrunnelse": "x", "avhengighetstype": "avledet"})
        self.assertTrue(any("opphav" in x for x in a))


class LatexMal(unittest.TestCase):
    def test_mal_har_bare_generelle_bibposter(self):
        t = open(os.path.join(ROT, "assets", "latex", "lag_latex.py"), encoding="utf-8").read()
        fast = t[t.index("FAST = OrderedDict(["):t.index("BIB.update(FAST)")]
        nøkler = set(re.findall(r"^ \('([\w-]+)'", fast, re.M))
        generelle = {f"ft{y}" for y in (1801, 1845, 1865, 1875, 1891, 1900, 1910, 1920)} | {
            "slektogdata-gravminner", "da-dode", "kartverket-stedsnavn", "osm"}
        self.assertTrue(nøkler, "fant ingen FAST-poster")
        self.assertLessEqual(nøkler, generelle, f"prosjektspesifikke poster i malen: {nøkler - generelle}")
        self.assertIn("kilder_prosjekt.py", t)

    def test_eksempel_prosjektfil_lastes(self):
        d = last("kp", os.path.join(ROT, "assets", "latex", "kilder_prosjekt-eksempel.py"))
        for k in ("REGLER", "BIB", "BYGDEBOK"):
            self.assertTrue(hasattr(d, k))
        self.assertIn(d.BYGDEBOK, d.BIB)
        for rx, f in d.REGLER:
            re.compile(rx)

    def test_makroer_definert(self):
        t = open(os.path.join(ROT, "assets", "latex", "oppsett.tex"), encoding="utf-8").read()
        for mak in ("Bygdebokkilde", "BygdebokKort", "Hovedperson"):
            self.assertIn("\\newcommand{\\" + mak + "}", t)


if __name__ == "__main__":
    unittest.main()
