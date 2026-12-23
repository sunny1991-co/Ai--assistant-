"""Each channel's own free GPU account first (owner, 15 Dec: wife → Sanatan, mother → Sach Samjho, brother → Music Studio), then the common one."""
import json
import os
import subprocess
import time
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

import gpu_clip
import gpu_prep
import hf_clip

HERE = Path(__file__).resolve().parent
COMMON = {"KAGGLE_USERNAME": "owner1", "KAGGLE_API_TOKEN": "KGAT_common"}


class KaggleAccountsTest(unittest.TestCase):
    def test_channel_account_first_with_only_its_own_token(self):
        env = dict(COMMON, KAGGLE_USERNAME_CHANNEL="wife1", KAGGLE_API_TOKEN_CHANNEL="KGAT_wife", PATH="/bin")
        with patch.dict(os.environ, env, clear=True):
            got = gpu_clip.accounts()
        self.assertEqual([u for u, _ in got], ["wife1", "owner1"])
        first = got[0][1]
        self.assertEqual((first["KAGGLE_USERNAME"], first["KAGGLE_API_TOKEN"]), ("wife1", "KGAT_wife"))
        self.assertFalse([k for k in first if k.endswith("_CHANNEL")])
        self.assertEqual(got[1][1]["KAGGLE_API_TOKEN"], "KGAT_common")
        self.assertEqual(first["PATH"], "/bin")

    def test_older_kaggle_json_key_goes_in_kaggle_key(self):
        with patch.dict(os.environ, {"KAGGLE_USERNAME_CHANNEL": "mom1", "KAGGLE_API_TOKEN_CHANNEL": "0123456789abcdef" * 2}, clear=True):
            (user, env), = gpu_clip.accounts()
        self.assertEqual(user, "mom1")
        self.assertIn("KAGGLE_KEY", env)
        self.assertNotIn("KAGGLE_API_TOKEN", env)

    def test_no_channel_account_keeps_the_common_one(self):
        with patch.dict(os.environ, COMMON, clear=True):
            self.assertEqual(gpu_clip.credentials(), "owner1")
        with patch.dict(os.environ, dict(COMMON, KAGGLE_USERNAME_CHANNEL="owner1", KAGGLE_API_TOKEN_CHANNEL="x"), clear=True):
            self.assertEqual(len(gpu_clip.accounts()), 1)      # the same account twice is tried once

    def test_run_falls_back_to_the_common_account(self):
        tried = []

        def submit(jobs, slug, user, **kw):
            tried.append(user)
            if user == "wife1":
                raise RuntimeError("Kaggle push failed: Maximum batch GPU session count of 2 reached")
            return f"{user}/{slug}"
        env = dict(COMMON, KAGGLE_USERNAME_CHANNEL="wife1", KAGGLE_API_TOKEN_CHANNEL="KGAT_wife")
        with TemporaryDirectory() as d, patch.dict(os.environ, env, clear=True), \
                patch.object(gpu_clip, "submit", side_effect=submit), \
                patch.object(gpu_clip, "status", return_value="complete"), \
                patch.object(gpu_clip, "fetch", return_value={"clips": {"a": {"ok": True}}}) as fetch, \
                patch.object(gpu_clip.time, "sleep"):
            rep = gpu_clip.run([("a", b"x", "p")], "s", d, time.monotonic() + 600, width=64, height=64)
        self.assertEqual(tried, ["wife1", "owner1"])
        self.assertEqual(fetch.call_args.args[0], "owner1/s")
        self.assertEqual(rep["state"], "done")

    def test_notebook_without_internet_moves_to_the_common_account(self):
        # 17–19 Dec: the wife's account took the song but its notebook could not reach the internet
        tried = []
        no_net = {"ok": False, "error": "CalledProcessError(128, ['git', 'clone', '--depth', '1', 'https://github.com/x'])"}
        env = dict(COMMON, KAGGLE_USERNAME_CHANNEL="wife1", KAGGLE_API_TOKEN_CHANNEL="KGAT_wife")
        with TemporaryDirectory() as d, patch.dict(os.environ, env, clear=True), \
                patch.object(gpu_clip, "submit", side_effect=lambda jobs, slug, user, **kw: tried.append(user) or f"{user}/{slug}"), \
                patch.object(gpu_clip, "status", return_value="complete"), \
                patch.object(gpu_clip, "fetch", side_effect=[dict(no_net), {"clips": {"song": {"ok": True}}}]), \
                patch.object(gpu_clip.time, "sleep"):
            rep = gpu_clip.run([("song", b"", "p")], "s", d, time.monotonic() + 600)
        self.assertEqual(tried, ["wife1", "owner1"])
        self.assertTrue(rep["clips"]["song"]["ok"])

    def test_a_real_song_failure_is_not_retried(self):
        tried = []
        env = dict(COMMON, KAGGLE_USERNAME_CHANNEL="wife1", KAGGLE_API_TOKEN_CHANNEL="KGAT_wife")
        with TemporaryDirectory() as d, patch.dict(os.environ, env, clear=True), \
                patch.object(gpu_clip, "submit", side_effect=lambda jobs, slug, user, **kw: tried.append(user) or f"{user}/{slug}"), \
                patch.object(gpu_clip, "status", return_value="complete"), \
                patch.object(gpu_clip, "fetch", return_value={"ok": False, "error": "CUDA out of memory"}), \
                patch.object(gpu_clip.time, "sleep"):
            gpu_clip.run([("song", b"", "p")], "s", d, time.monotonic() + 600)
        self.assertEqual(tried, ["wife1"])

    def test_status_uses_the_handles_own_account(self):
        env = dict(COMMON, KAGGLE_USERNAME_CHANNEL="wife1", KAGGLE_API_TOKEN_CHANNEL="KGAT_wife")
        with patch.dict(os.environ, env, clear=True), patch.object(gpu_clip.subprocess, "run",
                                                                  return_value=SimpleNamespace(returncode=0, stdout="complete")) as r:
            gpu_clip.status("owner1/s")
        self.assertEqual(r.call_args.kwargs["env"]["KAGGLE_API_TOKEN"], "KGAT_common")

    def test_early_job_remembers_which_account_took_it(self):
        env = dict(COMMON, KAGGLE_USERNAME_CHANNEL="wife1", KAGGLE_API_TOKEN_CHANNEL="KGAT_wife")

        def push(jobs, slug, user, **kw):
            if user == "wife1":
                raise RuntimeError("quota")
        with TemporaryDirectory() as d, patch.dict(os.environ, env, clear=True):
            note = gpu_prep.send("rashifal", "2026-12-17", [("a", b"x", "p")], (576, 576), Path(d) / "rashifal-2026-12-17", push=push)
            self.assertEqual((note["state"], note["account"]), ("sent", 1))
            self.assertNotIn("owner1", json.dumps(note))
            seen = []
            gpu_prep.collect("rashifal", "2026-12-17", [("a", b"x", "p")], Path(d) / "out", time.monotonic() + 5, root=d,
                             status=lambda h: seen.append(h) or "error")
        self.assertEqual(seen, ["owner1/sanatan-rashifal-2026-12-17"])


class HuggingFaceAccountsTest(unittest.TestCase):
    def test_channel_token_first_while_it_has_free_time(self):
        with patch.dict(os.environ, {"HF_TOKEN_CHANNEL": "hf_wife", "HF_TOKEN": "hf_owner"}, clear=True):
            self.assertEqual(hf_clip.tokens(), ["hf_wife", "hf_owner"])
            with patch.object(hf_clip, "left", side_effect=lambda t: 3 if t == "hf_wife" else 2):
                self.assertEqual((hf_clip.plan(), hf_clip.capacity()), ([("hf_wife", 3), ("hf_owner", 2)], 5))
            with patch.object(hf_clip, "left", side_effect=lambda t: 0 if t == "hf_wife" else 2):
                self.assertEqual((hf_clip.plan(), hf_clip.capacity()), ([("hf_wife", 0), ("hf_owner", 2)], 2))
            with patch.object(hf_clip, "left", return_value=7):        # never more than a share of the common account
                self.assertEqual(hf_clip.plan(), [("hf_wife", 7), ("hf_owner", 2)])
            seen = []
            def one(account, jobs, out, deadline):
                seen.append((account, [j[0] for j in jobs]))
                return {"clips": {j[0]: {"ok": account == "hf_owner" or j[0] == "a"} for j in jobs}}
            with patch.object(hf_clip, "left", return_value=2), patch.object(hf_clip, "_run", side_effect=one):
                rep = hf_clip.run([(n, b"", "p") for n in "abc"], "x", 0)
            self.assertEqual(seen, [("hf_wife", ["a", "b"]), ("hf_owner", ["b", "c"])])   # what one could not make goes on
            self.assertTrue(rep["ok"] and all(c["ok"] for c in rep["clips"].values()))
            self.assertLess(hf_clip.need(), hf_clip.CLIP_NEEDS)

    def test_common_only(self):
        with patch.dict(os.environ, {"HF_TOKEN": "hf_owner"}, clear=True):
            self.assertTrue(hf_clip.available())
            self.assertEqual(hf_clip.tokens(), ["hf_owner"])
        with patch.dict(os.environ, {}, clear=True):
            self.assertFalse(hf_clip.available())


class ChannelKeysScriptTest(unittest.TestCase):
    def run_script(self, channel, env):
        out = subprocess.run(["bash", "-c", f'CHANNEL_KEYS={channel}; source "{HERE}/channel_keys.sh" >/dev/null; env'],
                             capture_output=True, text=True, env=dict(env, PATH=os.environ["PATH"]), check=True).stdout
        return dict(line.split("=", 1) for line in out.splitlines() if "=" in line)

    def test_only_this_channels_account_is_kept(self):
        env = {"KAGGLE_USERNAME": "owner1", "KAGGLE_USERNAME_SANATAN": "wife1", "KAGGLE_USERNAME_KHOJ": "mom1",
               "HF_TOKEN_KHOJ": "hf_mom", "HF_TOKEN": "hf_owner"}
        got = self.run_script("KHOJ", env)
        self.assertEqual((got.get("KAGGLE_USERNAME_CHANNEL"), got.get("HF_TOKEN_CHANNEL")), ("mom1", "hf_mom"))
        self.assertEqual((got["KAGGLE_USERNAME"], got["HF_TOKEN"]), ("owner1", "hf_owner"))
        self.assertFalse([k for k in got if k.endswith(("_SANATAN", "_KHOJ", "_MAKEOVER"))])
        got = self.run_script("MAKEOVER", env)
        self.assertNotIn("KAGGLE_USERNAME_CHANNEL", got)
        self.assertNotIn("HF_TOKEN_CHANNEL", got)

    def test_parv_and_kahani_have_their_own_keys(self):
        """Owner (15 Dec): one channel per kind of video — Rashifal, Parv, Kahani, songs, Sach Samjho."""
        env = {"GEMINI_API_KEY": "common", "GEMINI_API_KEY_SANATAN": "rashifal-person",
               "GEMINI_API_KEY_PARV": "parv-person", "KAGGLE_USERNAME_KAHANI": "kahani1", "GEMINI_API_KEY_KAHANI": ""}
        got = self.run_script("PARV", env)
        self.assertEqual(got["GEMINI_API_KEY"], "parv-person")
        self.assertFalse([k for k in got if k.endswith(("_SANATAN", "_PARV", "_KAHANI", "_MUSIC"))])
        got = self.run_script("KAHANI", env)
        self.assertEqual((got["GEMINI_API_KEY"], got["KAGGLE_USERNAME_CHANNEL"]), ("common", "kahani1"))   # never another channel's
        root = Path(__file__).resolve().parent.parent / ".github/workflows"
        for name, own in (("festival-videos.yml", "PARV"), ("kahani-episode.yml", "KAHANI"), ("kahani-auto.yml", "KAHANI")):
            text = (root / name).read_text()
            self.assertNotIn("_SANATAN", text, name)
            self.assertIn(f"_{own}", text, name)

    def test_keys_follow_whose_channel_the_video_goes_on(self):
        # owner (19 Dec): the owner and the owner's wife run "Bhajan Aur Bhagya" together: Rashifal, Katha and the
        # songs all go there, on her keys (_SANATAN) first and the owner's common keys after
        root = Path(__file__).resolve().parent.parent / ".github/workflows"
        music = (root / "music-studio.yml").read_text()
        self.assertIn("GEMINI_API_KEY_SANATAN ||", music); self.assertNotIn("_MUSIC", music)
        self.assertIn("KAGGLE_USERNAME_CHANNEL: ${{ secrets.KAGGLE_USERNAME_SANATAN }}", music)
        studio = (root / "independent-studios.yml").read_text()
        self.assertNotIn("CHANNEL_KEYS=COMMON", studio)                                          # the day-early pictures too
        katha = (root / "daily-katha.yml").read_text()
        self.assertIn("GEMINI_API_KEY_SANATAN ||", katha)
        for text in (music, katha, studio):
            self.assertIn("secrets.YT_TOKEN_OWNER", text)
        got = self.run_script("SANATAN", {"GEMINI_API_KEY": "owner", "GEMINI_API_KEY_SANATAN": "wife",
                                          "KAGGLE_USERNAME": "owner1", "KAGGLE_USERNAME_SANATAN": "wife1"})
        self.assertEqual((got["GEMINI_API_KEY"], got["GEMINI_API_KEY_3"]), ("wife", "owner"))
        self.assertEqual((got["KAGGLE_USERNAME_CHANNEL"], got["KAGGLE_USERNAME"]), ("wife1", "owner1"))


class KeyCheckGpuTest(unittest.TestCase):
    """check_keys.gpu_rows: the channel's own Kaggle / HF account first; a token of another username is caught."""

    def rows(self, env, out, hf=(200, {})):
        import check_keys
        run = SimpleNamespace(returncode=0, stdout=out, stderr="")
        with patch.dict(os.environ, env, clear=True), patch.object(subprocess, "run", return_value=run), \
                patch.object(check_keys, "call", return_value=hf):
            return check_keys.gpu_rows()

    def test_own_account_is_checked_and_named(self):
        rows = self.rows({"KAGGLE_USERNAME_CHANNEL": "maa", "KAGGLE_API_TOKEN_CHANNEL": "t", "HF_TOKEN_CHANNEL": "h"},
                         '{"username":"maa"}')
        self.assertEqual([(r[0], r[1]) for r in rows], [("Kaggle (अपना)", "✅"), ("Hugging Face (अपना)", "✅")])

    def test_a_token_of_another_username_is_wrong(self):
        rows = self.rows({"KAGGLE_USERNAME_CHANNEL": "maa", "KAGGLE_API_TOKEN_CHANNEL": "t"}, '{"username":"someone"}')
        self.assertEqual(rows[0][1], "❌")

    def test_common_account_when_the_channel_has_none(self):
        rows = self.rows({"KAGGLE_USERNAME": "me", "KAGGLE_API_TOKEN": "t", "HF_TOKEN": "h"}, "", hf=(401, {}))
        self.assertEqual([(r[0], r[1]) for r in rows], [("Kaggle (साझा)", "✅"), ("Hugging Face (साझा)", "❌")])


if __name__ == "__main__":
    unittest.main()
