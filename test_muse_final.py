import unittest
import muse_final as d


class TestStudy(unittest.TestCase):
    def test_gate(self):
        v = dict(solo=11, fixed=11, direct=12, personal=10, nonadaptive=11)
        self.assertTrue(d.support(v))
        self.assertFalse(d.support(v | {"direct": 10.9}))
        self.assertFalse(d.support(v | {"nonadaptive": 10}))

    def test_partition(self):
        self.assertEqual(len(d.omits(list(range(16)))), 8)
        for z in d.omits(list(range(16))):
            self.assertEqual(len(z), 14)

    def test_known(self):
        a = d.open_trial(0)
        self.assertEqual(a["base"][0], a["model"][0])
        self.assertEqual(a["machine"][0], a["model"][0])
        self.assertTrue(all(0 <= v <= 1 for x in a.values() for v in x))

    def test_logs(self):
        self.assertEqual(d.usage()["calls"], 174)
