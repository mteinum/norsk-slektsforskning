"""Syntetiske tester for bin/slekt. `claude` simuleres, så ingen modellkall gjøres."""
import json, os, shutil, subprocess, sys, tempfile, unittest

ROT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SLEKT = os.path.join(ROT, "bin", "slekt")
ZSH = shutil.which("zsh")


@unittest.skipUnless(ZSH, "zsh mangler")
class Slekt(unittest.TestCase):
    def setUp(self):
        self.t = os.path.realpath(tempfile.mkdtemp(prefix="slekt-"))
        self.addCleanup(shutil.rmtree, self.t, True)
        self.bin = os.path.join(self.t, "bin")
        self.prosjekt = os.path.join(self.t, "min slekt")
        os.makedirs(self.bin)
        os.makedirs(os.path.join(self.prosjekt, "forskning", "notater"))
        # Miljøet peker bort fra brukerens Git-oppsett og eventuelle repo rundt testmappen.
        self.env = {"PATH": self.bin + os.pathsep + os.environ["PATH"], "HOME": self.t,
                    "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1", "GIT_CEILING_DIRECTORIES": self.t}
        subprocess.run(["git", "init", "-q", "-b", "main", self.prosjekt], check=True, env=self.env)
        self.skriv("bin/claude", f"#!{sys.executable}\nimport json, os, sys\nprint(json.dumps([os.getcwd(), sys.argv[1:]]))\n")
        os.chmod(os.path.join(self.bin, "claude"), 0o755)

    def skriv(self, sti, tekst):
        sti = os.path.join(self.t, sti)
        os.makedirs(os.path.dirname(sti), exist_ok=True)
        with open(sti, "w", encoding="utf-8") as f:
            f.write(tekst)

    def kjør(self, *arg, mappe=None):
        return subprocess.run([ZSH, "-f", SLEKT, *arg], capture_output=True, text=True, env=self.env,
                              cwd=mappe or self.prosjekt)

    def startet(self, *arg, **kw):
        r = self.kjør(*arg, **kw)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)

    def test_uten_argumenter_vises_menyen(self):
        r = self.kjør()
        self.assertEqual(r.returncode, 0, r.stderr)
        for valg in ("min slekt", "slekt start", "slekt forslag", "slekt opus", "slekt status", "slekt agenter"):
            self.assertIn(valg, r.stdout)

    def test_start_fra_undermappe_bruker_sonnet_i_prosjektroten(self):
        svar = self.startet("start", "--chrome", mappe=os.path.join(self.prosjekt, "forskning", "notater"))
        self.assertEqual(svar, [self.prosjekt, ["--model", "sonnet", "--chrome"]])

    def test_opus(self):
        self.assertEqual(self.startet("opus", "Hei der"), [self.prosjekt, ["--model", "opus", "Hei der"]])

    def test_forslag_leser_hoyeste_runde_og_ber_om_valg_forst(self):
        for navn in ("status.md", "status-runde-9.md", "status-runde-10.md", "status-runde-gammel.md"):
            self.skriv(f"min slekt/forskning/{navn}", "")
        modell, bestilling = self.startet("forslag")[1][:2], self.startet("forslag")[1][2]
        self.assertEqual(modell, ["--model", "sonnet"])
        self.assertIn("forskning/status-runde-10.md", bestilling)
        self.assertIn("Ikke start søk", bestilling)

    def test_forslag_uten_statusfil(self):
        self.assertIn("Les siste status", self.startet("forslag")[1][2])

    def test_status_uten_modellkall(self):
        self.skriv("bin/claude", "#!/bin/sh\necho claude-startet\n")
        self.skriv("min slekt/forskning/status.md", "")
        r = self.kjør("status")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("main (1 endrede", r.stdout)
        self.assertIn("forskning/status.md", r.stdout)
        self.assertNotIn("claude-startet", r.stdout)

    def test_status_melder_om_datakontrollen_feiler(self):
        self.skriv("min slekt/kode/personer.py", "raise RuntimeError('ødelagt')\n")
        r = self.kjør("status")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("Datakontroll: feilet", r.stdout)

    def test_agenter_plan_endrer_ingenting_og_install_fra_undermappe(self):
        agenter = os.path.join(self.prosjekt, ".claude", "agents")
        r = self.kjør("agenter", "plan")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("ny", r.stdout)
        self.assertFalse(os.path.exists(agenter))
        r = self.kjør("agenter", mappe=os.path.join(self.prosjekt, "forskning", "notater"))
        self.assertEqual(r.returncode, 0, r.stderr)
        md = lambda d: sorted(f for f in os.listdir(d) if f.endswith(".md"))
        self.assertEqual(md(agenter), md(os.path.join(ROT, "agents")))

    def test_agenter_avviser_ukjent_handling(self):
        r = self.kjør("agenter", "slett")
        self.assertEqual((r.returncode, r.stdout), (2, ""))
        self.assertIn("slekt agenter [plan]", r.stderr)

    def test_utenfor_prosjekt_startes_ikke_claude(self):
        for valg in ("start", "forslag", "opus", "status", "agenter"):
            with self.subTest(valg):
                r = self.kjør(valg, mappe=self.t)
                self.assertEqual((r.returncode, r.stdout), (2, ""))
                self.assertIn("forskning/", r.stderr)

    def test_ukjent_valg(self):
        r = self.kjør("strat")
        self.assertEqual((r.returncode, r.stdout), (2, ""))
        self.assertIn("ukjent valg: strat", r.stderr)


if __name__ == "__main__":
    unittest.main()
