"""Syntetiske tester for scripts/csvkontroll.py (ingen personopplysninger)."""
import os, tempfile, unittest, importlib.util, contextlib, io, json

ROT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location("csvkontroll", os.path.join(ROT, "scripts", "csvkontroll.py"))
ck = importlib.util.module_from_spec(spec); spec.loader.exec_module(ck)


class Basis(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory(); self.addCleanup(self.d.cleanup)

    def skriv(self, navn, tekst):
        p = os.path.join(self.d.name, navn)
        with open(p, "w", encoding="utf-8") as f:
            f.write(tekst)
        return p

    def kjor(self, *args):
        ut = io.StringIO()
        with contextlib.redirect_stdout(ut):
            kode = ck.main(list(args))
        return kode, ut.getvalue()

    def koder(self, spec):
        return [f[2] for f in ck.kontroller(spec, self.d.name)]


class Tester(Basis):
    def test_ren_fil(self):
        p = self.skriv("a.csv", 'id;navn;dato\n1;A;2020-01-02\n2;"B; C";2020-02-30x\n')
        k, ut = self.kjor(p, "--unik", "id")
        self.assertEqual(k, 0, ut)

    def test_kolonneantall(self):
        p = self.skriv("a.csv", "id;navn\n1;A;ekstra\n2;B\n")
        k, ut = self.kjor(p)
        self.assertEqual(k, 1)
        self.assertIn("a.csv:2: kolonneantall", ut)
        self.assertNotIn("a.csv:3", ut)

    def test_delimiter_detektering(self):
        p = self.skriv("a.csv", "id,navn\n1,A\n")
        self.assertEqual(ck.detekter(p), ",")
        self.assertIn("skilletegn", self.koder({"filer": [{"fil": "a.csv", "delimiter": ";"}]}))

    def test_unik_og_obligatorisk(self):
        self.skriv("a.csv", "id;navn\n1;A\n1;\n")
        k = self.koder({"filer": [{"fil": "a.csv", "unik": ["id"], "obligatorisk": ["navn"]}]})
        self.assertEqual(sorted(k), ["obligatorisk", "unik"])

    def test_dato(self):
        self.skriv("a.csv", "d\n2020-02-29\n2021-02-29\n2020-05\n\n")
        self.assertEqual(self.koder({"filer": [{"fil": "a.csv", "dato": ["d"]}]}), ["dato", "dato"])
        self.assertEqual(self.koder({"filer": [{"fil": "a.csv", "dato": ["d"], "delvis": True}]}), ["dato"])

    def test_tillatt_og_monster(self):
        self.skriv("a.csv", "s;b\nok;C1234567_00001\nfeil;X1\n")
        k = self.koder({"filer": [{"fil": "a.csv", "tillatt": {"s": ["ok"]}, "monster": {"b": r"C\d{7}_\d{5}"}}]})
        self.assertEqual(sorted(k), ["monster", "tillatt"])

    def test_ukjent_kolonne(self):
        self.skriv("a.csv", "a\n1\n")
        self.assertIn("kolonne", self.koder({"filer": [{"fil": "a.csv", "unik": ["finnes_ikke"]}]}))

    def test_kryssreferanse(self):
        self.skriv("a.csv", "ref\nx1\nx9\n")
        self.skriv("b.csv", "id\nx1\nx2\n")
        s = {"filer": [{"fil": "a.csv", "ref": [{"kol": "ref", "fil": "b.csv", "kol_i_fil": "id"}]}]}
        f = ck.kontroller(s, self.d.name)
        self.assertEqual([(x[1], x[2]) for x in f], [(3, "ref")])

    def test_spec_og_exitkode(self):
        self.skriv("a.csv", "id\n1\n1\n")
        sp = self.skriv("spec.json", json.dumps({"filer": [{"fil": "a.csv", "unik": ["id"]}]}))
        k, ut = self.kjor("--spec", sp)
        self.assertEqual(k, 1)
        self.assertIn("unik", ut)

    def test_bruksfeil(self):
        self.assertEqual(self.kjor()[0], 2)
        self.assertEqual(self.kjor(os.path.join(self.d.name, "mangler.csv"))[0], 2)

    def test_sitering_feil(self):
        self.skriv("a.csv", 'a;b\n"x"y;1\n')
        self.assertIn("sitering", self.koder({"filer": [{"fil": "a.csv"}]}))


if __name__ == "__main__":
    unittest.main()
