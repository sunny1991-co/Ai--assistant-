import unittest
from unittest.mock import patch
from ace_client import AceClient, PRESETS, build_request, build_auto_request

class ComposerTests(unittest.TestCase):
    def test_presets(self):
        for genre in PRESETS:
            params = build_request(genre, "मेरा गीत", 60)
            self.assertEqual(params["lyrics"], "मेरा गीत")
            self.assertIn("native pronunciation", params["caption"])
            self.assertEqual(params["audio_format"], "mp3")
            self.assertFalse(params["thinking"])  # reviewed lyrics: fast, no LLM

    def test_automatic_lyrics(self):
        for genre in PRESETS:
            p = build_auto_request(genre, "घर की याद", 60)
            self.assertTrue(p["sample_mode"])
            self.assertTrue(p["thinking"])
            self.assertNotIn("lyrics", p)
            self.assertIn("घर की याद", p["sample_query"])
            self.assertEqual(p["vocal_language"], "pa" if genre == "punjabi" else "hi")
        with self.assertRaises(ValueError):
            build_auto_request("bhakti", "", 60)

    def test_invalid(self):
        for args in [("unknown", "song", 60), ("bhakti", "", 60), ("bhakti", "song", 601)]:
            with self.assertRaises(ValueError):
                build_request(*args)

    def test_task(self):
        client = AceClient("http://localhost:8001")
        with patch.object(client, "request", side_effect=[
            {"task_id": "test"}, [{"status": 1, "result": '[{"file": "/v1/audio?path=sample.mp3"}]'}]
        ]), patch.object(client, "download", return_value="song.mp3") as download:
            self.assertEqual(client.compose(build_request("bhakti", "गीत", 60), "song.mp3"), "song.mp3")
            download.assert_called_once_with("/v1/audio?path=sample.mp3", "song.mp3")

    def test_metadata_is_from_requested_task(self):
        client = AceClient("http://localhost:8001")
        result = [{"file": "/v1/audio?path=sample.mp3", "lyrics": "नया गीत", "seed_value": "42", "metas": {"duration": 60}}]
        import json
        rows = [{"task_id": "other", "status": 2}, {"task_id": "mine", "status": 1, "result": json.dumps(result)}]
        with patch.object(client, "request", side_effect=[{"task_id": "mine"}, rows]), patch.object(client, "download", return_value="song.mp3"):
            self.assertEqual(client.compose({}, "song.mp3"), "song.mp3")
        self.assertEqual(client.last_song["lyrics"], "नया गीत")
        self.assertEqual(client.last_song["seed_value"], "42")

    def test_failure(self):
        client = AceClient("http://localhost:8001")
        with patch.object(client, "request", side_effect=[{"task_id": "test"}, [{"status": 2}]]):
            with self.assertRaises(RuntimeError):
                client.compose({}, "song.mp3")

    def test_foreign_download(self):
        with self.assertRaises(ValueError):
            AceClient("http://localhost:8001").download("https://example.org/v1/audio", "song.mp3")

if __name__ == "__main__":
    unittest.main()
