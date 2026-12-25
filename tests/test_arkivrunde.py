"""Syntetiske tester for arkivrunde.sh. `claude` simuleres, så ingen modellkall gjøres."""
import json, os, shutil, subprocess, sys, tempfile, unittest

ROT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKRIPT = os.path.join(ROT, "scripts", "arkivrunde.sh")
ZSH = shutil.which("zsh")


@unittest.skipUnless(ZSH, "zsh mangler")
class Arkivrunde(unittest.TestCase):
    def setUp(self):
        self.t = os.path.realpath(tempfile.mkdtemp(prefix="arkivrunde-"))
        self.addCleanup(shutil.rmtree, self.t, True)
        self.bin = os.path.join(self.t, "bin")
        self.prosjekt = os.path.join(self.t, "min slekt")
        os.makedirs(self.bin)
        os.makedirs(self.prosjekt)

    def lag_claude(self):
        sti = os.path.join(self.bin, "claude")
        with open(sti, "w", encoding="utf-8") as f:
            f.write(f"#!{sys.executable}\nimport json, os, sys\nprint(json.dumps([os.getcwd(), sys.argv[1:]]))\nsys.exit(7)\n")
        os.chmod(sti, 0o755)

    def kjør(self, *arg, cwd=None):
        # -f hopper over brukerens zsh-oppsett, som kunne lagt en ekte claude i PATH.
        return subprocess.run([ZSH, "-f", SKRIPT, *arg], capture_output=True, text=True, cwd=cwd or self.t,
                              env={"PATH": self.bin, "HOME": self.t})

    def test_starter_sonnet_i_prosjektet_med_argumentene_urort(self):
        self.lag_claude()
        r = self.kjør("min slekt", "--chrome", "Les siste status.")
        self.assertEqual(json.loads(r.stdout), [self.prosjekt, ["--model", "sonnet", "--chrome", "Les siste status."]])
        self.assertEqual(r.returncode, 7, "returkoden fra claude skal bevares")

    def test_uten_argumenter_brukes_gjeldende_mappe(self):
        self.lag_claude()
        r = self.kjør(cwd=self.prosjekt)
        self.assertEqual(json.loads(r.stdout), [self.prosjekt, ["--model", "sonnet"]])

    def test_ukjent_mappe_starter_ikke_claude(self):
        self.lag_claude()
        r = self.kjør("finnes-ikke", "Les siste status.")
        self.assertEqual((r.returncode, r.stdout), (2, ""))
        self.assertIn("finnes-ikke", r.stderr)

    def test_manglende_claude_gir_tydelig_feil(self):
        r = self.kjør("min slekt")
        self.assertEqual((r.returncode, r.stdout), (127, ""))
        self.assertIn("claude", r.stderr)


if __name__ == "__main__":
    unittest.main()
