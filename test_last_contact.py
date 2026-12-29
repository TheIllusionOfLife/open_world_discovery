import unittest
import last_contact as m


class Study(unittest.TestCase):
    def test_dev(self):
        old = {0, 6, 13, 18, 1, 7, 14, 19}
        self.assertFalse(
            (old | {j + 3 for j in old}) & (set(m.HOURS) | {j + 3 for j in m.HOURS})
        )
        v = m.load()
        rows = m.period(v, 4, m.freeze(v, 4), [1, 0])["rows"]
        self.assertEqual(len(rows), 80)
        self.assertEqual(sum(x["old"] != x["now"] for x in rows), 6)
        self.assertAlmostEqual(
            sum(x["changed"]["refresh"] for x in rows) / 80, 0.0305, 4
        )

    def test_hidden(self):
        v = m.load()
        frozen = m.freeze(v, 13)
        self.assertEqual(m.freeze(v[:13], 13), frozen)
        self.assertEqual(len(frozen), 12)
        self.assertEqual(len(next(iter(frozen.values()))), 8)

    def test_budget(self):
        class Deny:
            def __len__(self):
                return 12

            def __getitem__(self, i):
                raise AssertionError("audit")

        self.assertEqual(m.verify(Deny(), 5, 2, 2, 1), [2] * 12)

    def test_rule(self):
        gains = dict(
            refresh=-0.002,
            local=0.001,
            runner=0.001,
            co=0.001,
            direct=0.0002,
            raw=0.0003,
        )
        self.assertTrue(m.accept(0.1, 0.03, gains))
        self.assertFalse(m.accept(0.2, 0.1, gains | {"raw": 0}))
        self.assertIsNone(m.accept(0.2, 0.029, gains))

    def test_control(self):
        day = [(0, 0, 1, 0, 0, 1, 1)] * 4 + [(0, 1, 0, 0, 0, 1, 1)] * 4
        self.assertEqual(m.verify(day, 5, 1, 2, 1), [2] * 8)
        self.assertEqual(m.verify(day, 5, 1, 2, 0), [1] * 8)

    def test_replay(self):
        self.assertEqual(m.render(), (m.ROOT / "last_contact.json").read_text().strip())

    def test_stale_does_not_depend_on_online_peer(self):
        data = m.load()
        for site in data[4]:
            train = data[4][site][0]
            audit = data[5][site][0]
            variants = [
                m.decisions(train, audit, 2, other, 5, 1)[1]["stale"]
                for other in range(1, 5)
            ]
            self.assertTrue(all(x == variants[0] for x in variants))

    def test_decision_evidence(self):
        stats = {
            "stale": {"accuracy": 0.5},
            "refresh": {"accuracy": 0.501},
            "co": {"accuracy": 0.6},
            "runner": {"accuracy": 0.36},
            "direct": {"accuracy": 0.48},
            "local": {"accuracy": 0.47},
            "raw": {"accuracy": 0.5},
        }
        result = m.comparisons(stats)
        self.assertTrue(result["refresh"]["met"])
        self.assertEqual(result["co"]["higher_accuracy"], "co")
        self.assertFalse(result["co"]["met"])
        self.assertFalse(result["raw"]["met"])
        self.assertEqual(result["raw"]["higher_accuracy"], "tie")
        self.assertTrue(result["runner"]["met"])
        self.assertEqual(result["runner"]["higher_accuracy"], "stale")
