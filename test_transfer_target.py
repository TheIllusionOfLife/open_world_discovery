import unittest
import transfer_target as t


class Study(unittest.TestCase):
    def test_identification(self):
        self.assertEqual(t.identified([((0, 0), (1, 0)), ((0, 0),)], (0,)), 2)

    def test_bound(self):
        for i in range(4):
            r = t.panel("vote", i)
            self.assertGreaterEqual(r["target"], r["blind"])
