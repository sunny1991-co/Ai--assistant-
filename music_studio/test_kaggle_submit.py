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
                        nb = json.loads(Path("kaggle_job/music.ipynb").read_text())
                        self.assertEqual(len(nb["cells"]), 4)
                        for cell in nb["cells"]:
                            if cell["cell_type"] == "code":
                                compile("".join(cell["source"]), "<notebook>", "exec")
                        code = "".join(nb["cells"][-1]["source"])
                        self.assertIn(repr(topic), code)
                        self.assertIn(repr("45"), code)
                    if args[2] == "status":
                        return subprocess.CompletedProcess(args, 0, stdout="Kernel status: COMPLETE")
                    if args[2] == "output":
                        folder = Path("music_gpu_output/test")
                        folder.mkdir()
                        data = b"mock-only audio"
                        (folder/"song.mp3").write_bytes(data)
                        (folder/"report.json").write_text(json.dumps({"technical_passed":True,"sha256":hashlib.sha256(data).hexdigest()}))
                    return subprocess.CompletedProcess(args, 0)
                with patch.dict(os.environ, {"KAGGLE_API_TOKEN":"fake-test-token","KAGGLE_USERNAME":"test-user","GITHUB_RUN_ID":"123"}, clear=True), patch.object(subprocess, "run", side_effect=fake_cli) as run:
                    kaggle_submit.main()
                    self.assertEqual([c.args[0][2] for c in run.call_args_list], ["push","status","output"])
            finally:
                os.chdir(original)

if __name__ == "__main__":
    unittest.main()
