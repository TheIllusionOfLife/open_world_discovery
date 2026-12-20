import unittest
import dissent_fleet as d


class TestStudy(unittest.TestCase):
    def test_new_wiring(self):
        self.assertEqual(d.remap(1), 2)
        self.assertEqual(d.remap(8), 4)
        self.assertTrue(all(d.remap(d.remap(i)) == i for i in range(16)))

    def test_families(self):
        f = d.family(5)
        self.assertEqual(len(f), 18)
        self.assertTrue(all(5 in t for t in f))

    def test_updates(self):
        masks = d.family(0)
        obs = {0: True, 1: False}
        self.assertNotIn(1, d.vote(masks, obs))
        self.assertIn(0, d.vote(masks, obs))
        self.assertLess(d.penalty(False), d.penalty(True))
