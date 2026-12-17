import unittest

import youtube_upload


class MetadataTests(unittest.TestCase):
    def test_rashifal_metadata_uses_title_after_series_name(self):
        raw = """भक्ति और भाग्य
दैनिक राशिफल: 18 दिसंबर 2026

आज का राशिफल और उपयोगी सलाह।
#राशिफल

टैग: राशिफल, आज का राशिफल
अपलोड करते समय: AI disclosure
"""
        title, description, tags = youtube_upload.parse_metadata(raw)
        self.assertEqual(title, "दैनिक राशिफल: 18 दिसंबर 2026")
        self.assertIn("आज का राशिफल", description)
        self.assertEqual(tags, ["राशिफल", "आज का राशिफल"])

    def test_music_metadata_uses_first_line_as_title(self):
        raw = "भोले की महिमा | नया भजन | शिव\n\n[Chorus]\nहर हर महादेव\n\nAI से बनाया गया।\n"
        title, description, tags = youtube_upload.parse_metadata(raw)
        self.assertEqual(title, "भोले की महिमा | नया भजन | शिव")
        self.assertIn("[Chorus]", description)
        self.assertIn("\n", description)
        self.assertNotIn("\\\\n", description)
        self.assertEqual(tags, [])

    def test_katha_long_video_block_extracts_episode_title_and_description(self):
        raw = """===== long.mp4 (thumbnail.jpg) =====
भक्ति और भाग्य
रामचरितमानस: सुंदरकांड — भाग 001

हनुमान जी की भक्ति और सुंदरकांड का पाठ।
#रामकथा

टैग: राम कथा, सुंदरकांड
अपलोड करते समय: AI disclosure
"""
        title, description, tags = youtube_upload.parse_metadata(raw)
        self.assertEqual(title, "रामचरितमानस: सुंदरकांड — भाग 001")
        self.assertIn("हनुमान जी की भक्ति", description)
        self.assertEqual(tags, ["राम कथा", "सुंदरकांड"])

    def test_unexpected_metadata_is_rejected(self):
        with self.assertRaises(ValueError):
            youtube_upload.parse_metadata("खाली विवरण")


class PrivacyTests(unittest.TestCase):
    def test_public_video_is_uploaded_private_first(self):
        self.assertEqual(youtube_upload.initial_privacy("public"), "private")

    def test_unlisted_stays_unlisted(self):
        self.assertEqual(youtube_upload.initial_privacy("unlisted"), "unlisted")

    def test_private_stays_private(self):
        self.assertEqual(youtube_upload.initial_privacy("private"), "private")

    def test_invalid_privacy_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "privacy"):
            youtube_upload.initial_privacy("friends")


if __name__ == "__main__":
    unittest.main()
