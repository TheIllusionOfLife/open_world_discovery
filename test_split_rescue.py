import unittest
import split_rescue as d


class TestStudy(unittest.TestCase):
    def test_extreme(self):
        h, o = d.cases()[0]
        self.assertEqual(d.repairs(h, o, "CD 11111"), [False, True, False, True])
        self.assertEqual(d.repairs(h, o, "BC 11000"), [False, False, True, True])

    def test_orbit(self):
        for h, o in d.cases():
            a = list(d.orbit(h, o))
            self.assertEqual(len(a), 6)
            self.assertEqual(o, a[0])
            self.assertTrue(all(len(d.compat(v)) == 4 for v in a))

    def test_observed(self):
        for h, o in d.cases():
            self.assertFalse(any(d.repairs(h, o, "AB " + x)[2] for x in o))
