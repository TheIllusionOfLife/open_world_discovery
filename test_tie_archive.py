import unittest
import tie_archive as m


class Study(unittest.TestCase):
    def test_dev(self):
        dev = m.study([1, 4, 7, 10])
        self.assertEqual([len(b["cases"]) for b in dev], [24, 22, 18, 22])
        self.assertAlmostEqual(dev[0]["weighted"], 0.5221712390830747)
        s = m.summarize(dev)
        self.assertTrue(s["passed"])
        self.assertEqual(s["disputes"], 27)

    def test_hidden(self):
        months = [str(i) for i in range(10)]
        x = {key: {"a": [99], "b": [i]} for i, key in enumerate(months)}
        self.assertEqual(m.archive(x, months, 8, "a"), list(range(2, 8)))
        self.assertNotIn(8, m.archive(x, months, 8, "a"))

    def test_budget(self):
        for b in m.study([1]):
            for x in b["cases"]:
                if not x["diff"]:
                    self.assertEqual(x["tie"], 0)
                    self.assertEqual(len(set(x["pay"].values())), 1)

    def test_control(self):
        self.assertEqual(
            m.rates([dict(tie=0.25, h=1), dict(tie=0.75, h=0), dict(tie=0, h=1)]),
            (0.5, 0.25),
        )
        self.assertEqual(m.rates([]), (0, 0))
        self.assertEqual(m.summarize([{"cases": []}])["passed"], None)

    def test_rule(self):
        self.assertIsNone(m.accept(0.001, 0.001, 0.001, 0.5, 0.0001))
        self.assertTrue(m.accept(0.0005, 0.0005, 0.001, 0.9, 0.002))
        self.assertFalse(m.accept(0.0005, 0.0005, 0, 0.9, 0.002))
        self.assertFalse(m.accept(0.0005, 0.0005, 0.001, 0.91, 0.002))

    def test_replay(self):
        self.assertEqual(m.render(), (m.ROOT / "tie_archive.json").read_text().strip())

    def test_diagnostic(self):
        rows = [
            dict(target=target, tie=1, h=h, pay=dict(local=0, peer=1, history=h))
            for target, h in [(5, 1), (5, 1), (6, 0), (6, 0)]
        ]
        x = m.diagnostic([dict(cases=rows)])
        self.assertEqual(x["within"], 0)
        self.assertEqual(x["static"], 0)
