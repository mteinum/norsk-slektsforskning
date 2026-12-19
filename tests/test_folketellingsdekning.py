import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/folketellingsdekning.py"
m = runpy.run_path(str(SCRIPT))
dekning = m["dekning"]


def person(liv="1875 – 1954", *kilder):
    return dict(nr=4, liv=liv, navn="Testnavn", hendelser=[
        ("1891", "FT 1891", kilde, None, merke) for kilde, merke in kilder])


class Dekning(unittest.TestCase):
    def test_tellinger(self):
        p = person("1875 – 1954", ("Folketelling 1875", "S"), ("FT 1910/1920", "T"))
        r = dekning([p])["rader"]
        self.assertEqual([x["år"] for x in r], [1875, 1891, 1900, 1910, 1920])
        self.assertEqual([x["status"] for x in r],
                         ["registrert", "mangler", "mangler", "kontroller", "kontroller"])

    def test_fritekst_og_dobbeltkilde(self):
        p = person("1875 – 1911", ("Kirkebok 1891", "S"), ("FT 1900 og 1910", "B"),
                   ("Folketeljing 1900", "S"))
        r = dekning([p], [1891, 1900, 1910])["rader"]
        self.assertEqual(r[0]["status"], "mangler")
        self.assertEqual(r[1]["merker"], ["B", "S"])
        self.assertEqual(r[2]["status"], "kontroller")

    def test_dato(self):
        r = dekning([person("02.01.1891 – 30.11.1910")])["rader"]
        self.assertEqual([(x["år"], x["alder"]) for x in r], [(1900, "9")])
        self.assertEqual(dekning([person("10.02.1875 – 1892")])["rader"][1]["alder"], "15")

    def test_forbehold(self):
        r = dekning([person("ca. 1843/44 – før 1891")])["rader"]
        self.assertEqual([x["år"] for x in r], [1865, 1875])
        self.assertTrue(all(x["usikker"] for x in r))
        self.assertTrue(dekning([person("1891 – ")])["rader"][0]["usikker"])
        self.assertEqual(dekning([person("")])["rader"], [])
        self.assertTrue(dekning([person("ukjent")])["varsler"])

    def test_avvik(self):
        self.assertTrue(dekning([person("1900 – 1912", ("FT 1891", "S"))])["varsler"])
        with self.assertRaises(ValueError):
            dekning([person(), person()])

    def test_cli(self):
        with tempfile.TemporaryDirectory() as t:
            rot = Path(t)
            (rot / "kode").mkdir()
            (rot / "kode/personer.py").write_text(
                "from pathlib import Path\nPath('test.html').touch()\nprint('Testnavn')\nP="
                + repr([person()]), encoding="utf-8")
            logg = [dict(id="a", type="negativt", nr=4, ft_år=1891, kilde="FT",
                         søkt="x", omfang="x", hull="x", forventning="x"),
                    dict(id="b", type="blokkert", nr=4, ft_år=1900, kilde="FT",
                         visning="x", årsak="x")]
            (rot / "logg.json").write_text(json.dumps(logg), encoding="utf-8")
            def kjør(fmt):
                return subprocess.check_output([sys.executable, str(SCRIPT), "--logg", "logg.json",
                    "--nr", "4", "--aar", "1891", "1900", "1910", "--format", fmt], cwd=t, text=True)
            self.assertEqual([r["status"] for r in json.loads(kjør("json"))["rader"]],
                             ["uten treff", "blokkert", "mangler"])
            oppdrag = kjør("oppdrag")
            self.assertNotIn("1891", oppdrag)
            self.assertNotIn("1900", oppdrag)
            self.assertIn("1910", oppdrag)
            self.assertNotIn("Testnavn", kjør("markdown"))
            self.assertFalse((rot / "test.html").exists())
