from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile
import unittest

SKRIPT = Path(__file__).resolve().parents[1] / "assets/latex/anetabell.py"
m = runpy.run_path(str(SKRIPT))


def eksempel():
    return dict(P=[dict(nr=1, navn="Utelatt", liv="", levende=True),
                   dict(nr=2, navn="A & B_1", liv="1801–1870"),
                   dict(nr=4, navn="C", liv="1770–1840"),
                   dict(nr=5, navn="D", liv="1771–1841")],
                TABELL_NUMRE=[2, 4, 5],
                ANETAP=[dict(ane=10, samme_som=4, bevis=1, identitet=2,
                             status="mulig", grunnlag="Sammenlign de to radene")])

class Anetabell(unittest.TestCase):
    def test_visning(self):
        d = eksempel()
        s = m["tabell"](d)
        self.assertIn(r"A \& B\_1", s)
        self.assertNotIn("Utelatt", s)
        self.assertIn("mulig (bevis 1, identitet 2)", s)
        self.assertNotIn("dokumentert", s)
        d["TABELL_NUMRE"].append(1)
        with self.assertRaises(ValueError):
            m["tabell"](d)

    def test_modell(self):
        for felt in [dict(ane=8), dict(ane=5), dict(samme_som=20), dict(identitet=5),
                     dict(status="dokumentert"), dict(grunnlag="")]:
            d = eksempel()
            d["ANETAP"][0].update(felt)
            with self.subTest(felt=felt), self.assertRaises(ValueError):
                m["modell"](d)

    def test_krav_til_opphav(self):
        d = eksempel()
        a = d["ANETAP"][0]
        a.update(status="sannsynlig", opphav=["X", " x "], bevis=2)
        self.assertTrue(m["avvik"](d))
        a.update(opphav=["X", "Y"])
        self.assertFalse(m["avvik"](d))
        a.update(motstrid="uløst")
        self.assertTrue(m["avvik"](d))

    def test_dato_og_foreldre(self):
        d = eksempel()
        d["PASTANDER"] = [dict(nr=2, felt=felt, verdi=v, kilde="k")
                          for felt, v in [("født", "1801"), ("født", "1801-01-01"),
                                          ("døpt", "1801-01-02"), ("mor", 5)]]
        self.assertFalse(m["avvik"](d))
        d["PASTANDER"].extend([dict(nr=2, felt="født", verdi="1801-02", kilde="k2"),
                               dict(nr=2, felt="mor", verdi=4, kilde="k3")])
        self.assertEqual(len(m["avvik"](d)), 2)
        with self.assertRaises(ValueError):
            m["tidsrom"]("1900-02-29")

    def test_utdatert_og_håndskrevet(self):
        with tempfile.TemporaryDirectory() as tmp:
            rot = Path(tmp)
            kilde, ut = rot / "p.py", rot / "tabell.tex"
            def kjør(flagg):
                return subprocess.run([sys.executable, SKRIPT, kilde, flagg, ut], capture_output=True).returncode
            kilde.write_text("globals().update(" + repr(eksempel()) + ")")
            self.assertEqual(kjør("--skriv"), 0)
            self.assertEqual(kjør("--sjekk"), 0)
            kilde.write_text(kilde.read_text().replace("1801", "1802"))
            self.assertEqual(kjør("--sjekk"), 1)
            self.assertEqual(kjør("--skriv"), 0)
            ut.write_text("egen tekst")
            self.assertEqual(kjør("--skriv"), 2)
            self.assertEqual(ut.read_text(), "egen tekst")

    @unittest.skipUnless(shutil.which("xelatex") and shutil.which("kpsewhich")
                         and subprocess.run(["kpsewhich", "longtable.sty"], capture_output=True).returncode == 0,
                         "krever XeLaTeX med longtable")
    def test_latex(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "bok.tex").write_text(r"\documentclass{article}\usepackage{longtable}\begin{document}" +
                                             "\n" + m["tabell"](eksempel()) + r"\end{document}")
            r = subprocess.run(["xelatex", "-halt-on-error", "-interaction=nonstopmode", "bok.tex"],
                               cwd=tmp, capture_output=True)
            self.assertEqual(r.returncode, 0, r.stdout[-500:])
            if shutil.which("pdftotext"):
                tekst = subprocess.check_output(["pdftotext", "bok.pdf", "-"], cwd=tmp).decode()
                self.assertIn("1801", tekst)
                self.assertIn("mulig", tekst)
                self.assertNotIn("Utelatt", tekst)
