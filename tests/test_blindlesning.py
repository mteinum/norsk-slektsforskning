"""Syntetiske tester for blindlesning.py (ingen personopplysninger, ingen nett, ingen betalte modellkall).

`claude` simuleres med et lite Python-skript (--claude-bin). Bildetester hoppes over uten ImageMagick."""
import contextlib, hashlib, io, json, os, shutil, stat, subprocess, sys, tempfile, unittest
from unittest import mock

ROT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROT, "scripts"))
import blindlesning as B

MAGICK = shutil.which("magick") is not None
SKIP = "ImageMagick (magick) mangler; bildetestene hoppes over"


def skriv(sti, tekst, mode="w"):
    with open(sti, mode) as f:
        f.write(tekst)


def kjor(*args):
    ut, feil = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(ut), contextlib.redirect_stderr(feil):
        try:
            kode = B.main(list(args))
        except SystemExit as e:
            kode = e.code if isinstance(e.code, int) else 2
            feil.write(str(e.code))
    return kode, ut.getvalue(), feil.getvalue()


SIM = """#!{py}
import json, os, sys
nr = os.path.basename(os.getcwd()).split("-")[1]
with open(os.environ["SIM_LOGG"], "a") as f:
    f.write(json.dumps({{"cwd": os.getcwd(), "argv": sys.argv[1:], "stdin": sys.stdin.read(), "filer": sorted(os.listdir("."))}}) + "\\n")
tekst = json.load(open(os.environ["SIM_SVAR"]))[nr]
print(json.dumps({{"type": "result", "subtype": "success", "is_error": False, "num_turns": 2, "result": tekst, "total_cost_usd": 0.25,
  "usage": {{"input_tokens": 100, "cache_creation_input_tokens": 0, "cache_read_input_tokens": 0, "output_tokens": 50}},
  "modelUsage": {{sys.argv[sys.argv.index("--model") + 1]: {{"inputTokens": 100, "outputTokens": 50, "cacheReadInputTokens": 0, "cacheCreationInputTokens": 0, "costUSD": 0.25}}}}}}))
"""


class Basis(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.mkdtemp(prefix="bltest-")
        self.addCleanup(shutil.rmtree, self.t, True)
        self.konfig = os.path.join(self.t, "konfig")
        os.makedirs(self.konfig)
        env = {"CLAUDE_CONFIG_DIR": self.konfig}
        p = mock.patch.dict(os.environ, env)
        p.start()
        self.addCleanup(p.stop)
        os.environ.pop("ANTHROPIC_API_KEY", None)
        self.bilde = os.path.join(self.t, "original-side.jpg")
        if MAGICK:
            subprocess.run(["magick", "-size", "400x300", "gradient:white-gray40", "-set", "comment", "Testkommentar", self.bilde], check=True)
        self.ut = os.path.join(self.t, "ut")
        self.forv = os.path.join(self.t, "forventet.txt")
        skriv(self.forv, "# kommentar\nZøqxæz\nKvalbein Rundtom\n1791\n")

    def forbered(self, antall=2, utsnitt="50,60,250,160"):
        kode, o, f = kjor("forbered", "--bilde", self.bilde, "--utsnitt", utsnitt, "--antall", str(antall),
                          "--ut", self.ut, "--forventet-fil", self.forv)
        self.assertEqual(kode, 0, o + f)
        return o


@unittest.skipUnless(MAGICK, SKIP)
class Forbered(Basis):
    def test_filnavn_ingen_symlenker_metadata_og_original(self):
        før = B.sha256(self.bilde)
        self.forbered()
        for n in ("lesning-1", "lesning-2"):
            d = os.path.join(self.ut, n)
            self.assertEqual(sorted(os.listdir(d)), sorted(B.BILDEFILER + ["instruks.txt", "systemprompt.md"] + B.REFERANSER))
            for f in os.listdir(d):
                self.assertFalse(os.path.islink(os.path.join(d, f)))
            self.assertNotIn("Testkommentar", B._identify(os.path.join(d, "bilde.jpg")))
        self.assertIn("Testkommentar", B._identify(self.bilde))          # originalen har fortsatt metadata
        self.assertEqual(B.sha256(self.bilde), før)
        m = B._lesjson(os.path.join(B._fasit(self.ut), "manifest.json"))
        self.assertEqual(m["sha256"], før)
        self.assertEqual(m["utsnitt"], [50, 60, 250, 160])
        self.assertEqual(m["antall"], 2)
        self.assertTrue(os.path.isfile(os.path.join(B._fasit(self.ut), "forventet.txt")))
        # utsnittet har riktig størrelse og 2x er dobbelt
        self.assertEqual(B._magick("identify", "-format", "%wx%h", os.path.join(self.ut, "lesning-1", "bilde-utsnitt.jpg")), "200x100")
        self.assertEqual(B._magick("identify", "-format", "%wx%h", os.path.join(self.ut, "lesning-1", "bilde-utsnitt-2x.jpg")), "400x200")

    def test_instruks_ordrett_og_systemprompt_uten_frontmatter_og_stier(self):
        self.forbered(1)
        d = os.path.join(self.ut, "lesning-1")
        instr = B._lesfil(os.path.join(d, "instruks.txt"))
        self.assertTrue(instr.startswith("Skriv av hele den markerte teksten"))
        self.assertIn("Ikke forsøk å identifisere personene utover det som står i dokumentet.", instr)
        self.assertEqual(len(instr.strip().splitlines()), 5)
        sp = B._lesfil(os.path.join(d, "systemprompt.md"))
        self.assertNotIn("---", sp.splitlines()[0])
        self.assertNotIn("{{SKILL_DIR}}", sp)
        self.assertNotIn(ROT, sp)
        self.assertIn("paleographer", sp)

    def test_avviser_mappe_i_git_repo_og_med_claude_md(self):
        repo = os.path.join(self.t, "repo")
        os.makedirs(os.path.join(repo, ".git"))
        kode, o, f = kjor("forbered", "--bilde", self.bilde, "--ut", os.path.join(repo, "under", "ut"))
        self.assertNotEqual(kode, 0)
        self.assertIn("git-repo", f)
        self.assertFalse(os.path.exists(os.path.join(repo, "under", "ut")))
        pr = os.path.join(self.t, "prosjekt")
        os.makedirs(pr)
        skriv(os.path.join(pr, "CLAUDE.md"), "x")
        kode, o, f = kjor("forbered", "--bilde", self.bilde, "--ut", os.path.join(pr, "ut"))
        self.assertNotEqual(kode, 0)
        self.assertIn("CLAUDE.md", f)

    def test_standard_er_to_lesere(self):
        kode, o, f = kjor("forbered", "--bilde", self.bilde, "--ut", self.ut)
        self.assertEqual(kode, 0, f)
        self.assertEqual(sorted(n for n in os.listdir(self.ut) if n.startswith("lesning-")), ["lesning-1", "lesning-2"])

    def test_standard_ut_er_midlertidig_katalog(self):
        kode, o, f = kjor("forbered", "--bilde", self.bilde, "--antall", "1")
        self.assertEqual(kode, 0, f)
        mappe = o.split("lesemapper i ")[1].splitlines()[0]
        self.addCleanup(shutil.rmtree, mappe, True)
        self.assertIn("blind-", os.path.basename(mappe))

    def test_ugyldig_utsnitt(self):
        kode, o, f = kjor("forbered", "--bilde", self.bilde, "--utsnitt", "0,0,9999,10", "--ut", self.ut)
        self.assertNotEqual(kode, 0)
        self.assertIn("utenfor", f)


@unittest.skipUnless(MAGICK, SKIP)
class Kontroller(Basis):
    def test_ren_mappe_passerer_med_advarsler_om_nivaa(self):
        self.forbered()
        k = B.kontroll(self.ut)
        self.assertTrue(k["ok"], k)
        self.assertEqual(k["isolasjon"], "standard")
        self.assertEqual(k["blindhetsgrad"], "B2")             # standard isolasjon: brukerkontekst kan lastes
        kode, o, f = kjor("kontroller", self.ut)
        self.assertEqual(kode, 0)
        self.assertIn("standard", o)

    def test_lekkasje_i_filnavn_instruks_og_metadata(self):
        self.forbered(1)
        d = os.path.join(self.ut, "lesning-1")
        os.rename(os.path.join(d, "bilde.jpg"), os.path.join(d, "bilde-zoqxaez.jpg"))
        k = B.kontroll(self.ut)
        self.assertFalse(k["ok"])
        self.assertTrue(any("filnavn" in f["sted"] and f["term"] == "Zøqxæz" for f in k["lekkasjer"]), k["lekkasjer"])   # diakritikk normalisert
        os.rename(os.path.join(d, "bilde-zoqxaez.jpg"), os.path.join(d, "bilde.jpg"))
        self.assertTrue(B.kontroll(self.ut)["ok"])
        skriv(os.path.join(d, "instruks.txt"), "Les innførselen om KVALBEIN RUNDTOM.\n", "a")
        k = B.kontroll(self.ut)
        self.assertTrue(any("instruks.txt" in f["sted"] and f["term"] == "Kvalbein Rundtom" for f in k["lekkasjer"]))
        kode, o, f = kjor("kontroller", self.ut)
        self.assertEqual(kode, 1)
        self.assertIn("LEKKASJE", o)
        self.assertIn("B0", o)

    def test_metadata_i_bilde(self):
        self.forbered(1)
        d = os.path.join(self.ut, "lesning-1", "bilde.jpg")
        subprocess.run(["magick", d, "-set", "comment", "dap 1791", d], check=True)
        k = B.kontroll(self.ut)
        self.assertTrue(any("metadata" in f["sted"] and f["funnet"] == "1791" for f in k["lekkasjer"]), k["lekkasjer"])

    def test_delstreng_over_fire_tegn(self):
        self.forbered(1)
        skriv(os.path.join(self.ut, "lesning-1", "notat.txt"), "gamle Kvalbeinske slekt")
        k = B.kontroll(self.ut)
        self.assertTrue(any(f["type"] == "delstreng" and f["term"] == "Kvalbein Rundtom" for f in k["lekkasjer"]), k["lekkasjer"])

    def test_symlenke_avvises(self):
        self.forbered(1)
        os.symlink(self.bilde, os.path.join(self.ut, "lesning-1", "kopi.jpg"))
        self.assertTrue(any("symlenke" in f for f in B.kontroll(self.ut)["feil"]))

    def test_git_og_claude_md_oppover(self):
        self.forbered(1)
        os.makedirs(os.path.join(self.t, ".git"))
        k = B.kontroll(self.ut)
        self.assertFalse(k["ok"])
        self.assertTrue(any("git-repo" in t for t in k["miljo"]))

    def test_brukerens_claude_md_gir_delvis_blind_og_treff_gir_ikke_blind(self):
        self.forbered(1)
        skriv(os.path.join(self.konfig, "CLAUDE.md"), "Foretrekker korte svar.")
        k = B.kontroll(self.ut)
        self.assertTrue(k["ok"])
        self.assertEqual(k["blindhetsgrad"], "B2")
        self.assertTrue(any("CLAUDE.md" in c["hva"] for c in k["kontekst"]))
        skriv(os.path.join(self.konfig, "CLAUDE.md"), "Slekten fra Zøqxæz.")
        k = B.kontroll(self.ut)
        self.assertFalse(k["ok"])
        self.assertEqual(k["blindhetsgrad"], "B0")

    def test_streng_krever_nokkel(self):
        self.forbered(1)
        self.assertFalse(B.kontroll(self.ut, "streng")["ok"])
        with mock.patch.dict(os.environ, {"ANTHROPIC_API_KEY": "sk-test"}):
            k = B.kontroll(self.ut)
            self.assertEqual(k["isolasjon"], "streng")
            self.assertEqual(k["blindhetsgrad"], "B3")
            self.assertTrue(B.kontroll(self.ut, "streng")["ok"])


@unittest.skipUnless(MAGICK, SKIP)
class Les(Basis):
    def sim(self, svar):
        sk = os.path.join(self.t, "claude-sim")
        skriv(sk, SIM.format(py=sys.executable))
        os.chmod(sk, os.stat(sk).st_mode | stat.S_IEXEC)
        self.logg = os.path.join(self.t, "logg.jsonl")
        sv = os.path.join(self.t, "svar.json")
        skriv(sv, json.dumps(svar))
        os.environ["SIM_LOGG"], os.environ["SIM_SVAR"] = self.logg, sv
        self.addCleanup(lambda: [os.environ.pop(k, None) for k in ("SIM_LOGG", "SIM_SVAR")])
        return sk

    def test_torrkjoring_standard_og_streng(self):
        self.forbered(2)
        kode, o, f = kjor("les", self.ut, "--modell", "opus", "--maks-usd", "0.5", "--maks-runder", "6")
        self.assertEqual(kode, 0, o + f)
        for flagg in ("--append-system-prompt-file systemprompt.md", "--disable-slash-commands", "--strict-mcp-config", "--tools Read",
                      "--no-session-persistence", "--max-budget-usd 0.5", "--max-turns 6", "--output-format json", "--model opus"):
            self.assertIn(flagg, o)
        self.assertNotIn("--bare", o)
        self.assertIn("Øvre kostnadsgrense: 1 USD", o)
        self.assertIn("Tørrkjøring", o)
        self.assertEqual(o.count("[lesning-"), 2)
        with mock.patch.dict(os.environ, {"ANTHROPIC_API_KEY": "sk-test"}):
            kode, o, f = kjor("les", self.ut)
        self.assertEqual(kode, 0)
        self.assertIn("--bare --system-prompt-file systemprompt.md", o)
        self.assertEqual(o.count("--model claude-opus-5-6"), 2)
        self.assertNotIn("--disable-slash-commands", o)
        self.assertIn("API-fakturering", o)
        self.assertFalse(os.path.exists(os.path.join(B._fasit(self.ut), "svar-1.json")))

    def test_kjor_med_simulert_claude(self):
        self.forbered(2)
        sk = self.sim({"1": "blind: ja\nDiplomatisk transkripsjon\nfoo bar", "2": "blind: ja\nDiplomatisk transkripsjon\nfoo bar"})
        kode, o, f = kjor("les", self.ut, "--claude-bin", sk, "--kjor")
        self.assertEqual(kode, 0, o + f)
        for n in ("1", "2"):
            self.assertTrue(os.path.isfile(os.path.join(B._fasit(self.ut), f"svar-{n}.json")))
            self.assertFalse(os.path.exists(os.path.join(self.ut, f"lesning-{n}", f"svar-{n}.json")))
        loggs = [json.loads(l) for l in B._lesfil(self.logg).splitlines()]
        for row in loggs:
            argv = row["argv"]
            self.assertEqual(argv[argv.index("--model") + 1], "claude-opus-5-6")
        self.assertEqual([os.path.basename(l["cwd"]) for l in loggs], ["lesning-1", "lesning-2"])
        self.assertNotEqual(os.path.dirname(loggs[0]["cwd"]), os.path.dirname(loggs[1]["cwd"]))
        self.assertTrue(all(not os.path.exists(row["cwd"]) for row in loggs))
        self.assertTrue(loggs[0]["stdin"].startswith("Skriv av hele"))
        self.assertNotIn(".fasit", " ".join(loggs[0]["filer"]))
        bruk = B._lesjson(os.path.join(B._fasit(self.ut), "bruk.json"))
        self.assertEqual([f["rapportert_usd"] for f in bruk["filer"]], [0.25, 0.25])
        self.assertIn("Kostnad", o)

    def test_manglende_modellpris_gir_ikke_null_dollar(self):
        self.forbered(1)
        sk = self.sim({"1": "blind: ja\nDiplomatisk transkripsjon\nfoo"})
        kode, o, f = kjor("les", self.ut, "--modell", "claude-uten-pris", "--claude-bin", sk, "--kjor")
        self.assertEqual(kode, 0, o + f)
        self.assertIn("Listeprisestimatet er ukjent", o)
        d = B.sammenlign_data(self.ut)
        self.assertEqual(d["kostnad_sum_usd"]["rapportert"], 0.25)
        self.assertIsNone(d["kostnad_sum_usd"]["listepris_estimat"])
        self.assertIn("Listeprisestimatet er ukjent", B.markdown(d))

    def test_nekter_ved_lekkasje(self):
        self.forbered(1)
        skriv(os.path.join(self.ut, "lesning-1", "instruks.txt"), "Zøqxæz\n", "a")
        sk = self.sim({"1": "x"})
        kode, o, f = kjor("les", self.ut, "--claude-bin", sk, "--kjor")
        self.assertEqual(kode, 1)
        self.assertIn("Nekter å kjøre", o)
        self.assertFalse(os.path.exists(self.logg))

    def test_feilet_kjoring_stopper(self):
        self.forbered(2)
        sk = os.path.join(self.t, "feil-sim")
        skriv(sk, f"#!{sys.executable}\nimport sys\nsys.exit(3)\n")
        os.chmod(sk, 0o755)
        kode, o, f = kjor("les", self.ut, "--claude-bin", sk, "--kjor")
        self.assertEqual(kode, 1)
        self.assertFalse(os.path.exists(os.path.join(B._fasit(self.ut), "svar-2.json")))


A = "blind: ja\n## Diplomatisk transkripsjon\nAnno 1791 den 3: Marts\ndøbt Niels Pedersens Barn\n## Normalisert\nanderledes tekst her\n"
B_ = "blind: ja\n## Diplomatisk transkripsjon\nAnno 1791 den 8: Marts\ndøbt Nils[?] Pedersens/Pedersen Barn\n## Normalisert\nnoe annet\n"
C_ = "blind: nei\nJeg så filnavnet.\n## Diplomatisk transkripsjon\nAnno 1791 den 3: Marts\ndøbt Niels Pedersens Barn\n"


@unittest.skipUnless(MAGICK, SKIP)
class Sammenlign(Les):
    def kjor_alle(self, svar, antall):
        self.forbered(antall)
        sk = self.sim(svar)
        kode, o, f = kjor("les", self.ut, "--claude-bin", sk, "--kjor")
        self.assertEqual(kode, 0, o + f)

    def test_enighet_uenighet_usikre_og_ingen_flertallsfasit(self):
        self.kjor_alle({"1": A, "2": B_, "3": A}, 3)
        d = B.sammenlign_data(self.ut)
        par = {(p["a"], p["b"]): p for p in d["par"]}
        self.assertEqual(par[("lesning-1", "lesning-3")]["avvik"], [])
        p12 = par[("lesning-1", "lesning-2")]
        kat = [a["kategorier"] for a in p12["avvik"]]
        self.assertTrue(any("dato/tall" in k and "forkortelse" in k for k in kat), p12["avvik"])     # «3:» / «8:»
        self.assertTrue(any("navn" in k for k in kat))
        l2 = d["lesere"][1]
        self.assertEqual(sorted(l2["usikre_ord"]), ["Nils[?]", "Pedersens/Pedersen"])
        self.assertEqual(d["lesere"][0]["usikre_ord"], [])
        # normalisert del er ikke med i ordnivåsammenligningen
        self.assertNotIn("anderledes", " ".join(d["lesere"][0]["tokens"]))
        self.assertEqual(d["manifest"]["sha256"], B.sha256(self.bilde))
        self.assertAlmostEqual(d["kostnad_sum_usd"]["rapportert"], 0.75, places=3)
        self.assertIn("listepris_estimat", d["kostnad_sum_usd"])
        kode, o, f = kjor("sammenlign", self.ut)
        self.assertEqual(kode, 0)
        self.assertIn("én historisk kilde", o)
        self.assertIn("ikke 3 uavhengige", o)
        self.assertIn(A.splitlines()[0], o)                     # original transkripsjon uendret i rapporten
        self.assertIn("Anno 1791 den 8: Marts", o)
        self.assertNotIn("%", o)                                # ingen konfidensprosent
        self.assertNotIn("flertall som fasit", o.lower())
        self.assertIn(d["manifest"]["sha256"], o)

    def test_etterkontroll_kan_ikke_oppgradere_lesningen(self):
        self.kjor_alle({"1": A}, 1)
        with mock.patch.dict(os.environ, {"ANTHROPIC_API_KEY": "simulert"}):
            d = B.sammenlign_data(self.ut)
            self.assertEqual(d["lesere"][0]["blindhetsgrad_verktoy"], "B2")
            self.assertNotIn("**B3**", B.markdown(d))
            os.remove(os.path.join(B._fasit(self.ut), "kjoring-1.json"))
            self.assertEqual(B.sammenlign_data(self.ut)["lesere"][0]["blindhetsgrad_verktoy"], "ikke vurdert")

    def test_etterkontroll_finner_ny_lekkasje(self):
        self.kjor_alle({"1": A}, 1)
        skriv(os.path.join(self.ut, "lesning-1", "notat.txt"), "Zøqxæz")
        self.assertEqual(B.sammenlign_data(self.ut)["lesere"][0]["blindhetsgrad_verktoy"], "B0")

    def test_streng_lesning_beholder_grad_uten_nokkel(self):
        with mock.patch.dict(os.environ, {"ANTHROPIC_API_KEY": "simulert"}):
            self.kjor_alle({"1": A}, 1)
        self.assertEqual(B.sammenlign_data(self.ut)["lesere"][0]["blindhetsgrad_verktoy"], "B3")

    def test_blind_nei_rapporteres(self):
        self.kjor_alle({"1": A, "2": C_}, 2)
        d = B.sammenlign_data(self.ut)
        self.assertEqual(d["lesere"][1]["egen_blindhet"], "nei")
        self.assertEqual(d["lesere"][1]["blindhetsgrad_verktoy"], "B0")
        self.assertIn(d["lesere"][0]["blindhetsgrad_verktoy"], ("B2", "B3"))
        kode, o, f = kjor("sammenlign", self.ut)
        self.assertIn("blind: nei", o)

    def test_json_format_og_manglende_svar(self):
        self.forbered(2)
        kode, o, f = kjor("sammenlign", self.ut, "--format", "json")
        self.assertEqual(kode, 0, f)
        d = json.loads(o)
        self.assertFalse(d["lesere"][0]["svar"])
        self.assertEqual(d["par"], [])


class UtenBilde(unittest.TestCase):
    def test_norm_og_lekkasjer(self):
        self.assertEqual(B.norm("Zøqxæz_Å-1791"), "zoqxaez a 1791")
        self.assertTrue(B._lekkasjer(["Qzorbukt"], "mappe-QZORBUKT-1"))
        self.assertFalse(B._lekkasjer(["Qzorbukt"], "lesning-1 bilde"))
        self.assertTrue(B._lekkasjer(["Omnivik"], "omnivikdap", True))

    def test_diplomatisk_uten_overskrift_bruker_hele_svaret(self):
        self.assertEqual(B.diplomatisk("a b\nc"), ["a b", "c"])

    def test_standardinstruks_fra_referanse(self):
        s = B.standardinstruks()
        self.assertEqual(len(s.strip().splitlines()), 5)


if __name__ == "__main__":
    unittest.main()


class BrukerkontekstBareHeleTermer(unittest.TestCase):
    def test_delstreng_i_stor_tekst_gir_ikke_treff(self):
        # «bygd» fra «Omnibygd» skal ikke treffe «bygdebok» i brukerens kontekst, men hele termen skal treffe.
        self.assertEqual(B._lekkasjer(["Omnibygd"], "Et ord om bygdebok og annet.", delstrenger=False), [])
        self.assertTrue(B._lekkasjer(["Omnibygd"], "Han kom fra Omnibygd.", delstrenger=False))


class Grader(unittest.TestCase):
    def test_regler(self):
        G = B.blindhetsgrad
        self.assertEqual(G(True, False, [], "streng", True), "B0")       # lekkasje går foran alt
        self.assertEqual(G(False, True, [], "streng", True), "B1")       # prosjektkontekst
        self.assertEqual(G(False, False, [], "standard", True), "B2")    # brukerkontekst lastes
        self.assertEqual(G(False, False, [], "streng", False), "B2")     # ingen termer: lekkasje ikke kontrollert
        self.assertEqual(G(False, False, [], "streng", True), "B3")
        self.assertEqual(G(False, False, ["mangler nøkkel"], "streng", True), "ikke vurdert")
        for g in ("B0", "B1", "B2", "B3"):
            self.assertIn(g, B.GRADER)


@unittest.skipUnless(MAGICK, SKIP)
class SluttkontrollGrader(Basis):
    sim = Les.sim
    kjor_alle = Sammenlign.kjor_alle
    def test_markdown_og_json_har_samme_grader(self):
        self.kjor_alle({"1": A, "2": C_}, 2)
        d = B.sammenlign_data(self.ut)
        md = B.markdown(d)
        grader = [l["blindhetsgrad_verktoy"] for l in d["lesere"]]
        self.assertEqual(grader[1], "B0")                          # «blind: nei»
        for g in grader:
            self.assertIn(f"**{g}**", md)
        self.assertEqual(d["kontroll"]["blindhetsgrad"], min(grader))  # samlet = laveste
        self.assertIn(f"**{d['kontroll']['blindhetsgrad']}**", md)

    def test_blind_nei_gir_b0_ogsaa_med_nokkel(self):
        with mock.patch.dict(os.environ, {"ANTHROPIC_API_KEY": "simulert"}):
            self.kjor_alle({"1": C_}, 1)
            self.assertEqual(B.sammenlign_data(self.ut)["lesere"][0]["blindhetsgrad_verktoy"], "B0")


@unittest.skipUnless(MAGICK, SKIP)
class TekstfilerBareHeleTermer(Basis):
    def test_delstreng_i_systemprompt_gir_ikke_lekkasje(self):
        # «jeld» fra et oppdiktet navn finnes i det vanlige ordet «gjelder» i systemprompten
        skriv(self.forv, "Fjeldqvarn\n")
        self.forbered(1)
        k = B.kontroll(self.ut)
        self.assertFalse([f for f in k["lekkasjer"] if "systemprompt" in f["sted"]], k["lekkasjer"])
        # hele termen i instruksen er fortsatt en lekkasje
        skriv(os.path.join(self.ut, "lesning-1", "instruks.txt"), "Les navnet Fjeldqvarn.\n", "a")
        self.assertTrue(any("instruks" in f["sted"] for f in B.kontroll(self.ut)["lekkasjer"]))
        # og en delstreng i et filnavn fanges fortsatt
        d = os.path.join(self.ut, "lesning-1")
        os.rename(os.path.join(d, "bilde.jpg"), os.path.join(d, "bilde-fjeldq.jpg"))
        self.assertTrue(any("filnavn" in f["sted"] for f in B.kontroll(self.ut)["lekkasjer"]))


class DiplomatiskUttrekk(unittest.TestCase):
    def test_kommentarer_utenfor_transkripsjonen_tas_ikke_med(self):
        svar = ("blind: ja\n## Diplomatisk transkripsjon\n\n`Anno 1801 døbt Per | Fadd: Ole Ols.`\n\n"
                "Jeg fant ingen usikre bokstaver. Året står i `Døbte Anno 1801` over.\n## Normalisert\nAnno 1801\n")
        self.assertEqual(B.diplomatisk(svar), ["Anno 1801 døbt Per", "Fadd: Ole Ols."])

    def test_kodeblokk(self):
        svar = "## Diplomatisk transkripsjon\n```\nAnno 1801 døbt\nPer Ols.\n```\nKommentar her.\n## Normalisert\nx\n"
        self.assertEqual(B.diplomatisk(svar), ["Anno 1801 døbt", "Per Ols."])

    def test_uten_kode_som_for(self):
        svar = "## Diplomatisk transkripsjon\nAnno 1801 døbt\nPer Ols.\n## Normalisert\nx\n"
        self.assertEqual(B.diplomatisk(svar), ["Anno 1801 døbt", "Per Ols."])


@unittest.skipUnless(MAGICK, SKIP)
class CodexLeser(Basis):
    def test_codex(self):
        self.forbered(2)
        kode, ut, feil = kjor("codex", self.ut)
        self.assertEqual(kode, 0, ut + feil)
        self.assertIn("Tørrkjøring", ut)
        ekte = subprocess.run
        mapper = []

        def kjør(cmd, **kwargs):
            if cmd[0] != "codex":
                return ekte(cmd, **kwargs)
            self.assertIn("read-only", cmd)
            self.assertNotIn("Zøqxæz", kwargs["input"])
            mapper.append(kwargs["cwd"])
            skriv(os.path.join(kwargs["cwd"], "svar.txt"), "blind: ja\n`tekst`")
            return subprocess.CompletedProcess(cmd, 0, '{"type":"turn.completed","usage":{}}', "")

        with mock.patch.object(B.subprocess, "run", kjør):
            self.assertEqual(kjor("codex", self.ut, "--kjor")[0], 0)
            self.assertEqual(kjor("codex", self.ut, "--kjor")[0], 0)
        self.assertEqual(len(set(mapper)), 2)
        self.assertEqual(len(mapper), 2)
        with mock.patch.object(B, "agentbruk") as kostnad:
            r = B.sammenlign_data(self.ut)
            kostnad.assert_not_called()
            self.assertEqual(r["lesere"][0]["blindhetsgrad_verktoy"], "ikke vurdert")
            self.assertEqual(r["lesere"][0]["bruk"], [{}])
