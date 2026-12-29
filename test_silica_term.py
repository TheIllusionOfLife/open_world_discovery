import unittest
import silica_term as m


class Study(unittest.TestCase):
    def test_dev(self):
        rows = m.slices()
        self.assertEqual([len(v) for v in rows], [16, 20])
        self.assertFalse(set().union(*m.panels()) & set().union(*rows))
        self.assertEqual([sum(map(len, v.values())) for v in rows], [117, 154])
        for part in rows:
            for records in part.values():
                self.assertGreater(len(set(r[7] for r in records)), 1)

    def test_budget(self):
        S = m.S
        flat = [0, 0]
        # Reference weighting gives (2+6)/2 even with duplicated observations.
        a = ([0, 2 * S], [flat, flat], None, [0, 1])
        b = ([50 * S, 56 * S] * 4, [flat * 4, flat * 4], None, [0, 1] * 4)
        self.assertEqual(m.learn([a, b], False), 4)

    def test_control(self):
        S = m.S
        pair = ([0, 4 * S], [[0, S], [0, 2 * S]], None, [0, 1])
        self.assertEqual(m.learn([pair], False), 2.5)
        self.assertAlmostEqual(m.learn([pair], True), 7 / 5)
        self.assertEqual(m.correct([S, 2 * S], [0, 1], 0.5), [S, 2500000])

    def test_hidden(self):
        keys = [(210, 0, 50, 120, 2, 900, 800, 33), (207, 0, 47, 120, 2, 900, 800, 36)]
        first = m.design(keys)
        self.assertEqual(first[2], [33 / 120, 36 / 120])
        self.assertEqual(
            first[1], m.forecasts([(243, 0, x[2], *x[3:7], 28) for x in keys])[:2]
        )

    def test_rule(self):
        row = {"raw": 0.25, "cement": 0.10, "scale": 0.10}
        self.assertTrue(m.pass_all([[row, row], [row, row]]))
        self.assertFalse(
            m.pass_all([[row, row], [dict(row, cement=0), dict(row, cement=1)]])
        )

    def test_replay(self):
        self.assertEqual(m.render(), (m.ROOT / "silica_term.json").read_text().strip())
