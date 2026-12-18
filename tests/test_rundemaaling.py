from pathlib import Path
import runpy
import unittest

m = runpy.run_path(str(Path(__file__).resolve().parents[1] / "scripts/rundemaaling.py"))


def punkt(*h):
    return m["punkt"]([dict(nr=2, hendelser=[("1900", t, "bok", None, k, i) for t, k, i in h])])


class Måling(unittest.TestCase):
    def test_endret_og_omklassifisert(self):
        a = punkt(("A", "T", "EVT-1"), ("B", "T", None))
        b = punkt(("A2", "S", "EVT-1"), ("B", "S", None), ("C", "S", None))
        r = m["sammenlign"](a, b)
        self.assertEqual(r["merker"]["S"], dict(start=0, slutt=3, netto=3, lagt_til=1, fjernet=0))
        self.assertEqual((r["endret_med_id"], r["ommerket"]), (1, 2))

    def test_like_rader(self):
        a = ("A", "S", None)
        self.assertEqual(m["sammenlign"](punkt(a, a), punkt(a))["merker"]["S"]["fjernet"], 1)
        with self.assertRaises(ValueError):
            punkt(("A", "T", "EVT-1"), ("B", "T", "EVT-1"))

    def test_usikker_kostnad(self):
        r = {"sum": dict(fullstendig=True, runder=1, total_usd={"lav": 2, "høy": 4}), "filer": []}
        self.assertIsNone(m["kostnad"](r, 0)["usd_per_tilføyd_s_rad"])
        self.assertEqual(m["kostnad"](r, 2)["usd_per_tilføyd_s_rad"]["høy"], 2)
        r["filer"].append(dict(advarsler=["1 meldinger uten tidsstempel"]))
        self.assertIsNone(m["kostnad"](r, 1)["listepris_usd"])
        r["sum"]["fullstendig"] = False
        self.assertIsNone(m["kostnad"](r, 1)["usd_per_tilføyd_s_rad"])

    def test_lokal_økt(self):
        import json
        import os
        import subprocess
        import sys
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            rot = Path(tmp)
            logg = rot / ".claude/projects/demo"
            logg.mkdir(parents=True)
            env = dict(os.environ, HOME=tmp)
            data = rot / "personer.py"
            data.write_text("P = []")
            fil = rot / "start.json"
            def kjør(kommando, *valg):
                return subprocess.run([sys.executable, m["__file__"], kommando, fil, "--data", data, *valg],
                                      capture_output=True, env=env)
            kjør("start").check_returncode()
            self.assertNotEqual(kjør("start").returncode, 0)
            før = json.loads(fil.read_text())
            før["utc"] = "2000-01-01T00:00:00.000Z"
            fil.write_text(json.dumps(før))
            data.write_text("P = [dict(nr=2, hendelser=[('1900','A','bok',None,'S')])]")
            with (logg / "test.jsonl").open("w") as f:
                for år in (1999, 2001):
                    print(json.dumps(dict(timestamp=f"{år}-01-01T00:00:00.000Z", type="assistant",
                          message=dict(id=str(år), model="claude-sonnet-5-5", usage=dict(input_tokens=20)))), file=f)
            r = kjør("slutt", "--session", "test")
            self.assertEqual(r.returncode, 0, r.stderr)
            rapport = json.loads(r.stdout)
            self.assertEqual(rapport["økt"]["modellrunder"], 1)
            self.assertIsNotNone(rapport["økt"]["usd_per_tilføyd_s_rad"])
