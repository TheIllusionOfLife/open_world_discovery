import unittest
import default_origin as m


class Study(unittest.TestCase):
    def test_dev(self):
        self.assertEqual(len(m.common(m.load()[:5])), 112)

    def test_budget(self):
        times, peers, order = m.design(m.Random(2), 33, 3)
        self.assertEqual(len(set(times)), 22)
        self.assertEqual(sorted(peers), sorted([x for x in range(12) if x != 3] * 2))
        self.assertEqual(sorted(order), [1, 2, 3, 4])

    def test_control(self):
        self.assertEqual(m.pick(["0000000"], 5, [3, 2, 1, 4]), 3)
        self.assertEqual(m.pick(["0000110"], 5, [3, 2, 1, 4]), 4)
        rows = [["0000110"] + ["0100010"] * 11 for _ in range(22)]
        self.assertEqual(m.trial(rows, 0, 5, m.Random(6)), (4, 1, 1))

    def test_hidden(self):
        v = m.load()
        self.assertEqual(m.common(v[:13]), m.common(v[:13] + [object()]))
        self.assertEqual(len(m.common(v)), 315)

    def test_rule(self):
        self.assertIsNone(m.decision(0.049, 0.03, 0.003, 0.004))
        self.assertFalse(m.decision(0.1, 0.019, 0.01, 0.01))
        self.assertTrue(m.decision(0.1, 0.02, 0.002, 0.001))

    def test_replay(self):
        self.assertEqual(
            m.render(), (m.ROOT / "default_origin.json").read_text().strip()
        )
