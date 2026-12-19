import unittest
import frontier_repair as m


class Tests(unittest.TestCase):
    def test_library(self):
        self.assertEqual(len(set(m.library().values())), len(m.library()))
        self.assertIn(m.signature("2*x+y"), m.library().values())

    def test_no_answer(self):
        d = m.data("2*x+y", 0)
        self.assertEqual(d, m.data("x+2*y", 0))
        self.assertGreater(len(m.fit(d)), 1)
        self.assertEqual(m.solve(d, None), m.solve(m.data("x+2*y", 0), None))

    def test_retention(self):
        d = m.data("2*x+y", 2)
        self.assertEqual(m.solve(d, "2*x+y"), "2*x+y")
        self.assertNotEqual(m.solve(d, "2*x+2*y"), "2*x+2*y")
