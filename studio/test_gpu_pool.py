import time
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import gpu_pool


def provider(name, makes, log, delay=0.0):
    def run(jobs, out, deadline):
        log.append((name, [j[0] for j in jobs]))
        time.sleep(delay)
        return {"ok": True, "clips": {j[0]: {"ok": j[0] in makes} for j in jobs}}
    return name, run


class PoolTests(unittest.TestCase):
    def test_jobs_are_shared_and_failures_move_to_another_provider(self):
        jobs = [(f"s{k}", b"", "p") for k in range(4)]
        log = []
        found = [provider("huggingface", {"s0", "s2", "s1"}, log), provider("kaggle", {"s3"}, log)]
        with TemporaryDirectory() as d:
            r = gpu_pool.run(jobs, Path(d), time.monotonic() + 600, found=found)
        self.assertEqual(sorted(log[:2]), [("huggingface", ["s0", "s2"]), ("kaggle", ["s1", "s3"])])
        self.assertTrue(all(c["ok"] for c in r["clips"].values()))
        self.assertEqual(r["by"]["s1"], "huggingface")            # Kaggle could not, Hugging Face did
        self.assertEqual(r["by"]["s3"], "kaggle")

    def test_no_provider_and_late_provider(self):
        with TemporaryDirectory() as d:
            self.assertEqual(gpu_pool.run([("s0", b"", "p")], Path(d), time.monotonic() + 5, found=[])["state"],
                             "no-credentials")
            log = []
            r = gpu_pool.run([("s0", b"", "p")], Path(d), time.monotonic() + 0.2,
                             found=[provider("slow", {"s0"}, log, delay=1.0)])
        self.assertFalse(r["clips"]["s0"]["ok"])                    # too late: the video does not wait


if __name__ == "__main__":
    unittest.main()
