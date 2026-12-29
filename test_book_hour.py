import unittest
import book_hour as m


class Study(unittest.TestCase):
    def test_dev(self):
        rows = m.panel(m.daily()[:8])
        self.assertEqual([r["slot"] for r in rows if r["paid"]], [0, 19])
        self.assertEqual([sum(r["disputes"]) for r in rows], [0, 48, 0, 66])
        self.assertEqual([sum(x > 0 for x in r["votes"]) for r in rows], [0, 10, 0, 4])
        self.assertEqual(
            sum(r["scores"]["book"] - r["scores"]["uniform"] for r in rows), -269
        )

    def test_hidden(self):
        d = m.daily()[:8]

        def flip(row):
            return {
                k: v ^ ((1 << 138) - 1) if k in m.r.HELD else v for k, v in row.items()
            }

        original = m.panel(d)
        for x, y, z in zip(
            original,
            m.panel([*d[:7], flip(d[7])]),
            m.panel([*d[:6], flip(d[6]), d[7]]),
            strict=True,
        ):
            self.assertEqual(x["take"], y["take"])
            self.assertEqual(x["slot"], z["slot"])
            self.assertEqual(x["pair"], z["pair"])

    def test_rule(self):
        self.assertTrue(m.accept(10, 200, 1016))
        self.assertFalse(m.accept(10, 201, 1016))
        self.assertFalse(m.accept(10, 200, 1015))
        self.assertFalse(m.accept(0, 0, 5000))

    def test_control(self):
        self.assertEqual(m.slots(63 << 132), [6] + [0] * 22)
        self.assertEqual(m.slots(3), [0] * 22 + [2])
        g = {name: 0 for name in m.r.ALL}
        for row in m.panel([g] * 8):
            self.assertFalse(row["paid"])
            self.assertEqual(set(row["scores"].values()), {138 * 23})
            self.assertEqual(row["take"]["book"], 0)

    def test_budget(self):
        day = m.daily()
        self.assertEqual(len(day), 136)
        self.assertEqual(sum(x["paid"] for x in m.panel(day[:8])), 2)

    def test_replay(self):
        self.assertEqual(m.render(), (m.ROOT / "book_hour.json").read_text().strip())

    def test_unpaid_no_reads(self):
        class Forbidden:
            def __getitem__(self, key):
                raise AssertionError("unpaid observation")

        shared = {name: 0 for name in m.r.ALL}
        for x in m.panel([shared] * 6 + [Forbidden(), shared]):
            self.assertFalse(x["paid"])
            self.assertEqual(x["votes"], [0] * 23)
            self.assertEqual(x["disputes"], [0] * 23)
            self.assertEqual(x["scores"]["book"], 138 * 23)
