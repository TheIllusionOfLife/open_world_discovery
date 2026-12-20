import unittest
import retest_hedge as d


class TestStudy(unittest.TestCase):
    def test_known(self):
        z = d.panel(1, d.MID, d.MID)
        self.assertLessEqual(z["after"], z["before"])
        self.assertAlmostEqual(z["spent"], 0.1)

    def test_upper(self):
        self.assertLessEqual(
            d.panel(1, d.HIGH, d.HIGH)["after"],
            d.panel(1, d.BASE, d.HIGH)["after"] + 1e-10,
        )

    def test_budget(self):
        self.assertEqual(d.panel(1, d.BASE, d.MID, 0)["gain"], 0)
