import unittest
import frontier_dialogue as m


class Tests(unittest.TestCase):
    def test_vote(self):
        self.assertEqual(m.vote([1, 0, 2]), 1)
        self.assertEqual(m.vote([2, 0, 0]), 0)

    def test_pair(self):
        for i in range(6):
            self.assertNotEqual(m.partner(i, False), m.partner(i, True))
            self.assertNotEqual(i, m.partner(i, True))
        self.assertEqual(sorted(m.partner(i, True) for i in range(6)), list(range(6)))

    def test_score(self):
        a = m.panel("test", 0, 0)
        self.assertGreaterEqual(a, m.panel("test", 0, 2))
