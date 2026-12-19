import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

S = Path(__file__).resolve().parents[1] / "scripts"


def h(d, tekst, kilde="Bok", url=None, merke="S", *ekstra):
    return [d, tekst, kilde, url, merke, *ekstra]


def p(*rader, nr=1, **felt):
    return dict(nr=nr, navn="Testnavn", hendelser=list(rader), **felt)


class Kontroller(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.rot = Path(tmp.name)
        self.fil = self.rot / "p.json"

    def kall(self, *args, program="kvalitetskontroll", kode=0):
        a = subprocess.run([sys.executable, S / (program + ".py"), *args],
                           cwd=self.rot, capture_output=True, text=True)
        self.assertEqual(a.returncode, kode, a.stderr + a.stdout)
        self.assertNotIn("Traceback", a.stderr)
        self.assertNotIn("Testnavn", a.stdout)
        return a.stdout

    def funn(self, *personer, rapport=None, **kwargs):
        self.fil.write_text(json.dumps(list(personer)))
        ut = self.kall("--personer", self.fil, "--format", "json",
                       *(["--rapport", rapport] if rapport else []), **kwargs)
        return {r["kode"] for r in json.loads(ut)["funn"]}

    def test_foedselskonflikt(self):
        a = p(h("1840-03-14", "Født"), h("1840-03-17", "Født"), liv="1840 – 1919")
        self.assertEqual(self.funn(a, program="kronologikontroll"), {"motstridende_fodselsdatoer"})

    def test_alder(self):
        a = p(h("1880-07-03", "Født"), h("1940-03-04", "Døde 60 år gammel"))
        self.assertIn("alder", self.funn(a))
        a["hendelser"][1][1] = "Døde 59 år gammel"
        self.assertFalse(self.funn(a))

    def test_dato(self):
        self.assertIn("ugyldig_dato", self.funn(p(h("1900-02-29", "Født")), kode=1))
        self.assertFalse(self.funn(p(h("2000-02-29", "Født"))))

    def test_ukjent_og_usikkert(self):
        self.assertFalse(self.funn(p(h("1876", "Født"), h("1830", "Født", merke="T"),
                                     liv="ca. 1875 – ?")))

    def test_posthum(self):
        self.assertIn("posthumt_barn", self.funn(p(liv="1890-04-01 – ?", far=2),
                                                 p(nr=2, liv="1860 – 1890-01-01")))

    def test_foer_mor(self):
        self.assertIn("barn_for_forelder", self.funn(p(liv="1800 – ?", foreldre="Mor (3)"),
                                                    p(nr=3, liv="1801 – ?"), kode=1))

    def test_tvillinger(self):
        a = p(mor=8, fodt="1880-02-04")
        self.assertFalse(self.funn(a, p(nr=2, mor=8, fodt="1880-02-04")))
        self.assertIn("kort_intervall", self.funn(a, p(nr=2, mor=8, fodt="1880-04-04")))

    def test_annen_person(self):
        self.assertEqual(self.funn(p(h("1880", "Begravet: «Testnavn»"), liv="1830 – 1900")),
                         {"sjekk_person"})

    def test_referanser(self):
        u = "https://media.digitalarkivet.no/view/123/"
        a = h("1800", "Far", "Klokkerbok, fol. 4 nr. 7", u+"8")
        b = h("1800", "Mor", "Ministerialbok, fol. 4 nr. 7", u+"9")
        self.assertEqual(self.funn(p(a, b), program="kildekonsistens"), {"boktype", "bildenummer"})
        self.assertFalse(self.funn(p(a, h("1800", "Bror", "Klokkerbok, fol. 4 nr. 8", u+"9"))))

    def test_samme_side(self):
        u = "https://media.digitalarkivet.no/view/123/9"
        self.assertFalse(self.funn(p(h("1800", "A", "s. 6 nr. 1", u), h("1800", "B", "s. 6 nr. 2", u))))
        self.assertIn("bilde_url", self.funn(p(h("1800", "A", "bilde 8", u))))

    def test_transkripsjon(self):
        def rad(t):
            return h("1800", "Dåp", "Bok", None, "S", dict(transkripsjon_id="F1", transkripsjon=t))
        self.assertEqual(self.funn(p(rad("Testnavn"), rad("Annet"))), {"transkripsjon"})

    def test_fritekst(self):
        a = p(h("1810", "Dåp (sannsynlig), identitet 3"), usikkert=["Dåpen mulig (2)."])
        self.assertIn("mulig_gradavvik", self.funn(a, program="beviskonsistens"))

    def test_samme_paastand(self):
        self.fil.write_text(json.dumps(dict(P=[p()], VURDERINGER=[dict(id="A", bevis=3, identitet=2)])))
        rapport = self.rot / "dok.md"
        rapport.write_text('<!-- vurdering {"id":"A","bevis":2,"identitet":2} -->')
        ut = self.kall("--personer", self.fil, "--rapport", rapport, "--streng", kode=1)
        self.assertIn("ulik_bevis", ut)
        self.assertNotIn("ulik_identitet", ut)

    def test_ugyldig(self):
        self.fil.write_text(json.dumps(dict(P=[p()], VURDERINGER=[dict(id="X", bevis=5)])))
        self.kall("--personer", self.fil, kode=2)

    def test_runde(self):
        self.fil.write_text(json.dumps([p(liv="1901 – 1850")]))
        def mål(op):
            return self.kall(op, "start", "--data", self.fil, program="rundemaaling")
        mål("start")
        self.assertEqual(json.loads(mål("slutt"))["kvalitet"]["antall"], {"feil": 1})
