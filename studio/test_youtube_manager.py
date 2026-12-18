import unittest
from unittest.mock import patch

import youtube_manager


class ChannelTests(unittest.TestCase):
    @patch("youtube_manager.api_request")
    def test_channel_summary_reads_authorized_channel(self, api):
        api.return_value = {"items": [{
            "id": "UC123",
            "snippet": {"title": "Bhajan Aur Bhagya", "customUrl": "@bhajanaurbhagyam"},
            "statistics": {"subscriberCount": "26", "viewCount": "5874", "videoCount": "23"},
            "contentDetails": {"relatedPlaylists": {"uploads": "UU123"}},
        }]}
        result = youtube_manager.channel_summary("token")
        self.assertEqual(result["channel_id"], "UC123")
        self.assertEqual(result["uploads_playlist"], "UU123")
        self.assertEqual(result["videos"], "23")

    @patch("youtube_manager.api_request")
    def test_update_preserves_existing_snippet_and_status(self, api):
        api.side_effect = [
            {"items": [{"id": "vid1", "snippet": {
                "title": "Old", "description": "Keep me", "categoryId": "22",
                "tags": ["old"], "defaultLanguage": "hi"
            }, "status": {"privacyStatus": "private", "license": "youtube"}}]},
            {"id": "vid1", "snippet": {"title": "New"}}
        ]
        youtube_manager.update_video("token", "vid1", title="New", tags=["new"])
        sent = api.call_args.kwargs["body"]
        self.assertEqual(sent["snippet"]["description"], "Keep me")
        self.assertEqual(sent["snippet"]["title"], "New")
        self.assertEqual(sent["status"]["license"], "youtube")

    def test_rejects_invalid_privacy_before_update(self):
        with patch("youtube_manager.api_request") as api:
            with self.assertRaises(ValueError):
                youtube_manager.update_video("token", "vid1", privacy="friends")
            api.assert_not_called()

    @patch("youtube_manager.api_request")
    def test_schedule_requires_private_video(self, api):
        api.return_value = {"items": [{"id": "vid1", "snippet": {"title": "x"},
                                       "status": {"privacyStatus": "public"}}]}
        with self.assertRaisesRegex(ValueError, "Private"):
            youtube_manager.update_video("token", "vid1", publish_at="2026-12-20T10:00:00Z")


if __name__ == "__main__":
    unittest.main()
