import unittest
import frontier_lineage as m


class Tests(unittest.TestCase):
    def test_delivery(self):
        self.assertEqual(m.schedule("early"), [0, 1, None, None])
        self.assertEqual(m.schedule("spread"), [0, None, None, 1])

    def test_cost(self):
        for arm, n in [("early", 2), ("spread", 2), ("isolated", 4), ("idle", 2)]:
            t = m.evolve(0, arm, True)
            self.assertEqual(len(t), 3)
            self.assertEqual(t[-1]["experiments"], 3 * n * 2)
            self.assertEqual(len(t[-1]["events"]), 12)

    def test_fair(self):
        def msgs(a):
            return [
                e["offer"]
                for x in m.evolve(2, a, True)
                for e in x["events"]
                if e["kind"] == "message"
            ]

        self.assertEqual(msgs("early"), msgs("spread"))
