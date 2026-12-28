import os
from pathlib import Path
import runpy
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/arkivbilde.py"


class Test(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d = Path(tmp.name)
        env = patch.dict(os.environ, HOME=tmp.name)
        env.start()
        self.addCleanup(env.stop)
        self.m = runpy.run_path(str(SCRIPT))

    def test_prosess_venter_og_slippes(self):
        import subprocess
        import sys
        code = """import runpy,sys
ko = runpy.run_path(sys.argv[1])['bildeko']
print('klar', flush=True)
with ko():
    print('inne')
"""
        with self.m['bildeko']():
            p = subprocess.Popen([sys.executable, '-c', code, str(SCRIPT)],
                                 stdout=subprocess.PIPE, text=True)
            self.assertEqual(p.stdout.readline().strip(), 'klar')
            with self.assertRaises(subprocess.TimeoutExpired):
                p.wait(timeout=0.1)
        self.assertEqual(p.communicate(timeout=5)[0].strip(), 'inne')
