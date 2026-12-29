import unittest
import peer_sync as m


class Study(unittest.TestCase):
    def test_dev(self):
        self.assertEqual(m.signs(["2", "4", "NA"], ["2", "3", "4"]), "01-")
        self.assertEqual(m.signs(["NA", "2", "3"], ["3", "3", "7"]), "-01")
        self.assertEqual(m.signs(["5", "3", "6"], ["7", "2", "6"]), "110")

    def test_hidden(self):
        v = dict(a=["10-", "010"], b=["101", "010"], c=["010", "101"])
        choice = m.choose(v, "a")
        self.assertEqual(choice["near"], "b")
        self.assertEqual(choice["actions"]["near"], 0)
        self.assertEqual(choice, m.choose(v | {"a": ["101", "01-"]}, "a"))
        self.assertEqual(choice["overlaps"], {"b": 2, "c": 2})

    def test_control(self):
        self.assertEqual(m.hits(["101", "100", "01-", "--0"]), (1, 1, 2))
        self.assertEqual(m.ranking([1, 0, 0], [0.1, -0.2, -0.3]), (1, 3))
        self.assertEqual(m.ranking([0, 1, 0], [0.1, 0.1, -0.3]), (2, 3))

    def test_budget(self):
        self.assertEqual(m.schedule(12), ((2, 8, 12, 20), 3))
        self.assertEqual(m.schedule(13), ((0, 6, 12, 18), 4))

    def test_rule(self):
        g = dict(single=0.002, pool=0.002, far=0.01, co=0.001, ozone=0.003)
        self.assertTrue(m.passes(g, 0.2))
        self.assertFalse(m.passes(g | {"co": 0}, 0.01))
        self.assertFalse(m.passes(g, 0.21))

    def test_replay(self):
        self.assertEqual(m.render(), (m.ROOT / "peer_sync.json").read_text().strip())
