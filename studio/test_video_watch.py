import json
import tempfile
import unittest
from pathlib import Path

import video_watch as vw
vw.GAP = 0
import writer


class VideoWatch(unittest.TestCase):
    def test_youtube_url_goes_as_file_data_and_json_comes_back(self):
        sent = []

        def post(url, body, headers, timeout=0):
            sent.append((url, body))
            return {"candidates": [{"content": {"parts": [{"text": '```json\n{"hook_words": "क्या आप जानते हैं", "cut_every_seconds": 2}\n```'}]}}]}
        note = vw.ask(vw.youtube_part("abc123"), ["K1"], models=vw.MODELS, post=post)
        self.assertEqual(note["hook_words"], "क्या आप जानते हैं")
        part = sent[0][1]["contents"][0]["parts"][0]
        self.assertEqual(part["file_data"]["file_uri"], "https://www.youtube.com/watch?v=abc123")
        self.assertIn("gemini-flash-latest:generateContent?key=K1", sent[0][0])

    def test_quota_moves_to_backup_key_and_missing_model_to_next(self):
        calls = []

        def post(url, body, headers, timeout=0):
            calls.append(url.split("models/")[1])
            if "key=K1" in url:
                raise writer.ApiError("RESOURCE_EXHAUSTED", 429)
            if "m-old" in url:
                raise writer.ApiError("not found", 404)
            if "m-busy" in url:
                raise writer.ApiError("high demand", 503)
            return {"candidates": [{"content": {"parts": [{"text": '{"hook_type": "सवाल"}'}]}}]}
        note = vw.ask({"x": 1}, ["K1", "K2"], models=["m-old", "m-busy", "m-ok"], post=post, pause=0)
        self.assertEqual(note["model"], "m-ok")
        self.assertEqual(calls, ["m-old:generateContent?key=K1", "m-old:generateContent?key=K1",   # per-minute: wait, try again
                                 "m-old:generateContent?key=K2",
                                 "m-busy:generateContent?key=K2", "m-busy:generateContent?key=K2",   # busy: one more try
                                 "m-ok:generateContent?key=K2"])

    def test_budget_cap_and_turns_across_kinds(self):
        top = lambda n, sec=50: {"top": [dict(id=f"{n}{i}", title="t", seconds=sec) for i in range(5)]}
        market = {"राशिफल": top("r"), "कथा": top("k"), "भजन": top("b", sec=900), "सच": top("s")}
        picked = vw.pick_theirs(market)
        self.assertEqual([(k, v["id"]) for k, v in picked],    # only the one top video per kind (owner: fewer videos)
                         [("राशिफल", "r0"), ("कथा", "k0"), ("सच", "s0")])   # bhajan winners are 15 min: skipped
        market["भजन"] = top("b")
        self.assertEqual(len(vw.pick_theirs(market)), 4)
        self.assertEqual(len(vw.pick_theirs(market, per_kind=3)), vw.MAX_THEIRS)

    def test_run_writes_report_and_keeps_going_after_a_failure(self):
        with tempfile.TemporaryDirectory() as d:
            review = Path(d, "review")
            review.mkdir()
            market = {"सच": {"top": [dict(id="good", title="गैस सिलेंडर", seconds=90, channel="c", views_per_day=5000)]},
                      "कथा": {"top": [dict(id="bad", title="x", seconds=60)]}}
            (review / "review.json").write_text(json.dumps(dict(market=market), ensure_ascii=False), encoding="utf-8")
            (review / "review.md").write_text("# रिव्यू\n", encoding="utf-8")
            pk = Path(d, "pk", "khoj-1")
            pk.mkdir(parents=True)
            (pk / "short.mp4").write_bytes(b"0")
            (pk / "youtube.txt").write_text("TITLE: गैस का सच\nDESCRIPTION:\nd\n", encoding="utf-8")

            def watch(part):
                if part["file_data"]["file_uri"].endswith("bad"):
                    raise RuntimeError("private")
                return dict(hook_words="गैस सिलेंडर में छेद क्यों?", cut_every_seconds=2)
            import unittest.mock as mock
            with mock.patch.object(vw, "gaps", return_value={"fix": ["पहली लाइन सवाल से शुरू करें"]}):
                out = vw.run(review, Path(d, "pk"), key_list=["K"], watch=watch,
                             upload_ours=lambda v: dict(hook_words="नमस्ते दोस्तों"), length_of=lambda v: 120)
            self.assertIn("error", out["कथा"]["theirs"][0])
            self.assertNotIn("error", out["सच"]["theirs"][0])
            self.assertEqual(out["सच"]["ours"][0]["hook_words"], "नमस्ते दोस्तों")
            md = (review / "review.md").read_text(encoding="utf-8")
            self.assertIn("उनकी वीडियो अंदर से", md)
            self.assertIn("पहली लाइन सवाल से शुरू करें", md)
            self.assertIn("देख नहीं पाए", md)

    def test_no_key_no_calls(self):
        self.assertEqual(vw.run("/nonexistent", None, key_list=[]), {})


class ThreeKeysTest(unittest.TestCase):
    def test_all_three_owner_keys_in_order_without_repeats(self):
        from unittest.mock import patch
        with patch.dict("os.environ", {"GEMINI_API_KEY": "a", "GEMINI_API_KEY_2": "b", "GEMINI_API_KEY_3": "c"}, clear=True):
            self.assertEqual(vw.keys(), ["a", "b", "c"])
        with patch.dict("os.environ", {"GEMINI_API_KEY": "a", "GEMINI_API_KEY_3": "a"}, clear=True):
            self.assertEqual(vw.keys(), ["a"])


class AllOwnerKeysTest(unittest.TestCase):
    def test_owner_keys_in_order_family_never(self):
        from unittest.mock import patch
        env = {"GEMINI_API_KEY": "a", "GEMINI_API_KEY_2": "a", "GEMINI_API_KEY_PARV": "p", "GEMINI_API_KEY_QUIZ": "q",
               "GEMINI_API_KEY_KAHANI": "k", "GEMINI_API_KEY_SANATAN": "wife", "GEMINI_API_KEY_KHOJ": "mother"}
        with patch.dict("os.environ", env, clear=True):
            self.assertEqual(vw.keys(), ["a", "p", "k", "q"])

    def test_channel_person_keys_first_then_common(self):
        from unittest.mock import patch
        env = {"GEMINI_API_KEY": "a", "GEMINI_API_KEY_QUIZ": "q", "GEMINI_API_KEY_SANATAN": "wife", "GEMINI_API_KEY_KHOJ": "mother"}
        with patch.dict("os.environ", env, clear=True):
            self.assertEqual(vw.keys("sanatan"), ["wife", "a", "q"])
            self.assertEqual(vw.keys("khoj"), ["mother", "a", "q"])
            self.assertEqual(vw.keys(), ["a", "q"])

    def test_key_report_never_prints_a_key(self):
        import gemini_keys
        secret = "AIzaFAKE-1234567890-SECRET"
        lines = gemini_keys.report({"GEMINI_API_KEY": secret, "GEMINI_API_KEY_PARV": secret, "GEMINI_API_KEY_2": "other"},
                                   check=lambda k: "ठीक")
        text = "\n".join(lines)
        self.assertNotIn(secret, text)
        self.assertNotIn("FAKE", text)
        self.assertIn("GEMINI_API_KEY_PARV: भरी — वही key जो GEMINI_API_KEY", text)
        self.assertIn("GEMINI_API_KEY_3: खाली", text)
        self.assertIn("अलग-अलग keys: 2", text)
        self.assertIn("GEMINI_API_KEY [owner]: भरी — ठीक", text)

    def test_limit_check_reads_429_and_never_prints_a_key(self):
        import io, urllib.error, gemini_keys
        secret = "AIzaFAKE-LIMIT-SECRET"
        def busy(req, timeout):
            raise urllib.error.HTTPError(req.full_url, 429, "Too Many", {}, io.BytesIO(b""))
        said = gemini_keys.limit_left(secret, opener=busy)
        self.assertIn("खत्म", said); self.assertNotIn("FAKE", said)
        ok = gemini_keys.limit_left(secret, opener=lambda req, timeout: io.BytesIO(b"{}"))
        self.assertEqual(ok, "आज की सीमा बाकी")


if __name__ == "__main__":
    unittest.main()
