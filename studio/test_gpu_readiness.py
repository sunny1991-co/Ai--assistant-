import unittest
from unittest.mock import patch
import gpu_readiness as gpu

class ReadinessTest(unittest.TestCase):
    def test_missing_tokens(self):
        with patch.dict("os.environ", {}, clear=True):
            out = gpu.report()
        self.assertIn("Missing token pair", out)
        self.assertIn("NOT MEASURED", out)
        self.assertIn("Paperspace", out)

    def test_dry_run_does_not_probe_or_leak(self):
        with patch.dict("os.environ", {"MODAL_TOKEN_ID":"sample-private-id","MODAL_TOKEN_SECRET":"sample-private-secret","HF_TOKEN":"sample-private-hf","KAGGLE_API_TOKEN":"sample-private-kaggle"}, clear=True), patch.object(gpu, "command_status") as cli, patch.object(gpu, "hf_status") as hf:
            out = gpu.report()
            cli.assert_not_called()
            hf.assert_not_called()
        self.assertNotIn("sample-private", out)
        self.assertEqual(out.count("Configured"), 3)

    def test_probe_uses_only_fixed_read_only_commands(self):
        with patch.dict("os.environ", {"MODAL_TOKEN_ID":"x","MODAL_TOKEN_SECRET":"x","KAGGLE_API_TOKEN":"x","KAGGLE_KERNEL":"owner/notebook","HF_TOKEN":"x"}, clear=True), patch.object(gpu, "command_status", return_value="OK") as cli, patch.object(gpu, "hf_status", return_value="OK") as hf:
            gpu.report(True)
        self.assertEqual([c.args[0] for c in cli.call_args_list], [["modal","app","list"], ["kaggle","kernels","status","owner/notebook"]])
        hf.assert_called_once()

if __name__ == "__main__":
    unittest.main()
