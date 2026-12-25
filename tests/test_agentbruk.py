"""Syntetiske tester for agentbruk.py (ingen personopplysninger, ingen nett, ingen modellkall)."""
import json, os, subprocess, sys, tempfile, unittest

ROT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKRIPT = os.path.join(ROT, "scripts", "agentbruk.py")
PRISFIL = os.path.join(ROT, "scripts", "priser", "anthropic-2026-12-18.json")
sys.path.insert(0, os.path.join(ROT, "scripts"))


def melding(mid, modell, inp=0, cc=0, cr=0, out=0, c5=None, c1=None, sidechain=None):
    u = {"input_tokens": inp, "cache_creation_input_tokens": cc, "cache_read_input_tokens": cr, "output_tokens": out}
    if c5 is not None or c1 is not None:
        u["cache_creation"] = {"ephemeral_5m_input_tokens": c5 or 0, "ephemeral_1h_input_tokens": c1 or 0}
    m = {"model": modell, "usage": u}
    if mid is not None:
        m["id"] = mid
    d = {"type": "assistant", "message": m}
    if sidechain is not None:
        d["isSidechain"] = sidechain
    return d


def resultat(cost=2.31, modell="claude-opus-5-5", inp=1, cc=0, cr=0, out=1):
    return {"type": "result", "num_turns": 3, "total_cost_usd": cost,
            "usage": {"input_tokens": inp, "cache_creation_input_tokens": cc, "cache_read_input_tokens": cr, "output_tokens": out},
            "modelUsage": {modell: {"inputTokens": inp, "outputTokens": out, "cacheReadInputTokens": cr,
                                    "cacheCreationInputTokens": cc, "costUSD": cost}}}


class Hjelp(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()

    def fil(self, navn, innhold):
        p = os.path.join(self.d, navn)
        with open(p, "w", encoding="utf-8") as f:
            f.write(innhold)
        return p

    def jsonl(self, navn, meldinger, ekstra=""):
        return self.fil(navn, "".join(json.dumps(m) + "\n" for m in meldinger) + ekstra)

    def kjør(self, *arg):
        return subprocess.run([sys.executable, SKRIPT, *arg], capture_output=True, text=True)

    def data(self, *arg):
        r = self.kjør(*arg, "--format", "json", "--priser", PRISFIL)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)


class TestFormat(Hjelp):
    def test_kompakt_og_formatert_json_gir_samme(self):
        a = self.fil("a.json", json.dumps(resultat()))
        b = self.fil("b.json", json.dumps(resultat(), indent=2))
        d = self.data(a, b)
        self.assertEqual(d["filer"][0]["rapportert_usd"], 2.31)
        self.assertEqual(d["filer"][1]["rapportert_usd"], 2.31)
        self.assertEqual(d["filer"][1]["tokens"]["output"], 1)
        self.assertEqual(d["filer"][1]["format"], "json")

    def test_en_jsonl_melding_i_output_fil(self):
        p = self.jsonl("en.output", [melding("m1", "claude-opus-5-5", inp=1000, out=100)])
        f = self.data(p)["filer"][0]
        self.assertEqual(f["format"], "jsonl")
        self.assertEqual(f["tokens"]["input"], 1000)
        self.assertEqual(f["runder"], 1)

    def test_tom_fil_gir_advarsel(self):
        p = self.fil("tom.jsonl", "")
        f = self.data(p)["filer"][0]
        self.assertEqual(f["runder"], 0)
        self.assertTrue(any("tom" in a for a in f["advarsler"]))

    def test_delvis_skrevet_og_ugyldige_linjer(self):
        p = self.jsonl("delvis.jsonl", [melding("m1", "claude-sonnet-5-5", inp=10)], ekstra='ikke json\n{"message": {"id": "m2", "us')
        f = self.data(p)["filer"][0]
        self.assertEqual(f["tokens"]["input"], 10)
        self.assertEqual(len(f["advarsler"]), 2)   # én ugyldig linje, én avbrutt siste linje

    def test_duplikat_id_telles_en_gang(self):
        p = self.jsonl("dup.jsonl", [melding("m1", "claude-opus-5-5", out=5)] * 3)
        self.assertEqual(self.data(p)["filer"][0]["tokens"]["output"], 5)

    def test_overlapp_mellom_transkripsjoner(self):
        m = melding("delt", "claude-opus-5-5", inp=1_000_000)
        a = self.jsonl("a", [m])
        b = self.jsonl("b", [m, m])
        for første, neste in [(a, b), (b, a)]:
            d = self.data(første, neste, "--budsjett-usd", "5")
            self.assertEqual(d["sum"]["runder"], 1)
            self.assertEqual(d["sum"]["total_usd"]["høy"], 4)
            self.assertEqual(d["filer"][1]["tokens"]["input"], 0)
            self.assertFalse(d["budsjett"]["overskredet"])
            self.assertTrue(any("annen fil" in w for w in d["filer"][1]["advarsler"]))

    def test_delvis_overlapp_beholder_unike_og_idløse(self):
        felles = melding("x", "claude-sonnet-5-5", inp=12)
        løs = melding(None, "claude-sonnet-5-5", inp=3)
        a = self.jsonl("a", [felles, løs])
        b = self.jsonl("b", [felles, løs, melding("y", "claude-sonnet-5-5", inp=7)])
        d = self.data(a, b)
        self.assertEqual(d["sum"]["runder"], 4)
        self.assertEqual(d["sum"]["tokens"]["input"], 25)

    def test_manglende_id_kollapser_ikke(self):
        p = self.jsonl("uten.jsonl", [melding(None, "claude-opus-5-5", out=5), melding(None, "claude-opus-5-5", out=7)])
        f = self.data(p)["filer"][0]
        self.assertEqual(f["tokens"]["output"], 12)
        self.assertTrue(any("uten message.id" in a for a in f["advarsler"]))

    def test_flere_modeller_i_samme_fil(self):
        p = self.jsonl("to.jsonl", [melding("a", "claude-sonnet-5-5", inp=1_000_000), melding("b", "claude-opus-5-5", out=1_000_000)])
        d = self.data(p)
        self.assertAlmostEqual(d["filer"][0]["estimert_usd"]["lav"], 22.0)
        self.assertEqual(set(d["per_modell"]), {"claude-sonnet-5-5", "claude-opus-5-5"})

    def test_ikke_json(self):
        p = self.fil("x.txt", "bare tekst\n")
        f = self.data(p)["filer"][0]
        self.assertTrue(f["advarsler"])
        self.assertEqual(f["runder"], 0)


class TestTid(Hjelp):
    def test_fra_til(self):
        a = melding("a", "claude-opus-5-5", out=1); a["timestamp"] = "2026-01-01T00:00:00Z"
        b = melding("b", "claude-opus-5-5", out=2); b["timestamp"] = "2026-01-02T00:00:00Z"
        p = self.jsonl("t.jsonl", [a, b])
        self.assertEqual(self.data(p, "--fra", "2026-01-02")["filer"][0]["tokens"]["output"], 2)
        self.assertEqual(self.data(p, "--til", "2026-01-02")["filer"][0]["tokens"]["output"], 1)


class TestPris(Hjelp):
    def test_motstridende_cache_er_alternativer(self):
        a = melding("x", "claude-opus-5-5", cc=1_000_000, c5=1_000_000)
        b = melding("x", "claude-opus-5-5", cc=1_000_000, c1=1_000_000)
        p = self.jsonl("a", [a])
        q = self.jsonl("b", [b])
        for filer in [(self.jsonl("ab", [a, b, a]),), (p, q), (q, p)]:
            d = self.data(*filer, "--budsjett-usd", "10")
            self.assertEqual(d["sum"]["runder"], 1)
            self.assertEqual(d["sum"]["kjent_delsum_usd"], {"lav": 5, "høy": 8})
            self.assertEqual(d["per_modell"]["claude-opus-5-5"]["estimert_usd"], {"lav": 5, "høy": 8})
            self.assertIsNone(d["sum"]["total_usd"])
            self.assertIsNone(d["budsjett"]["overskredet"])
            t = d["sum"]["tokens"]
            self.assertEqual(t["cache_5m"] + t["cache_1h"], 1_000_000)

    def test_samme_id_med_ulike_modeller(self):
        a = melding("x", "claude-opus-5-5", inp=1_000_000)
        b = melding("x", "claude-sonnet-5-5", inp=1_000_000)
        for filer in [(self.jsonl("ab", [a, b]),), (self.jsonl("a", [a]), self.jsonl("b", [b]))]:
            d = self.data(*filer, "--budsjett-usd", "3")
            self.assertFalse(d["sum"]["fullstendig"])
            self.assertEqual(d["sum"]["kjent_delsum_usd"], {"lav": 2, "høy": 4})
            self.assertIsNone(d["budsjett"]["overskredet"])

    def test_ukjent_modell_gir_ufullstendig_sum(self):
        p = self.jsonl("u.jsonl", [melding("a", "claude-ukjent-9", out=1000), melding("b", "claude-opus-5-5", out=1_000_000)])
        d = self.data(p)
        self.assertFalse(d["sum"]["fullstendig"])
        self.assertIn("claude-ukjent-9", d["sum"]["ukjente_modeller"])
        self.assertAlmostEqual(d["sum"]["kjent_delsum_usd"]["lav"], 20.0)
        self.assertIsNone(d["sum"]["total_usd"])

    def test_manglende_grunnlag_gir_ikke_grønt_lys(self):
        kjent = melding("a", "claude-opus-5-5", inp=1_000_000)
        for p in [self.fil("tom", ""), self.fil("feil", "ikke json"),
                  self.fil("ukjent", "{}"), self.jsonl("modell", [melding("a", "ukjent", inp=1)]),
                  self.jsonl("delvis", [kjent], ekstra='{"message":'),
                  self.jsonl("ugyldig", [kjent], ekstra="feil\n")]:
            with self.subTest(p=p):
                d = self.data(p, "--budsjett-usd", "5", "--valuta", "NOK", "--kurs", "10")
                self.assertFalse(d["sum"]["fullstendig"])
                self.assertIsNone(d["sum"]["total_usd"])
                self.assertIsNone(d["sum"]["total_valuta"])
                self.assertIsNone(d["budsjett"]["overskredet"])
                self.assertIsNone(d["budsjett"]["avvik_usd"])

    def test_delvis_sum_kan_bevise_overskridelse(self):
        p = self.jsonl("delvis", [melding("a", "claude-opus-5-5", inp=1_000_000)], ekstra="{")
        d = self.data(p, "--budsjett-usd", "3", "--budsjett-agent", "delvis=5", "--budsjett", "delvis=2000000")
        self.assertTrue(d["budsjett"]["overskredet"])
        self.assertIsNone(d["filer"][0]["budsjett_usd"]["overskredet"])
        self.assertEqual(d["filer"][0]["budsjett_tokens"]["status"], "kan ikke avgjøres")
        for fmt in ("markdown", "tekst"):
            r = self.kjør(p, "--format", fmt, "--budsjett-usd", "5")
            self.assertIn("kan ikke avgjøres", r.stdout)
            self.assertNotIn("innenfor", r.stdout)

    def test_budsjett_med_cacheintervall(self):
        p = self.jsonl("cache", [melding("a", "claude-opus-5-5", cc=1_000_000)])
        for grense, forventet in [(4, True), (5, None), (7, None), (8, False)]:
            d = self.data(p, "--budsjett-usd", str(grense))
            self.assertIs(d["budsjett"]["overskredet"], forventet)

    def test_cache_5m_og_1h_fra_felt(self):
        p = self.jsonl("c.jsonl", [melding("a", "claude-opus-5-5", cc=2_000_000, c5=1_000_000, c1=1_000_000)])
        e = self.data(p)["filer"][0]["estimert_usd"]
        self.assertAlmostEqual(e["lav"], 13.0)     # 1M × 5 + 1M × 8
        self.assertAlmostEqual(e["høy"], 13.0)

    def test_ukjent_cache_varighet_gir_intervall(self):
        p = self.jsonl("c.jsonl", [melding("a", "claude-opus-5-5", cc=1_000_000)])
        f = self.data(p)["filer"][0]
        self.assertAlmostEqual(f["estimert_usd"]["lav"], 5.0)
        self.assertAlmostEqual(f["estimert_usd"]["høy"], 8.0)
        self.assertTrue(any("cache-varighet" in a for a in f["advarsler"]))

    def test_rapportert_og_estimert_skilles(self):
        p = self.fil("r.json", json.dumps(resultat(cost=0.5, inp=0, cc=0, cr=0, out=1000)))
        f = self.data(p)["filer"][0]
        self.assertEqual(f["rapportert_usd"], 0.5)
        self.assertAlmostEqual(f["estimert_usd"]["lav"], 0.02)

    def test_historisk_prisfil_reproduserbar(self):
        gammel = self.fil("gammel.json", json.dumps({"versjon": "test-1", "valuta": "USD", "kontrollert": "2000-01-01",
                                                     "kilde": "test", "modeller": {"claude-opus-5-5": {"input": 1, "cache_write_5m": 1, "cache_write_1h": 1, "cache_read": 1, "output": 1}}}))
        p = self.jsonl("a.jsonl", [melding("a", "claude-opus-5-5", out=1_000_000)])
        r = self.kjør(p, "--format", "json", "--priser", gammel)
        d = json.loads(r.stdout)
        self.assertAlmostEqual(d["sum"]["total_usd"]["lav"], 1.0)
        self.assertEqual(d["prisgrunnlag"]["versjon"], "test-1")

    def test_nyeste_prisfil_dekker_opus_og_sonnet_5_6(self):
        p = self.jsonl("a.jsonl", [melding("a", "claude-opus-5-6", out=1_000_000),
                                   melding("b", "claude-sonnet-5-6[1m]", out=1_000_000)])
        r = self.kjør(p, "--format", "json")
        self.assertEqual(r.returncode, 0, r.stderr)
        d = json.loads(r.stdout)
        self.assertEqual(d["sum"]["ukjente_modeller"], [])
        self.assertAlmostEqual(d["sum"]["total_usd"]["lav"], 30.0)

    def test_nyeste_prisfil_dekker_paleografens_modell(self):
        import agentbruk, blindlesning
        priser = agentbruk.last_priser(agentbruk.standard_prisfil())
        self.assertIn(blindlesning.PALEOGRAF_MODELL, priser["modeller"])


class TestValutaOgBudsjett(Hjelp):
    def test_valuta_og_avrunding(self):
        p = self.jsonl("a.jsonl", [melding("a", "claude-opus-5-5", out=123_456)])
        d = self.data(p, "--valuta", "NOK", "--kurs", "10.5")
        self.assertAlmostEqual(d["sum"]["total_usd"]["lav"], 2.46912)
        self.assertAlmostEqual(d["sum"]["total_valuta"]["lav"], 25.92576)
        self.assertEqual(d["valuta"]["kilde"], "manuell")
        r = self.kjør(p, "--valuta", "NOK", "--kurs", "10.5", "--priser", PRISFIL)
        self.assertIn("25,93", r.stdout)

    def test_valuta_uten_kurs_er_feil(self):
        r = self.kjør(self.jsonl("a.jsonl", []), "--valuta", "NOK")
        self.assertNotEqual(r.returncode, 0)

    def test_ugyldig_kurs(self):
        r = self.kjør(self.jsonl("a.jsonl", []), "--valuta", "NOK", "--kurs", "-1")
        self.assertNotEqual(r.returncode, 0)

    def test_samlet_budsjett_overskredet(self):
        p = self.jsonl("a.jsonl", [melding("a", "claude-opus-5-5", out=1_000_000)])
        d = self.data(p, "--budsjett-usd", "10")
        self.assertTrue(d["budsjett"]["overskredet"])
        self.assertAlmostEqual(d["budsjett"]["avvik_usd"], 10.0)

    def test_budsjett_per_agent_tokens_bakoverkompatibelt(self):
        p = self.jsonl("pal-a.jsonl", [melding("a", "claude-opus-5-5", inp=100, cc=50)])
        r = self.kjør(p, "--budsjett", "pal=100", "--priser", PRISFIL)
        self.assertIn("over (+50)", r.stdout)

    def test_gammel_kommandolinje_uten_flagg(self):
        p = self.jsonl("a.jsonl", [melding("a", "claude-opus-5-5", out=10)])
        r = self.kjør(p)
        self.assertEqual(r.returncode, 0)
        self.assertIn("| Fil | Modell | Runder |", r.stdout)


if __name__ == "__main__":
    unittest.main()


class TestOkt(Hjelp):
    def lag_okt(self):
        pr = os.path.join(self.d, "projects")
        proj = os.path.join(pr, "-tmp-prosjekt")
        sub = os.path.join(proj, "okt-1", "subagents")
        os.makedirs(sub)
        hoved = melding("h1", "claude-opus-5-5", out=1_000_000); hoved["timestamp"] = "2026-01-01T10:00:00Z"
        hoved2 = melding("h2", "claude-opus-5-5", out=0); hoved2["timestamp"] = "2026-01-01T12:00:00Z"
        open(os.path.join(proj, "okt-1.jsonl"), "w").write(json.dumps(hoved) + "\n" + json.dumps(hoved2) + "\n")
        u = melding("u1", "claude-sonnet-5-5", out=1_000_000, sidechain=True); u["timestamp"] = "2026-01-01T11:00:00Z"
        open(os.path.join(sub, "agent-x.jsonl"), "w").write(json.dumps(u) + "\n")
        json.dump({"agentType": "paleographer", "description": "syntetisk"}, open(os.path.join(sub, "agent-x.meta.json"), "w"))
        annen = os.path.join(pr, "-tmp-annen"); os.makedirs(annen)
        k = melding("k1", "claude-opus-5-5", out=10); k["timestamp"] = "2026-01-01T11:30:00Z"
        open(os.path.join(annen, "okt-2.jsonl"), "w").write(json.dumps(k) + "\n")
        utenfor = melding("k2", "claude-opus-5-5", out=10); utenfor["timestamp"] = "2026-02-01T00:00:00Z"
        open(os.path.join(annen, "okt-3.jsonl"), "w").write(json.dumps(utenfor) + "\n")
        return pr

    def test_session_finner_hoved_og_underagenter(self):
        pr = self.lag_okt()
        r = self.kjør("--session", "okt-1", "--prosjekter", pr, "--format", "json", "--priser", PRISFIL)
        d = json.loads(r.stdout)
        self.assertEqual(set(d["per_rolle"]), {"hovedagent", "underagent"})
        self.assertAlmostEqual(d["per_rolle"]["hovedagent"]["estimert_usd"]["lav"], 20.0)
        self.assertAlmostEqual(d["per_rolle"]["underagent"]["estimert_usd"]["lav"], 10.0)
        self.assertIn("paleographer", d["per_agenttype"])
        self.assertAlmostEqual(d["sum"]["total_usd"]["lav"], 30.0)      # kandidater telles ikke
        kand = [os.path.basename(k["fil"]) for k in d["usikre_kandidater"]]
        self.assertEqual(kand, ["okt-2.jsonl"])                        # bare overlappende tidsrom

    def test_tilknyttet_telles_med_egen_rolle(self):
        pr = self.lag_okt()
        t = self.fil("svar.json", json.dumps(resultat(cost=0.5)))
        d = json.loads(self.kjør("--session", "okt-1", "--prosjekter", pr, "--tilknyttet", t, "--uten-kandidater",
                                 "--format", "json", "--priser", PRISFIL).stdout)
        self.assertIn("isolert (oppgitt)", d["per_rolle"])
        self.assertEqual(d["usikre_kandidater"], [])

    def test_inkludert_kandidat_forsvinner_fra_usikre(self):
        pr = self.lag_okt()
        p = os.path.join(pr, "-tmp-annen", "okt-2.jsonl")
        for args in [(p,), ("--tilknyttet", p)]:
            d = self.data("--session", "okt-1", "--prosjekter", pr, *args)
            self.assertEqual(d["usikre_kandidater"], [])
            self.assertEqual(d["sum"]["oppdrag"], 3)

    def test_ukjent_okt_er_feil(self):
        pr = self.lag_okt()
        self.assertNotEqual(self.kjør("--session", "finnes-ikke", "--prosjekter", pr).returncode, 0)

    def test_ingen_filer_og_ingen_okt_er_feil(self):
        self.assertNotEqual(self.kjør().returncode, 0)
