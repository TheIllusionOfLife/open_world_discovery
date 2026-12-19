import unittest
import frontier_second as m


class Tests(unittest.TestCase):
    def test_nonlinear(self):
        self.assertEqual(len(m.targets(2)), 10)
        self.assertEqual(len(set(m.targets(2))), 10)
        self.assertTrue(
            all(m.signature(t) in m.library().values() for t in m.targets(2))
        )

    def test_isolation(self):
        self.assertNotIn("truth", m.prompt("idea"))
        self.assertNotIn("x*x", m.prompt("idea"))
        self.assertIn("idea", m.prompt("idea"))

    def test_policy(self):
        self.assertEqual(m.outcome("x*y+y", 2)["accuracy"], 1)
        self.assertEqual(m.outcome("x*y+y", 2)["spent"], 5)
