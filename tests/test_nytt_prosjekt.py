from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "nytt-prosjekt.py"


class Oppstart(unittest.TestCase):
    def test_fra_plan_til_prosjekt(self):
        with tempfile.TemporaryDirectory() as tmp:
            rot = Path(tmp) / "ny slekt"
            cmd = [sys.executable, str(SCRIPT), str(rot)]
            subprocess.run(cmd, check=True, capture_output=True)
            self.assertFalse(rot.exists())
            cmd.append("--opprett")
            r = subprocess.run(cmd, capture_output=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(len(list((rot / ".codex/agents").glob("*.toml"))), 13)
            self.assertTrue((rot / "AGENTS.md").exists())
            self.assertFalse((rot / ".claude").exists())
            self.assertEqual(subprocess.check_output(["git", "remote"], cwd=rot), b"")
            fil = rot / "privat/ny fil.txt"
            fil.write_text("syntetisk")
            self.assertNotEqual(subprocess.run(cmd, capture_output=True).returncode, 0)
            self.assertEqual(fil.read_text(), "syntetisk")
            subprocess.run(["git", "add", "-f", "--", "privat/ny fil.txt"], cwd=rot, check=True)
            test = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests"],
                                  cwd=rot, capture_output=True)
            self.assertNotEqual(test.returncode, 0)
            self.assertIn(b"Private filer", test.stderr)
