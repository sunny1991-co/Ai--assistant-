import io, json, unittest, urllib.error
import stock


def opener_for(payload=None, error=None):
    def opener(url, timeout=30):
        if error:
            raise error
        assert "key=SECRETKEY" in url
        return io.BytesIO(json.dumps(payload).encode())
    return opener


class StockTest(unittest.TestCase):
    def test_videos_pick_the_best_file(self):
        hit = {"pageURL": "https://pixabay.com/videos/x", "duration": 12,
               "videos": {"large": {"url": "", "width": 0}, "medium": {"url": "https://cdn/m.mp4", "width": 1280, "height": 720}}}
        self.assertEqual(stock.videos("sky", "SECRETKEY", opener=opener_for({"hits": [hit]})),
                         [("https://pixabay.com/videos/x", "https://cdn/m.mp4", 1280, 720, 12)])

    def test_check_never_prints_the_key(self):
        ok = stock.check("SECRETKEY", opener=opener_for({"hits": []}))
        bad = stock.check("SECRETKEY", opener=opener_for(error=urllib.error.HTTPError("u", 400, "bad", {}, None)))
        self.assertIn("ठीक", ok)
        self.assertIn("400", bad)
        self.assertEqual(stock.check(""), "PIXABAY_API_KEY: खाली")
        for line in (ok, bad):
            self.assertNotIn("SECRETKEY", line)


if __name__ == "__main__":
    unittest.main()
