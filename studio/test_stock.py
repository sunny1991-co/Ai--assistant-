import io, json, unittest, urllib.error
import stock


def url_of(req):
    return req if isinstance(req, str) else req.full_url


def opener_for(payload=None, error=None):
    def opener(req, timeout=30):
        url = url_of(req)
        if error:
            raise error
        assert "key=SECRETKEY" in url and req.get_header("User-agent", "").startswith("Mozilla/5.0")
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


class FreesoundTest(unittest.TestCase):
    def test_cc0_only_and_key_never_printed(self):
        def opener(req, timeout=30):
            assert 'Creative+Commons+0' in req.full_url and "token=FSKEY" in req.full_url
            return io.BytesIO(json.dumps({"results": [{"url": "https://freesound.org/s/1/", "duration": 2.5,
                                                       "previews": {"preview-hq-mp3": "https://cdn/1.mp3"}}]}).encode())
        self.assertEqual(stock.sounds("bell", "FSKEY", opener), [("https://freesound.org/s/1/", "https://cdn/1.mp3", 2.5)])
        self.assertIn("ठीक", stock.check_freesound("FSKEY", opener))
        def bad(req, timeout=30):
            raise urllib.error.HTTPError("u", 401, "no", {}, io.BytesIO(b'{"detail": "Invalid token FSKEY"}'))
        line = stock.check_freesound("FSKEY", bad)
        self.assertIn("401", line)
        self.assertNotIn("FSKEY", line)


class GroqTest(unittest.TestCase):
    def test_groq_check(self):
        def ok(req, timeout=30):
            assert req.get_header("Authorization") == "Bearer GQ"
            return io.BytesIO(b'{"data": [{"id": "a"}, {"id": "b"}]}')
        self.assertEqual(stock.check_groq("GQ", ok), "GROQ_API_KEY: भरी — ठीक (2 मॉडल: a, b)")
        def bad(req, timeout=30):
            raise urllib.error.HTTPError("u", 401, "no", {}, io.BytesIO(b"invalid key GQ"))
        self.assertNotIn("GQ ", stock.check_groq("GQ", bad) + " ")
        self.assertEqual(stock.check_groq(""), "GROQ_API_KEY: खाली")


class RateTest(unittest.TestCase):
    def test_429_waits_a_minute_once(self):
        calls, waits = [], []
        def opener(req, timeout=30):
            calls.append(url_of(req))
            if len(calls) == 1:
                raise urllib.error.HTTPError("u", 429, "too many", {}, None)
            return io.BytesIO(b'{"hits": []}')
        self.assertEqual(stock._get(stock.VIDEOS, {"q": "sky"}, "K", opener, sleep=waits.append), {"hits": []})
        self.assertEqual((len(calls), waits), (2, [61]))


class SecondKeyTest(unittest.TestCase):
    def test_second_key_only_when_the_first_is_refused(self):
        seen = []
        def opener(req, timeout=30):
            url = url_of(req)
            seen.append("key=A" in url)
            if "key=A" in url:
                raise urllib.error.HTTPError("u", 403, "no", {}, None)
            return io.BytesIO(b'{"hits": []}')
        self.assertEqual(stock._get(stock.VIDEOS, {"q": "sky"}, ["A", "B"], opener), {"hits": []})
        self.assertEqual(seen, [True, False])
        with self.assertRaises(urllib.error.HTTPError):
            stock._get(stock.VIDEOS, {"q": "sky"}, ["A"], opener)


class MatchTest(unittest.TestCase):
    def hits(self, by_query):
        def opener(req, timeout=30):
            import urllib.parse
            q = urllib.parse.parse_qs(urllib.parse.urlparse(url_of(req)).query)["q"][0]
            return io.BytesIO(json.dumps({"hits": by_query.get(q, [])}).encode())
        return opener

    def test_words_drop_framing(self):
        self.assertEqual(stock.words("Aerial view of the monolithic Kailasa Temple at Ellora, cinematic close-up"),
                         ["monolithic", "kailasa", "temple", "ellora"])

    def test_a_hit_must_share_a_word(self):
        hit = lambda tags, d=10: {"pageURL": "p", "duration": d, "tags": tags, "videos": {"medium": {"url": "u", "width": 1280, "height": 720}}}
        opener = self.hits({"monolithic kailasa temple ellora": [hit("car, road")],
                            "monolithic kailasa temple": [hit("temple, india", 2), hit("stone temple, india")]})
        self.assertEqual(stock.match("Aerial view of the monolithic Kailasa Temple at Ellora", "K", opener),
                         ("p", "u", 1280, 720, 10))          # the car is skipped, the 2 s clip too
        self.assertIsNone(stock.match("Aerial view of a red car", "K", self.hits({})))

    def test_clips_for_keeps_gpu_clips_and_writes_credits(self):
        import tempfile, os
        hit = {"pageURL": "https://pixabay.com/v/1", "duration": 9, "tags": "sky, clouds",
               "videos": {"medium": {"url": "https://cdn/1.mp4", "width": 1280, "height": 720}}}
        opener = self.hits({"blue sky clouds": [hit], "blue sky": [hit]})
        with tempfile.TemporaryDirectory() as t:
            fetch = lambda url, dst: open(dst, "wb").write(b"x" * 30_000)
            got = stock.clips_for([{"image": "blue sky with clouds"}, {"image": "anything"}], ["a.jpg", "b.jpg"],
                                  os.path.join(t, "stock"), have={"b.jpg": "gpu.mp4"}, key="K", opener=opener,
                                  fetch=fetch, log=lambda *a: None)
            self.assertEqual(got["b.jpg"], "gpu.mp4")
            self.assertTrue(got["a.jpg"].endswith("stock-01.mp4"))
            self.assertIn("pixabay.com/v/1", open(os.path.join(t, "stock", "credits.txt")).read())
            self.assertEqual(stock.clips_for([{"image": "x"}], ["a.jpg"], t, key=""), {})   # no key: nothing changes

    def test_render_lets_a_stock_clip_fill_its_picture(self):
        import os, render
        self.assertEqual(render.clip_share(os.path.join("w", "stock", "short", "stock-01.mp4")), 1.0)
        self.assertEqual(render.clip_share(os.path.join("w", "gpu", "khoji-1.mp4")), .6)


if __name__ == "__main__":
    unittest.main()
