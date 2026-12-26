import unittest
import assay_elimination as m


class Eliminate(unittest.TestCase):
    def test_source_split(self):
        s = m.load()
        self.assertEqual(len(s), 12)
        for years in s.values():
            self.assertGreaterEqual(len(years[2]), 120)
            self.assertEqual(set(years), set(range(4)))
            self.assertTrue(all(0 <= v <= 255 for rows in years.values() for v in rows))

    def test_goal_blind(self):
        r = [41, 65, 8, 96] * 3
        self.assertEqual(
            m.scores(r, [0, 1, 3]), m.scores([x ^ 4 for x in r], [0, 1, 3])
        )
        self.assertEqual(m.scores([1 + 16], [0]), [1, 0, 0, 0])

    def test_paired_training(self):
        orders = [(1, 0, 3, 2)] * 12
        solo = m.schedule(orders)
        for tip in [(0, True), (1, False)]:
            guided = m.schedule(orders, *tip)
            self.assertEqual(guided[1::2], solo[1::2])
            self.assertEqual(guided[::2], [0] * 6)
        self.assertEqual(m.choose([0, 0, 1], [False, False, True]), 1)
