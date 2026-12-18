"""Uavhengig sluttkontroll før v0.1.0: agentbruk (motstridende usage), kirkekalender (tvetydighet, synonymer,
historiske betegnelser) og blindlesning (grader). Syntetiske data, ingen nett eller modellkall."""
import json, os, subprocess, sys, tempfile, unittest

ROT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROT, "scripts"))
import kirkekalender as kk  # noqa: E402

AB = os.path.join(ROT, "scripts", "agentbruk.py")
PRIS = os.path.join(ROT, "scripts", "priser", "anthropic-2026-12-18.json")


def m(mid, modell="claude-opus-5-5", inp=0, cc=0, cr=0, out=0, c5=None, c1=None):
    u = {"input_tokens": inp, "cache_creation_input_tokens": cc, "cache_read_input_tokens": cr, "output_tokens": out}
    if c5 is not None or c1 is not None:
        u["cache_creation"] = {"ephemeral_5m_input_tokens": c5 or 0, "ephemeral_1h_input_tokens": c1 or 0}
    return {"message": {"id": mid, "model": modell, "usage": u}}


class Kostnad(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()

    def fil(self, navn, linjer):
        p = os.path.join(self.d, navn)
        open(p, "w").write("".join(json.dumps(l) + "\n" for l in linjer))
        return p

    def kjør(self, *arg):
        r = subprocess.run([sys.executable, AB, *arg, "--format", "json", "--priser", PRIS], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)

    def test_identiske_observasjoner_er_en(self):
        d = self.kjør(self.fil("a.jsonl", [m("x", out=1_000_000)] * 3))
        self.assertTrue(d["sum"]["fullstendig"])
        self.assertAlmostEqual(d["sum"]["total_usd"]["lav"], 20.0)

    def test_cache_5m_mot_1t_gir_intervall_ikke_sum(self):
        a = self.fil("a.jsonl", [m("x", cc=1_000_000, c5=1_000_000), m("x", cc=1_000_000, c1=1_000_000)])
        e = self.kjør(a)["sum"]["kjent_delsum_usd"]
        self.assertAlmostEqual(e["lav"], 5.0)
        self.assertAlmostEqual(e["høy"], 8.0)              # aldri 13

    def test_konflikt_paa_tvers_av_filer_og_rekkefolge(self):
        a = self.fil("a.jsonl", [m("x", cc=1_000_000, c5=1_000_000)])
        b = self.fil("b.jsonl", [m("x", cc=1_000_000, c1=1_000_000)])
        for rekke in ((a, b), (b, a)):
            with self.subTest(rekke=[os.path.basename(p) for p in rekke]):
                d = self.kjør(*rekke)
                self.assertAlmostEqual(d["sum"]["kjent_delsum_usd"]["lav"], 5.0)
                self.assertAlmostEqual(d["sum"]["kjent_delsum_usd"]["høy"], 8.0)
                self.assertFalse(d["sum"]["fullstendig"])
                self.assertEqual(d["sum"]["tokens"]["cache_creation"], 1_000_000)   # én observasjon vises

    def test_ulike_modeller(self):
        a = self.fil("a.jsonl", [m("x", "claude-opus-5-5", out=1_000_000), m("x", "claude-sonnet-5-5", out=1_000_000)])
        e = self.kjør(a)["sum"]["kjent_delsum_usd"]
        self.assertAlmostEqual(e["lav"], 10.0)
        self.assertAlmostEqual(e["høy"], 20.0)

    def test_tre_motstridende(self):
        a = self.fil("a.jsonl", [m("x", out=100_000), m("x", out=300_000), m("x", out=200_000)])
        e = self.kjør(a)["sum"]["kjent_delsum_usd"]
        self.assertAlmostEqual(e["lav"], 2.0)
        self.assertAlmostEqual(e["høy"], 6.0)

    def test_ukjent_modell_i_ett_alternativ(self):
        a = self.fil("a.jsonl", [m("x", "claude-opus-5-5", out=1_000_000), m("x", "claude-ukjent", out=1_000_000)])
        d = self.kjør(a)
        self.assertFalse(d["sum"]["fullstendig"])
        self.assertIsNone(d["sum"]["total_usd"])
        self.assertIn("claude-ukjent", d["sum"]["ukjente_modeller"])

    def test_konsistens_modell_agent_valuta_budsjett(self):
        a = self.fil("a.jsonl", [m("x", out=1_000_000), m("y", "claude-sonnet-5-5", out=1_000_000)])
        b = self.fil("b.jsonl", [m("z", out=500_000)])
        d = self.kjør(a, b, "--valuta", "NOK", "--kurs", "10", "--budsjett-usd", "40")
        tot = d["sum"]["total_usd"]["lav"]
        self.assertAlmostEqual(tot, 20 + 10 + 10)
        self.assertAlmostEqual(sum(v["estimert_usd"]["lav"] for v in d["per_modell"].values()), tot)
        self.assertAlmostEqual(sum(f["estimert_usd"]["lav"] for f in d["filer"]), tot)
        self.assertAlmostEqual(d["sum"]["total_valuta"]["lav"], tot * 10)
        self.assertIs(d["budsjett"]["overskredet"], False)

    def test_kjent_overskridelse_vises_selv_med_avkortet_fil(self):
        p = os.path.join(self.d, "avkortet.jsonl")
        open(p, "w").write(json.dumps(m("x", inp=200)) + '\n{"message": {"id": "y"')
        r = subprocess.run([sys.executable, AB, p, "--budsjett", "avkortet=100", "--priser", PRIS], capture_output=True, text=True)
        self.assertIn("over (+100)", r.stdout)


    def test_konflikt_rundt_budsjettgrensen_kan_ikke_avgjores(self):
        p = self.fil("konflikt.jsonl", [m("x", inp=50), m("x", inp=150)])
        r = subprocess.run([sys.executable, AB, p, "--budsjett", "konflikt=100", "--priser", PRIS], capture_output=True, text=True)
        self.assertIn("kan ikke avgjøres", r.stdout)
        p2 = self.fil("over.jsonl", [m("x", inp=150), m("x", inp=250)])
        r = subprocess.run([sys.executable, AB, p2, "--budsjett", "over=100", "--priser", PRIS], capture_output=True, text=True)
        self.assertIn("over (+50) minst", r.stdout)


class Kalender(unittest.TestCase):
    def datoer(self, aar, tekst):
        try:
            return [kk.oppslag(aar, tekst)["dato"]]
        except kk.Tvetydig as e:
            return sorted(a.split("(")[-1].rstrip(")") for a in e.alternativer)

    def test_to_alternativer(self):
        self.assertEqual(self.datoer(1791, "Bededag eller 4. søndag etter påske"), ["1791-05-20", "1791-05-22"])

    def test_synonymer_gir_ikke_falsk_tvetydighet(self):
        for aar, tekst, dato in [(1791, "Fastelavns Søndag (Dom. Esto mihi)", "1791-03-06"),
                                 (1791, "Dom. Quinquagesima eller Fastelavns Søndag", "1791-03-06"),
                                 (1791, "Paaskedag, Dom. Paschatos", "1791-04-24"),
                                 (1791, "3. Sønd: efter Paaske (Jubilate)", "1791-05-15"),
                                 (1791, "Dom. Jubilate, 3. Søndag efter Paaske", "1791-05-15")]:
            with self.subTest(tekst=tekst):
                self.assertEqual(self.datoer(aar, tekst), [dato])

    def test_historiske_og_latinske(self):
        for aar, tekst, dato in [(1791, "Dom. III post Pascha", "1791-05-15"), (1790, "24. Dom: efter Trin:", "1790-11-14"),
                                 (1790, "Copuleret 2. Juledag", "1790-12-26"), (1791, "Bededag", "1791-05-20"),
                                 (1724, "Paaskedag", "1724-04-16"), (1744, "Paaskedag", "1744-03-29")]:
            with self.subTest(tekst=tekst):
                self.assertEqual(self.datoer(aar, tekst), [dato])

    def test_overgang_1700(self):
        self.assertEqual(kk.oppslag(1699, "Paaskedag")["dato"], "1699-04-09")     # juliansk
        self.assertEqual(kk.oppslag(1700, "Paaskedag")["dato"], "1700-04-11")

    def test_kirkeaar(self):
        self.assertEqual(kk.oppslag(1791, "2. Juledag", aarstype="kirkeaar")["dato"], "1790-12-26")
        self.assertEqual(kk.oppslag(1791, "2. Juledag")["dato"], "1791-12-26")


if __name__ == "__main__":
    unittest.main()
