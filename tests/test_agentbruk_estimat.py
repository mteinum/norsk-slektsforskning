import json, os, subprocess, sys, tempfile, unittest

SKRIPT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts", "agentbruk.py")


class TestAgentbrukEstimat(unittest.TestCase):
    def test_jsonl_med_annen_endelse_og_estimat(self):
        linjer = [
            {"message": {"id": "a", "model": "claude-sonnet-5-5", "usage": {"input_tokens": 1000000, "cache_creation_input_tokens": 0, "cache_read_input_tokens": 0, "output_tokens": 0}}},
            {"message": {"id": "a", "model": "claude-sonnet-5-5", "usage": {"input_tokens": 1000000, "cache_creation_input_tokens": 0, "cache_read_input_tokens": 0, "output_tokens": 0}}},
            {"message": {"id": "b", "model": "claude-opus-5-5", "usage": {"input_tokens": 0, "cache_creation_input_tokens": 0, "cache_read_input_tokens": 0, "output_tokens": 1000000}}},
        ]
        with tempfile.NamedTemporaryFile("w", suffix=".output", delete=False) as f:
            f.write("\n".join(json.dumps(l) for l in linjer) + "\n")
        ut = subprocess.run([sys.executable, SKRIPT, f.name], capture_output=True, text=True).stdout
        os.remove(f.name)
        self.assertIn("≈22.00", ut)   # 1M sonnet input (2) + 1M opus output (20); duplikat-id telles én gang


if __name__ == "__main__":
    unittest.main()
