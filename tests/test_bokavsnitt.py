"""Generer en miniatyrbok både med og uten prosjektets presentasjonsregler."""
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class Bokavsnitt(unittest.TestCase):
    def test_personside_og_historie(self):
        with tempfile.TemporaryDirectory() as mappe:
            rot = Path(mappe)
            kode = rot / "kode"
            kode.mkdir()
            mal = Path(__file__).resolve().parents[1] / "assets/latex/lag_latex.py"
            skript = rot / "latex/lag_latex.py"
            skript.parent.mkdir()
            shutil.copyfile(mal, skript)
            (kode / "tre.html").write_text('<div class="leg"></div><div class="tekst"></div>')
            (kode / "steder.html").write_text('')
            (kode / "historie.html").write_text((
                '<h4>Ved sjøen</h4><p>Før.</p>'
                '<h4 id="sted">Fjord &amp; fjell</h4><p>Etter.</p>'
            ))
            for fil in ("tidslinje", "etterkommer"):
                (kode / (fil + ".html")).write_text('<p class="kort">Start</p><p class="small">Slutt</p>')
            personer = kode / "personer.py"
            personer.write_text(r"""
P = [dict(nr=1, navn="Eksempel", liv="", rolle="Hovedperson", kort="Før.\n\nEtter.",
          hendelser=[("1800", "A B", "FT 1801", None, "T")], usikkert=["Ukjent.", "Tvil."])]
""")
            for regler in (False, True):
                if regler:
                    with personer.open("a") as f:
                        f.write(r"""
def mellomtittel(s):
    return "Hvor & når" if s in ("Etter.", "Ukjent.", "Tvil.") else ""
def hendelsestekst(s):
    return s.replace(" ", "\n\n")
""")
                subprocess.run([sys.executable, skript], cwd=rot, check=True, stdout=subprocess.PIPE)
                tekst = (rot / "latex/generert/personer.tex").read_text()
                self.assertEqual(tekst.count(r"Hvor \& når"), 3 if regler else 0)
                self.assertEqual(tekst.count(r"\begin{itemize}"), 2 if regler else 1)
                self.assertEqual(tekst.count(r"\end{itemize}"), 2 if regler else 1)
                self.assertIn(r"A\par\smallskip B" if regler else "A B", tekst)
                self.assertIn(" & T ", tekst)
                historie = (rot / "latex/generert/historie.tex").read_text()
                self.assertIn(r"\subsubsection*{Ved sjøen}", historie)
                tittel = r"\subsubsection*{Fjord \& fjell}"
                self.assertEqual(historie.count(tittel), 1)
                self.assertLess(historie.index("Før."), historie.index(tittel))
                self.assertLess(historie.index(tittel), historie.index("Etter."))
