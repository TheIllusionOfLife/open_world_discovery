import unittest
import forge_omit as d


class TestStudy(unittest.TestCase):
    def test_rank(self):
        self.assertEqual(d.discord("D*C", 0), 0)
        self.assertEqual(d.discord("?", 0), 1)
        self.assertGreater(d.discord("D+C", 0), 0)

    def test_note(self):
        self.assertIn("D and C", d.prompt(0, True, False))
        self.assertNotIn("lost", d.prompt(4, True, False))
        self.assertIn("lost", d.prompt(4, True, True))
