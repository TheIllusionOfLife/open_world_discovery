import unittest
import forge_room as d


class TestStudy(unittest.TestCase):
    def test_edits(self):
        self.assertEqual(len(d.edits("C*2")), 14)
        self.assertIn("C*7", d.edits("C*2"))
        self.assertNotIn("C*2", d.edits("C*2"))

    def test_keep(self):
        self.assertEqual(d.winner([], 4), 4)
        self.assertEqual(d.winner([(3, 1), (1, 2)], 4), 2)
