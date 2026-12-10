import json
import unittest
from pathlib import Path
from hf_space import FIELDS, build_kwargs, first_audio, status_text

API = json.loads((Path(__file__).resolve().parent / "hf_space_api.json").read_text(encoding="utf8"))


class HfSpaceTests(unittest.TestCase):
    def test_reviewed_lyrics_fast_request(self):
        k = build_kwargs(API, "bhakti", "[Chorus]\nजय हनुमान", 60)
        self.assertEqual(len(k), len(API))
        self.assertEqual(k[FIELDS["lyrics"]], "[Chorus]\nजय हनुमान")
        self.assertEqual(k[FIELDS["language"]], "hi")
        self.assertEqual(k[FIELDS["duration"]], 60)
        self.assertEqual(k[FIELDS["batch"]], 1)
        self.assertIs(k[FIELDS["thinking"]], False)
        self.assertEqual(k[FIELDS["mode"]], "custom")
        self.assertEqual(k["param_18"], "")          # empty audio codes, not None
        self.assertEqual(k["selected_model"], "acestep-v15-xl-turbo")  # Space default kept

    def test_api_change_is_detected(self):
        with self.assertRaises(RuntimeError):
            build_kwargs([p for p in API if p["parameter_name"] != "param_5"], "bhakti", "x", 60)

    def test_invalid_input(self):
        for args in (("rock", "x", 60), ("bhakti", " ", 60), ("bhakti", "x", 300)):
            with self.assertRaises(ValueError):
                build_kwargs(API, *args)

    def test_first_audio(self):
        import tempfile
        with tempfile.NamedTemporaryFile(suffix=".mp3") as f:
            self.assertEqual(first_audio([None, {"value": f.name}]), Path(f.name))
            self.assertEqual(first_audio((f.name, None)), Path(f.name))
            self.assertEqual(first_audio([{"__type__": "update", "value": {"path": f.name}}]), Path(f.name))
            # audio in an earlier update, final update carries only status text
            self.assertEqual(first_audio([f.name], [None, "done"]), Path(f.name))
        with self.assertRaises(RuntimeError):
            first_audio([None, "/no/such/file.mp3"])

    def test_status_text(self):
        result = [None] * 9 + ["details\nline", "Generated 1 song"]
        self.assertEqual(status_text(result), "details line | Generated 1 song")


if __name__ == "__main__":
    unittest.main()
