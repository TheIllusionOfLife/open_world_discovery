import unittest
import lever_stories as d


class TestStudy(unittest.TestCase):
    def test_witnesses(self):
        for k, t in d.RULES.items():
            self.assertEqual(d.properties(t), [k[0] == "Q"] * 6)

    def test_different(self):
        for i in range(6):
            self.assertNotEqual(d.story(i, "E"), d.story(i, "Q"))
            self.assertEqual(
                d.story(i, "E").split(":")[0], d.story(i, "Q").split(":")[0]
            )

    def test_words(self):
        self.assertEqual(d.overlap("majority of three votes"), "Q")
        self.assertEqual(d.overlap("unrelated"), None)
