import unittest

from daily_katha import choose
from katha_catalog import CATALOG, specification


def release(number, complete=True):
    spec = specification("ram", number)
    assets = [
        {"name": name, "state": "uploaded", "size": 10}
        for name in ("episode.json", "long.mp4", "thumbnail.jpg", "youtube.txt", "script.json", "quality.json")
    ] if complete else []
    return {"tag_name": spec["tag"], "draft": False, "body": "", "assets": assets}


class KathaSelectionTests(unittest.TestCase):
    def test_fills_first_gap_before_later_published_episodes(self):
        # Existing releases 1, 2, 5–10 must not prevent repairing missing parts 3 and 4.
        items = [release(n) for n in (1, 2, 5, 6, 7, 8, 9, 10)]
        selected = choose("ram", items, "2026-12-18")
        self.assertEqual(selected["number"], 3)
        self.assertEqual(selected["tag"], "sanatan-katha-ram-0003")

    def test_published_episode_with_missing_assets_stops_for_repair(self):
        items = [release(1), release(2, complete=False), release(5)]
        with self.assertRaisesRegex(ValueError, "lacks required assets"):
            choose("ram", items, "2026-12-18")

    def test_all_completed_episodes_returns_none(self):
        items = [release(n) for n in range(1, len(CATALOG["ram"]["episodes"]) + 1)]
        self.assertIsNone(choose("ram", items, "2026-12-18"))


if __name__ == "__main__":
    unittest.main()
