"""Kahani auto topic: a new idea from the search reply, never one already made."""
import json
import unittest

import kahani_topic


class KahaniTopicTest(unittest.TestCase):
    def reply(self, *ideas):
        return "यह रहा:\n" + json.dumps({"ideas": [{"idea": i, "why": "खोज में ऊपर"} for i in ideas]}, ensure_ascii=False)

    def test_skips_made_and_takes_the_next_new_idea(self):
        made = ["गरीब भक्त और भगवान", "भक्त प्रह्लाद की अटूट श्रद्धा"]
        idea, why = kahani_topic.pick(self.reply("भगवान और गरीब भक्त की कथा", "धन्ना जाट और ठाकुर जी की रोटी"), made)
        self.assertEqual(idea, "धन्ना जाट और ठाकुर जी की रोटी"); self.assertTrue(why)

    def test_rejects_too_short_or_non_hindi(self):
        self.assertEqual(kahani_topic.pick(self.reply("शिव", "Story of Dhruv"), [])[0], None)

    def test_similar(self):
        self.assertTrue(kahani_topic.similar("गरीब भक्त और भगवान", "भगवान और गरीब भक्त"))
        self.assertFalse(kahani_topic.similar("ध्रुव की तपस्या", "सुदामा और कृष्ण की मित्रता"))

    def test_prompt_lists_made_titles_and_rules(self):
        p = kahani_topic.prompt(["सुदामा की मित्रता"])
        self.assertIn("सुदामा की मित्रता", p); self.assertIn("Google Search", p); self.assertIn("TV सीरियल", p)

    def test_main_with_a_fake_search(self):
        kahani_topic.made_titles = lambda: ["सुदामा की मित्रता"]
        self.assertEqual(kahani_topic.main(ask=lambda p: self.reply("मार्गशीर्ष में गीता जयंती की कथा")),
                         "मार्गशीर्ष में गीता जयंती की कथा")

    def test_gemini_quota_out_falls_back_to_cloudflare(self):
        import os
        from unittest.mock import patch
        import writer
        kahani_topic.made_titles = lambda: []
        env = {"GEMINI_API_KEY": "g", "CF_ACCOUNT_ID": "a", "CF_API_TOKEN": "t"}
        with patch.dict(os.environ, env, clear=True), \
                patch.object(writer, "gemini", side_effect=RuntimeError("Gemini nahi chala: error 429")), \
                patch.object(writer, "cloudflare", return_value=(self.reply("धन्ना जाट और ठाकुर जी की रोटी"), "m")) as cf:
            self.assertEqual(kahani_topic.main(), "धन्ना जाट और ठाकुर जी की रोटी")
        cf.assert_called_once()


if __name__ == "__main__":
    unittest.main()
