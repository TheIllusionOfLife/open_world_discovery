import unittest
import retest_rotate as d


class TestStudy(unittest.TestCase):
    def test_unseen(self):
        logs = [d.clue(r, h) for r, h in d.PANEL]
        self.assertEqual(len(set(logs)), 8)
        self.assertFalse(set(logs) & {d.clue(r, h) for r, h in d.CASES})

    def test_pair(self):
        for j in range(8):
            self.assertNotEqual(d.target(0, j), d.target(1, j))

    def test_majority(self):
        self.assertEqual(d.major(["1000", "1101", "0100"]), "1100")
        self.assertIsNone(d.major([None, "0010", "0110"]))

    def test_projection(self):
        self.assertEqual(
            d.measure([[d.target(i, j) for j in range(8)] for i in range(2)])["exact"],
            16,
        )
