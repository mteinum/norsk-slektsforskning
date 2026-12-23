import json
import runpy
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MOD = runpy.run_path(str(ROOT / "scripts/forskningsrapport.py"))


class Tester(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((ROOT / "examples/forskningsrapport.json").read_text(encoding="utf-8"))
        self.run_case = MOD["analyser"]

    def test_skjerming(self):
        r = self.run_case(self.data)
        self.assertNotIn("Arkivsaker", r)
        self.assertIn("Arkivsaker", self.run_case(self.data, "fag"))
        self.assertIn("A → B", MOD["html"](r))

    def test_tekst(self):
        self.data["poster"][0]["tekst"] = "<script>"
        self.assertIn("&lt;script&gt;", MOD["html"](self.run_case(self.data)))

    def test_pdf(self):
        import io
        try:
            import reportlab
        except ImportError:
            self.skipTest("ReportLab")
        f = io.BytesIO()
        MOD["pdf"](self.run_case(self.data), f)
        self.assertTrue(f.getvalue().startswith(b"%PDF"))
