"""Uavhengig kontroll av PR #4 (hendelses-ID og agentbruk). Syntetiske data, ingen nett eller modellkall."""
import json, os, subprocess, sys, tempfile, unittest

ROT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROT, "scripts"))
import hendelses_id as hid  # noqa: E402

SKRIPT = os.path.join(ROT, "scripts", "agentbruk.py")
PRISFIL = os.path.join(ROT, "scripts", "priser", "anthropic-2026-12-18.json")


class Klassifisering(unittest.TestCase):
    """Bare klasse A kan arve hendelses-ID automatisk."""

    TILFELLER = [
        ("Han var eier av gården", "Han var leier av gården", "BC"),
        ("Registrert innvandring i 1843", "Registrert utvandring i 1843", "BC"),
        ("Han ble født i byen", "Han ble døpt i byen", "C"),
        ("Far var Ole Hansen", "Far var Ole Hanssen", "A"),
        ("Barnet ble døpt i kirken", "Barnet ble døbt i kirken", "A"),
        ("Gift i 1843", "Gift i 1844", "C"),
        ("Far var Ole Hansen", "Far var Ole Johan Hansen", "C"),
        ("Hun bodde trolig i byen", "Hun bodde sannsynligvis i byen", "C"),
        ("Hun bodde i byen", "Hun bodde trolig i byen", "C"),
        ("Han bodde i byen", "Han bodde i bygden", "BC"),
    ]

    def test_klasser(self):
        for a, b, lov in self.TILFELLER:
            for x, y in ((a, b), (b, a)):
                with self.subTest(a=x, b=y):
                    k, _ = hid.klassifiser(x, y)
                    self.assertIn(k, lov)
                    self.assertEqual(hid.tekstretting(x, y), k == "A")

    def test_ingen_automatisk_id_utenfor_a(self):
        X = "Kirkebok, s. 1"
        for a, b, lov in self.TILFELLER:
            if lov == "A":
                continue
            with self.subTest(a=a, b=b):
                v = {"nr": 7, "dato": "01.01.1900", "kilde": X, "url": "u", "tekst": a}
                t, _ = hid._vurder(v, 7, ("01.01.1900", b, X, "u", "S"))
                self.assertNotEqual(t, "sterk")


def melding(mid, out, modell="claude-opus-5-5"):
    return {"type": "assistant", "message": {"id": mid, "model": modell,
            "usage": {"input_tokens": 0, "cache_creation_input_tokens": 0, "cache_read_input_tokens": 0, "output_tokens": out}}}


class Agentbruk(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()

    def fil(self, navn, linjer, slutt="\n"):
        p = os.path.join(self.d, navn)
        open(p, "w", encoding="utf-8").write("\n".join(json.dumps(l) for l in linjer) + (slutt if linjer else ""))
        return p

    def kjør(self, *arg):
        r = subprocess.run([sys.executable, SKRIPT, *arg, "--format", "json", "--priser", PRISFIL], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)

    def test_samme_id_i_to_filer_telles_en_gang(self):
        a = self.fil("a.jsonl", [melding("m1", 1_000_000)])
        b = self.fil("b.jsonl", [melding("m1", 1_000_000), melding("m2", 10)])
        d = self.kjør(a, b)
        self.assertEqual(d["sum"]["tokens"]["output"], 1_000_010)

    def test_samme_id_ulik_usage_i_samme_fil_varsles(self):
        p = self.fil("k.jsonl", [melding("m1", 5), melding("m1", 9)])
        f = self.kjør(p)["filer"][0]
        self.assertEqual(f["tokens"]["output"], 9)          # én komplett observasjon
        self.assertTrue(any("ulik usage" in w for w in f["advarsler"]))
        self.assertFalse(f["fullstendig"])

    def test_samme_id_ulik_usage_paa_tvers_av_filer_varsles(self):
        a = self.fil("a.jsonl", [melding("m1", 5)])
        b = self.fil("b.jsonl", [melding("m1", 9)])
        d = self.kjør(a, b)
        alle = [w for f in d["filer"] for w in f["advarsler"]]
        self.assertTrue(any("ulik usage" in w for w in alle))
        self.assertFalse(d["sum"]["fullstendig"])
        self.assertEqual(d["sum"]["tokens"]["output"], 5)    # telles bare i første fil

    def test_tom_og_avbrutt(self):
        tom = self.fil("tom.jsonl", [])
        avbrutt = os.path.join(self.d, "avbrutt.jsonl")
        open(avbrutt, "w").write(json.dumps(melding("m1", 3)) + '\n{"message": {"id": "m2"')
        d = self.kjør(tom, avbrutt)
        self.assertFalse(d["sum"]["fullstendig"])
        self.assertIsNone(d["sum"]["total_usd"])
        self.assertEqual(d["sum"]["tokens"]["output"], 3)

    def test_ukjent_modell(self):
        p = self.fil("u.jsonl", [melding("m1", 10, "claude-ukjent")])
        d = self.kjør(p)
        self.assertFalse(d["sum"]["fullstendig"])
        self.assertEqual(d["sum"]["ukjente_modeller"], ["claude-ukjent"])

    def test_intervall_som_krysser_budsjett(self):
        u = {"input_tokens": 0, "cache_creation_input_tokens": 1_000_000, "cache_read_input_tokens": 0, "output_tokens": 0}
        p = self.fil("c.jsonl", [{"message": {"id": "m1", "model": "claude-opus-5-5", "usage": u}}])  # 5–8 USD
        self.assertIsNone(self.kjør(p, "--budsjett-usd", "6")["budsjett"]["overskredet"])
        self.assertTrue(self.kjør(p, "--budsjett-usd", "4")["budsjett"]["overskredet"])
        self.assertIs(self.kjør(p, "--budsjett-usd", "9")["budsjett"]["overskredet"], False)


if __name__ == "__main__":
    unittest.main()
