import unittest
import two_bit_prior as m


class Study(unittest.TestCase):
    def test_dev(self):
        self.assertEqual(m.learn()["bits"], [1, 0])
        old = set(m.air.STARTS) | {h + 3 for h in m.air.STARTS}
        self.assertFalse(old & (set(m.HOURS) | {h + 3 for h in m.HOURS}))
        self.assertEqual(m.HOURS, (1, 7, 14, 19))

    def test_hidden(self):
        self.assertEqual(m.encode([[0, 1], [1, 0], [-1, 1]]), [0, 1])
        self.assertEqual(m.code_for(5, [1, 0]), 1)
        self.assertEqual(m.code_for(6, [1, 0]), 0)

    def test_budget(self):
        self.assertTrue(m.accept(0, 0.001, 0.001, 0.001, 48, [1, 1]))
        self.assertFalse(m.accept(0, 0.001, 0.001, 0.001, 47, [1, 1]))
        self.assertIsNone(m.accept(0, 0.001, 0.001, 0.001, 48, [1, 0]))

    def test_rule(self):
        self.assertTrue(m.accept(-0.0005, 0.0002, 0.0002, 0.0004, 50, [1, 1]))
        self.assertFalse(m.accept(-0.00051, 0.001, 0.001, 0.002, 50, [1, 1]))
        self.assertFalse(m.accept(0.001, 0.001, 0, 0.001, 50, [1, 1]))

    def test_control(self):
        x = dict(
            diff=True,
            k=6,
            local=1,
            peer=2,
            n=4,
            cluster={"ties": 2, "wins": 1},
            future=[5, 9, 10],
        )
        h = [(0, 0, 1, 0, 0, 0, 1)]
        c = m.resolve(x, h, [1, 0])
        self.assertEqual(c["score"]["compact"], 0.6)
        self.assertEqual(c["score"]["dynamic"], 0.8)
        self.assertEqual(c["score"]["swap"], 0.8)

    def test_replay(self):
        self.assertEqual(
            m.render(), (m.ROOT / "two_bit_prior.json").read_text().strip()
        )
