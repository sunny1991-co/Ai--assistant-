import unittest

import yt_title


class TitleGuard(unittest.TestCase):
    # the weak titles from the 19 Dec channel review (11–41 views)
    def test_date_only_title_takes_the_hook_from_the_description(self):
        self.assertIn("सिर्फ़ तारीख़/पंचांग", yt_title.problems("November 25, 2026"))
        fixed = yt_title.fix("November 25, 2026", "गैस सिलेंडर के नीचे छेद क्यों होता है? आइए समझें।")
        self.assertTrue(fixed.startswith("गैस सिलेंडर के नीचे छेद क्यों होता है?"))

    def test_nothing_but_a_date_or_tags_is_refused(self):
        with self.assertRaises(ValueError):
            yt_title.fix("November 25, 2026")
        with self.assertRaises(ValueError):
            yt_title.fix("#shorts #rashifal")

    def test_panchang_first_title_puts_the_hook_first(self):
        t = "16 दिसंबर 2026, बुधवार — शुक्ल पक्ष एकादशी | किस राशि पर ख़ास कृपा?"
        self.assertIn("तारीख़/पंचांग से शुरू", yt_title.problems(t))
        self.assertTrue(yt_title.fix(t).startswith("किस राशि पर ख़ास कृपा? | 16 दिसंबर"))

    def test_hashtag_title_becomes_words(self):
        self.assertIn("hashtag से शुरू", yt_title.problems("#aaj ka rashifal #shorts"))
        self.assertEqual(yt_title.fix("#aaj ka rashifal #shorts"), "aaj ka rashifal #Shorts")

    def test_good_title_is_kept(self):
        t = "किस राशि पर ख़ास कृपा? | आज का राशिफल 20 दिसंबर 2026 | अश्विनी नक्षत्र #Shorts"
        self.assertEqual(yt_title.problems(t), [])
        self.assertEqual(yt_title.fix(t), t)

    def test_long_title_drops_tail_parts(self):
        t = "गैस सिलेंडर के नीचे गोल छेद क्यों होता है? | सुरक्षा का रहस्य | LPG के नियम | 20 दिसंबर 2026"
        fixed = yt_title.fix(t)
        self.assertLessEqual(len(fixed), yt_title.MAX_LEN)
        self.assertTrue(fixed.startswith("गैस सिलेंडर के नीचे गोल छेद क्यों होता है?"))


    def test_series_number_or_pronoun_first_is_flagged(self):
        self.assertIn("सीरीज़ नंबर पहले, हुक नहीं", yt_title.problems("श्रीराम कथा भाग 004 — बालकाण्ड: सती का संदेह"))
        self.assertEqual(yt_title.problems("सती ने क्यों छोड़ा शिव का साथ? | श्रीराम कथा भाग 4"), [])
        self.assertIn("चीज़ का नाम नहीं, सर्वनाम से शुरू", yt_title.problems("वह गोल छेद किसलिए बना है?"))


if __name__ == "__main__":
    unittest.main()
