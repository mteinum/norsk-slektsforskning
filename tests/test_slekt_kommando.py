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

    def kjør(self, *arg, mappe=None, slekt=SLEKT):
        return subprocess.run([ZSH, "-f", slekt, *arg], capture_output=True, text=True, env=self.env,
                              cwd=mappe or self.prosjekt)

    def startet(self, *arg, **kw):
        r = self.kjør(*arg, **kw)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)

    def test_uten_argumenter_vises_menyen(self):
        r = self.kjør()
        self.assertEqual(r.returncode, 0, r.stderr)
        for valg in ("min slekt", "slekt start", "slekt forslag", "slekt opus", "slekt status", "slekt todo", "slekt agenter",
                     "slekt kontroll", "slekt bestillinger", "slekt avslutt", "slekt kostnad", "slekt oppdater"):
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

    def test_todo_viser_apne_oppgaver(self):
        self.skriv("min slekt/todo.md", "## Runde 2\n\n[Rapport](a.md)\n\nLes [boka](b.md).\n\n"
                                        "## Runde 1\n\n- [x] Ferdig\n- [ ] Finn skiftet\n  etter Ola.\n")
        self.skriv("min slekt/forskning/notater/plan.md", "- [ ] Bestill kart\n\nVanlig tekst\n")
        r = self.kjør("todo", mappe=os.path.join(self.prosjekt, "forskning"))
        self.assertEqual(r.returncode, 0, r.stderr)
        for tekst in ("Les boka.", "Finn skiftet etter Ola.", "Bestill kart", "3 åpne oppgaver i 2 filer."):
            self.assertIn(tekst, r.stdout)
        for tekst in ("Ferdig", "Vanlig tekst", "Rapport"):
            self.assertNotIn(tekst, r.stdout)
        self.assertIn("1 åpne oppgaver", self.kjør("todo", "skiftet").stdout)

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

    def git(self, mappe, *arg):
        subprocess.run(["git", "-C", mappe, "-c", "user.name=Test", "-c", "user.email=test@example.invalid", *arg],
                       check=True, capture_output=True, env=self.env)

    def bestillinger_init(self):
        subprocess.run([sys.executable, os.path.join(ROT, "scripts", "arkivbestilling.py"),
                        os.path.join(self.prosjekt, "forskning", "arkivbestillinger.csv"), "init"],
                       check=True, capture_output=True)

    def test_kontroll(self):
        r = self.kjør("kontroll")
        self.assertEqual(r.returncode, 2)
        self.assertIn("kode/personer.py finnes ikke", r.stderr)
        self.skriv("min slekt/kode/personer.py", 'P = [dict(nr=1, navn="Ola Oppdiktet", fodt="1850")]\n')
        r = self.kjør("kontroll", "--streng")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("1 personer. 0 funn", r.stdout)

    def test_bestillinger(self):
        r = self.kjør("bestillinger")
        self.assertEqual(r.returncode, 2)
        self.assertIn("arkivbestilling.py forskning/arkivbestillinger.csv init", r.stderr)
        self.bestillinger_init()
        r = self.kjør("bestillinger")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("OK (0 henvendelser)", r.stdout)

    def test_avslutt_samler_kontrollene(self):
        r = self.kjør("avslutt")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("hoppet over", r.stdout)
        self.bestillinger_init()
        self.skriv("min slekt/kode/personer.py", 'P = [dict(nr=1, navn="Ola Oppdiktet", fodt="1850")]\n')
        r = self.kjør("avslutt")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("Kontrollene er bestått", r.stdout)
        self.skriv("min slekt/kode/personer.py", "raise RuntimeError('ødelagt')\n")
        r = self.kjør("avslutt")
        self.assertEqual(r.returncode, 1)
        self.assertIn("1 kontroll(er) feilet", r.stderr)
        self.assertEqual(self.kjør("avslutt", "a.json", "b.json").returncode, 2)

    def test_kostnad_bruker_siste_okt_for_prosjektet(self):
        r = self.kjør("kostnad")
        self.assertEqual(r.returncode, 2)
        self.assertIn("fant ingen Claude Code-økter", r.stderr)
        mappe = os.path.join(self.t, ".claude", "projects", "".join(c if c.isalnum() else "-" for c in self.prosjekt))
        for navn, tid in (("gammel", 1_000_000_000), ("ny", 1_100_000_000)):
            linje = {"type": "assistant", "timestamp": "2026-01-01T00:00:00Z",
                     "message": {"id": navn, "model": "claude-sonnet-5-6", "usage": {"input_tokens": 10, "output_tokens": 5}}}
            self.skriv(os.path.join(mappe, navn + ".jsonl"), json.dumps(linje) + "\n")
            os.utime(os.path.join(self.t, mappe, navn + ".jsonl"), (tid, tid))
        r = self.kjør("kostnad", "--format", "json")
        self.assertEqual(r.returncode, 0, r.stderr)
        første, resten = r.stdout.split("\n", 1)
        self.assertEqual(første, "Siste økt: ny")
        self.assertEqual([f["navn"] for f in json.loads(resten)["filer"]], ["ny"])

    def test_oppdater_henter_main_og_installerer_agentene(self):
        # Syntetisk skillklon, slik at testen aldri henter eller endrer det ekte repoet.
        opphav, klon = os.path.join(self.t, "opphav"), os.path.join(self.t, "skill")
        for fil in ("bin/slekt", "scripts/installer-agenter.py", "agents/paleographer.md"):
            os.makedirs(os.path.dirname(os.path.join(opphav, fil)), exist_ok=True)
            shutil.copy2(os.path.join(ROT, fil), os.path.join(opphav, fil))
        self.git(self.t, "init", "-q", "-b", "main", opphav)
        self.git(opphav, "add", ".")
        self.git(opphav, "commit", "-qm", "Første")
        self.git(self.t, "clone", "-q", opphav, klon)
        slekt = os.path.join(klon, "bin", "slekt")
        agenter = os.path.join(self.prosjekt, ".claude", "agents")

        r = self.kjør("oppdater", slekt=slekt)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("allerede oppdatert", r.stdout)
        self.assertTrue(os.path.exists(os.path.join(agenter, "paleographer.md")))

        shutil.copy2(os.path.join(ROT, "agents", "genealogist.md"), os.path.join(opphav, "agents"))
        self.git(opphav, "add", ".")
        self.git(opphav, "commit", "-qm", "Ny agent")
        r = self.kjør("oppdater", slekt=slekt)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("Ny agent", r.stdout)
        self.assertTrue(os.path.exists(os.path.join(agenter, "genealogist.md")))

        with open(os.path.join(klon, "agents", "genealogist.md"), "a", encoding="utf-8") as f:
            f.write("lokal endring\n")
        r = self.kjør("oppdater", slekt=slekt)
        self.assertEqual(r.returncode, 2)
        self.assertIn("lokale endringer", r.stderr)
        self.git(klon, "checkout", "-q", "--", ".")
        self.git(klon, "checkout", "-qb", "arbeid")
        r = self.kjør("oppdater", slekt=slekt)
        self.assertEqual(r.returncode, 2)
        self.assertIn("ikke main", r.stderr)

    def test_utenfor_prosjekt_startes_ikke_claude(self):
        for valg in ("start", "forslag", "opus", "status", "agenter", "kontroll", "bestillinger",
                     "avslutt", "kostnad", "oppdater"):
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
