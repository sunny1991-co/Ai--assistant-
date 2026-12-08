import json
import unittest
from pathlib import Path
from log_redact import ace_summary, redact

NB = Path(__file__).resolve().parent / "kaggle_gpu_test.ipynb"

SAMPLE = """[API Server] Loading primary DiT model: acestep-v15-turbo
some progress 10%
Traceback (most recent call last):
  File "/kaggle/working/ACE-Step-1.5/acestep/core/generation/handler/init_service_orchestrator.py", line 150, in initialize_service
ValueError: bad shape
[API Server] ERROR: Primary model failed to load: Error initializing model: bad shape
token=hf_abcdefghijklmnop1234 for someuser at /home/someuser/x and me@example.com
"""


class RedactTests(unittest.TestCase):
    def test_secrets_paths_and_user_removed(self):
        out = ace_summary(SAMPLE, ("someuser",))
        for leaked in ("hf_abcdefghijklmnop1234", "someuser", "/kaggle/working", "/home/", "me@example.com"):
            self.assertNotIn(leaked, out)
        self.assertIn("Error initializing model: bad shape", out)
        self.assertIn("ValueError: bad shape", out)
        self.assertNotIn("some progress", out)

    def test_kaggle_token_and_long_blobs(self):
        out = redact("KGAT_0123456789abcdef and " + "A" * 50 + " and " + "f" * 40)
        self.assertNotIn("KGAT_0123", out)
        self.assertNotIn("A" * 50, out)
        self.assertNotIn("f" * 40, out)

    def test_summary_is_short(self):
        log = "\n".join(f"RuntimeError line {i}" for i in range(500))
        self.assertLessEqual(len(ace_summary(log).splitlines()), 40)

    def test_init_error_kept_even_when_far_back(self):
        log = "Error initializing model: real cause\n" + "\n".join(f"Warning Error {i}" for i in range(200))
        self.assertIn("real cause", ace_summary(log))

    def test_notebook_pins_stable_startup_env(self):
        cell = "".join(json.loads(NB.read_text(encoding="utf8"))["cells"][2]["source"])
        for key in ('CUDA_VISIBLE_DEVICES="0"', 'ACESTEP_DEVICE="cuda"', 'ACESTEP_CONFIG_PATH="acestep-v15-turbo"',
                    'ACESTEP_COMPILE_MODEL="false"', "# @@LOG_REDACT@@", "ace_error.txt"):
            self.assertIn(key, cell)
        self.assertNotIn("[-10000:]", cell)  # raw log is never printed


    def test_kaggle_json_log_is_joined(self):
        from kaggle_submit import log_text
        raw = json.dumps([{"stream_name": "stderr", "data": "Traceback\n"}, {"data": "ValueError: x\n"}])
        self.assertEqual(log_text(raw), "Traceback\nValueError: x\n")
        self.assertEqual(log_text("plain"), "plain")


if __name__ == "__main__":
    unittest.main()
