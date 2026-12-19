import unittest
import frontier_swap as m


class Tests(unittest.TestCase):
    def test_pair(self):
        for i in range(6):
            r = m.source()[i]
            self.assertEqual(
                m.request(i, True).split("A scientist asks:")[1],
                m.request(i, False).split("A scientist asks:")[1],
            )
            self.assertIn(m.CODES[r["solo"]["live"]], m.request(i, True))

    def test_difference(self):
        self.assertEqual(
            m.difference(
                dict(old_live=0.5, old_replay=0.25, new_live=0.75, new_replay=0.25)
            ),
            0.25,
        )
