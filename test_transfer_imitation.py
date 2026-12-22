import unittest
import transfer_imitation as t


class Study(unittest.TestCase):
    def test_action_only(self):
        demos = [(["a", "b", "c"], 0), (["c", "b", "a"], 2)]
        self.assertEqual(t.imitate(demos), {"a": 0.75, "b": 0.25, "c": 0.25})

    def test_duplicates(self):
        self.assertAlmostEqual(t.imitate([(["x", "x", "x"], 1)])["x"], 0.4)
