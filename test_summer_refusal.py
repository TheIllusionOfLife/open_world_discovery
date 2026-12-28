import unittest
import summer_refusal as m


class Study(unittest.TestCase):
    def test_rule(self):
        self.assertFalse(m.accept(0))
        self.assertFalse(m.accept(-1))
        self.assertTrue(m.accept(1))
        self.assertEqual(m.indices(12), list(range(12)))
        self.assertEqual(m.indices(24), list(range(1, 24, 2)))
        with self.assertRaises(ValueError):
            m.indices(11)

    def test_dev(self):
        b = m.c.fit(m.c.load()[0])
        audits = [m.audit(b, rows)["net"] for rows in m.early()]
        self.assertEqual(audits, [0, 2, -3, -3, 1, 4])

    def test_hidden(self):
        b = m.c.fit(m.c.load()[0])
        sample = m.early()[0]
        with self.assertRaises(ValueError):
            m.audit(b, sample + sample)
        self.assertEqual(len(m.audit(b, sample)["days"]), 36)

    def test_control(self):
        f = m.F
        self.assertEqual(m.rank([1, 0, 1], [f(1), f(0), f(1)]), 2)
        self.assertEqual(m.rank([0] * 6, list(range(6))), 720)
        self.assertEqual(m.rank([0, 1, 1], [0, 0, 0]), 6)
        self.assertEqual(m.contrast([1, 0, 0], [f(1), f(2), f(-2)])[1]["wrong"], f(1))

    def test_replay(self):
        self.assertEqual(
            m.render(), (m.ROOT / "summer_refusal.json").read_text().strip()
        )

    def test_information_in_checked_examples(self):
        evidence = m.run()
        self.assertEqual(
            evidence["summary"]["pilot_information"],
            {"agree": 182, "both_wrong": 8, "help": 14, "harm": 12},
        )
        self.assertEqual(
            evidence["sites"][72634]["audit"]["information"],
            {"agree": 25, "both_wrong": 5, "help": 3, "harm": 3},
        )
