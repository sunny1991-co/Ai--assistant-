import hashlib
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import kaggle_submit

SOURCE = Path(__file__).resolve().parent

class KaggleSubmissionTests(unittest.TestCase):
    def test_no_auth_no_submission(self):
        with patch.dict(os.environ, {}, clear=True), patch.object(subprocess, "run") as run:
            with self.assertRaises(SystemExit):
                kaggle_submit.main()
            run.assert_not_called()

    def test_private_job_and_retrieval(self):
        original = Path.cwd()
        with tempfile.TemporaryDirectory() as d:
            try:
                os.chdir(d)
                Path("music_studio").mkdir()
                shutil.copy(SOURCE/"kaggle_gpu_test.ipynb", "music_studio")
                topic = "माँ का प्यार 'और' यादें"
                Path("music_studio/gpu_request.json").write_text(json.dumps({"genre":"sad","topic":topic,"duration":45}), encoding="utf8")
                def fake_cli(args, **kwargs):
                    if args[2] == "push":
                        meta = json.loads(Path("kaggle_job/kernel-metadata.json").read_text())
                        self.assertTrue(meta["is_private"])
                        self.assertTrue(meta["enable_gpu"])
                        self.assertEqual(meta["kernel_sources"], ["test-user/sahayak-music-cache"])
                        nb = json.loads(Path("kaggle_job/music.ipynb").read_text())
                        self.assertEqual(len(nb["cells"]), 4)
                        for cell in nb["cells"]:
                            if cell["cell_type"] == "code":
                                compile("".join(cell["source"]), "<notebook>", "exec")
                        setup = "".join(nb["cells"][1]["source"])
                        self.assertIn("ACE_COMMIT="+repr(kaggle_submit.ACE_COMMIT), setup)
                        self.assertIn("sahayak_cache.tar", setup)
                        startup = "".join(nb["cells"][2]["source"])
                        self.assertNotIn("@@LOG_REDACT@@", startup)
                        self.assertIn("def ace_summary", startup)
                        code = "".join(nb["cells"][-1]["source"])
                        self.assertIn(repr(topic), code)
                        self.assertIn("'duration': 45", code)
                        self.assertIn("'lyrics_file': None", code)
                        self.assertIn("NEED_LLM=True", startup)
                    if args[2] == "status":
                        return subprocess.CompletedProcess(args, 0, stdout="test-user/sahayak-music-123 has status COMPLETE")
                    if args[2] == "output":
                        folder = Path("music_gpu_output/test")
                        folder.mkdir()
                        data = b"mock-only audio"
                        (folder/"song.mp3").write_bytes(data)
                        (folder/"report.json").write_text(json.dumps({"technical_passed":True,"sha256":hashlib.sha256(data).hexdigest()}))
                    if args[2] == "push":
                        return subprocess.CompletedProcess(args, 0, stdout="Pushed, see https://www.kaggle.com/code/test-user/sahayak-music-123")
                    return subprocess.CompletedProcess(args, 0)
                printed = []
                with patch.dict(os.environ, {"KAGGLE_API_TOKEN":"fake-test-token","KAGGLE_USERNAME":"test-user","GITHUB_RUN_ID":"123"}, clear=True), patch.object(subprocess, "run", side_effect=fake_cli) as run, \
                        patch("builtins.print", side_effect=lambda *a, **k: printed.append(" ".join(map(str, a)))):
                    kaggle_submit.main()
                    self.assertNotIn("test-user", "\n".join(printed))
                    self.assertIn("MP3 downloaded and verified", "\n".join(printed))
                    self.assertEqual([c.args[0][2] for c in run.call_args_list], ["status","push","status","output"])
            finally:
                os.chdir(original)

    def test_failed_run_prints_only_redacted_error(self):
        original = Path.cwd()
        with tempfile.TemporaryDirectory() as d:
            try:
                os.chdir(d)
                Path("music_studio").mkdir()
                shutil.copy(SOURCE/"kaggle_gpu_test.ipynb", "music_studio")
                Path("music_studio/gpu_request.json").write_text(json.dumps({"genre":"bhakti","topic":"भक्ति","duration":30}), encoding="utf8")
                def fake_cli(args, **kwargs):
                    if args[2] == "status":
                        return subprocess.CompletedProcess(args, 0, stdout="Kernel status: ERROR")
                    if args[2] == "output":
                        Path("music_gpu_error").mkdir(exist_ok=True)
                        Path("music_gpu_error/ace_error.txt").write_text("ACE exited during startup\nError initializing model: boom for test-user hf_secretsecret123", encoding="utf8")
                    return subprocess.CompletedProcess(args, 0)
                printed = []
                with patch.dict(os.environ, {"KAGGLE_API_TOKEN":"fake-test-token","KAGGLE_USERNAME":"test-user","GITHUB_RUN_ID":"124"}, clear=True), \
                        patch.object(subprocess, "run", side_effect=fake_cli), patch("builtins.print", side_effect=lambda *a, **k: printed.append(" ".join(map(str, a)))):
                    with self.assertRaises(SystemExit):
                        kaggle_submit.main()
                text = "\n".join(printed)
                self.assertIn("Error initializing model: boom", text)
                self.assertNotIn("hf_secretsecret123", text)
                self.assertNotIn("for test-user", text)
            finally:
                os.chdir(original)

    def test_cache_build_is_private_cpu_only(self):
        original = Path.cwd()
        with tempfile.TemporaryDirectory() as d:
            try:
                os.chdir(d)
                Path("music_studio").mkdir()
                shutil.copy(SOURCE/"kaggle_gpu_test.ipynb", "music_studio")
                def fake_cli(args, **kwargs):
                    if args[2] == "push":
                        meta = json.loads(Path("kaggle_cache_job/kernel-metadata.json").read_text())
                        self.assertEqual(meta["id"], "test-user/sahayak-music-cache")
                        self.assertTrue(meta["is_private"])
                        self.assertFalse(meta["enable_gpu"])
                        self.assertNotIn("--accelerator", args)
                        nb = json.loads(Path("kaggle_cache_job/cache.ipynb").read_text())
                        code = ["".join(c["source"]) for c in nb["cells"] if c["cell_type"] == "code"]
                        for c in code:
                            compile(c, "<notebook>", "exec")
                        self.assertNotIn("nvidia-smi", code[0])
                        self.assertIn("acestep-5Hz-lm-0.6B", code[1])
                        self.assertNotIn("acestep-api", "".join(code))
                        return subprocess.CompletedProcess(args, 0, stdout="pushed to test-user")
                    return subprocess.CompletedProcess(args, 0, stdout="test-user/sahayak-music-cache has status complete")
                printed = []
                with patch.dict(os.environ, {"KAGGLE_API_TOKEN":"fake-test-token","KAGGLE_USERNAME":"test-user","GITHUB_RUN_ID":"125"}, clear=True), \
                        patch.object(subprocess, "run", side_effect=fake_cli) as run, patch("builtins.print", side_effect=lambda *a, **k: printed.append(" ".join(map(str, a)))):
                    kaggle_submit.build_cache()
                self.assertEqual([c.args[0][2] for c in run.call_args_list], ["push","status"])
                self.assertNotIn("test-user", "\n".join(printed))
            finally:
                os.chdir(original)

    def test_fast_batch_without_llm(self):
        original = Path.cwd()
        with tempfile.TemporaryDirectory() as d:
            try:
                os.chdir(d)
                Path("music_studio").mkdir()
                shutil.copy(SOURCE/"kaggle_gpu_test.ipynb", "music_studio")
                Path("music_studio/song_a.txt").write_text("[Chorus]\nगीत", encoding="utf8")
                songs = [{"genre":"bhakti","topic":"भक्ति","duration":60,"lyrics_file":"music_studio/song_a.txt"},
                         {"genre":"sad","topic":"याद","duration":45,"lyrics_file":"music_studio/song_a.txt"}]
                Path("music_studio/gpu_request.json").write_text(json.dumps({"songs":songs,"accelerator":"NvidiaTeslaP100"}), encoding="utf8")
                def fake_cli(args, **kwargs):
                    if args[2] == "push":
                        self.assertEqual(args[args.index("--accelerator")+1], "NvidiaTeslaP100")
                        setup = "".join(json.loads(Path("kaggle_job/music.ipynb").read_text())["cells"][1]["source"])
                        self.assertIn("GPU architecture not supported", setup)
                        nb = json.loads(Path("kaggle_job/music.ipynb").read_text())
                        startup = "".join(nb["cells"][2]["source"])
                        self.assertIn("NEED_LLM=False", startup)
                        jobs = "".join(nb["cells"][3]["source"])
                        self.assertEqual(jobs.count("music_studio/song_a.txt"), 2)
                        compile(startup, "<s>", "exec"); compile(jobs, "<j>", "exec")
                    if args[2] == "status":
                        return subprocess.CompletedProcess(args, 0, stdout="has status complete")
                    if args[2] == "output":
                        for name in ("a", "b"):
                            folder = Path("music_gpu_output")/name
                            folder.mkdir()
                            data = name.encode() * 10
                            (folder/"song.mp3").write_bytes(data)
                            (folder/"report.json").write_text(json.dumps({"technical_passed":True,"sha256":hashlib.sha256(data).hexdigest(),"genre":"bhakti","duration_seconds":60}))
                    return subprocess.CompletedProcess(args, 0)
                with patch.dict(os.environ, {"KAGGLE_API_TOKEN":"fake-test-token","KAGGLE_USERNAME":"test-user","GITHUB_RUN_ID":"126"}, clear=True), patch.object(subprocess, "run", side_effect=fake_cli):
                    kaggle_submit.main()
            finally:
                os.chdir(original)

    def test_bad_requests_rejected(self):
        bad = [{"songs": []}, {"songs": [{"genre":"bhakti","topic":"x","duration":60}]*5},
               {"genre":"bhakti","topic":"x","duration":60,"lyrics_file":"../secret.txt"},
               {"genre":"bhakti","topic":"x","duration":60,"lyrics_file":"music_studio/missing.txt"}]
        for request in bad:
            with self.assertRaises(SystemExit):
                kaggle_submit.parse_request(request)

if __name__ == "__main__":
    unittest.main()
