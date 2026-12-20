from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest

try:
    import tomllib
except ImportError:
    tomllib = None

scripts = Path(__file__).parents[1] / "scripts"
installer = runpy.run_path(str(scripts / "installer-codex.py"))["installer"]


class Codex(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.rot = Path(d.name)

    def test_migrering(self):
        gammel = self.rot / "CLAUDE.md"
        gammel.write_text("lokalt")
        self.assertEqual(installer(self.rot, False), 14)
        self.assertFalse((self.rot / ".codex").exists())
        installer(self.rot, True)
        self.assertIn("CLAUDE.md", (self.rot / "AGENTS.md").read_text())
        self.assertEqual(gammel.read_text(), "lokalt")
        self.assertEqual(installer(self.rot, True), 0)
        for fil in (self.rot / ".codex/agents").glob("*.toml"):
            if tomllib:
                t = tomllib.loads(fil.read_text())
                self.assertEqual(t["name"], fil.stem)
                self.assertTrue(t["description"])
                self.assertNotIn("{{SKILL_DIR}}", t["developer_instructions"])

    def test_behold(self):
        regler = self.rot / "AGENTS.md"
        regler.write_text("lokalt")
        installer(self.rot, True)
        self.assertEqual(regler.read_text(), "lokalt")
        fil = next((self.rot / ".codex/agents").glob("*.toml"))
        fil.write_text("tilpasset")
        with self.assertRaises(ValueError):
            installer(self.rot, True)
        self.assertEqual(fil.read_text(), "tilpasset")

    def test_lenke(self):
        (self.rot / ".codex").symlink_to(self.rot, target_is_directory=True)
        with self.assertRaises(ValueError):
            installer(self.rot, True)

    def test_claude_valgfritt(self):
        rot = self.rot / "prosjekt"
        subprocess.run([sys.executable, str(scripts / "nytt-prosjekt.py"), str(rot),
                        "--opprett","--claude"], check=True, capture_output=True)
        self.assertTrue((rot / "CLAUDE.md").is_file())
        self.assertEqual(len(list((rot / ".claude/agents").glob("*.md"))), 13)
