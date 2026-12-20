import unittest
import split_damage as d


class TestStudy(unittest.TestCase):
    def test_count(self):
        self.assertEqual(d.change(3, 6, 6, 3), (200 / 3, 0))
        self.assertEqual(d.change(3, 6, 3, 3), (0, 200 / 3))

    def test_identity(self):
        for k in d.DEV:
            r = d.audit(k, 0)
            self.assertAlmostEqual(
                r["arms"]["target"][2],
                r["before"] - d.result(d.draw(k, 2, 0), 1),
                places=4,
            )

    def test_summary(self):
        self.assertIsNone(d.report([]))
        self.assertEqual(d.report([d.audit("wine", 1)])["n"], 1)
