import json
import runpy
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MOD = runpy.run_path(str(ROOT / "scripts/forskningsstatus.py"))


class Tester(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((ROOT / "examples/forskningsstatus.json").read_text(encoding="utf-8"))
        self.run_case = MOD["analyser"]

    def test_numerisk(self):
        r = self.run_case(self.data)
        self.assertEqual(r["aktive"]["K1"][0]["bevis"], 2)
        self.assertEqual(len(r["kontroller"]), 1)

    def test_parallelle(self):
        self.data["vurderinger"][0]["runde"] = 10
        self.assertEqual(self.run_case(self.data)["konflikter"], ["K1"])

    def test_git(self):
        import tempfile
        import subprocess
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            subprocess.run(["git", "init", "-q", d], check=True)
            subprocess.run(["git", "-C", d, "-c", "user.name=Tester", "-c",
                            "user.email=t@example.org", "commit", "--allow-empty", "-qm", "test"], check=True)
            (p / "forskning").mkdir()
            for i in (9, 10):
                (p / "forskning" / f"status-etter-runde-{i}.md").touch()
            self.assertEqual(MOD["prosjekt"](p)["statusfiler"][0][0], 10)
