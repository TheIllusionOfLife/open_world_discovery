import unittest
import muse_deadline as d


class TestStudy(unittest.TestCase):
    def test_miss(self):
        z = dict(choice=None, seconds=20, hit=False, loss=1)
        self.assertEqual(d.deploy(z, 10, "none"), (0, 1, 10))
        self.assertEqual(d.deploy(z, 45, "count"), (1, 0, 20))
        self.assertEqual(d.deploy(z, 45, "random")[0], 0.125)

    def test_late(self):
        z = dict(choice="A", seconds=11, hit=True, loss=0)
        self.assertEqual(d.deploy(z, 10, "none")[0], 0)
        self.assertEqual(d.deploy(z, 11, "none")[0], 1)

    def test_bounds(self):
        self.assertEqual(
            d.bounds([dict(hit=False, choice="A"), dict(hit=False, choice=None)]),
            [0, 0.5],
        )
