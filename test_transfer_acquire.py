import unittest
import transfer_acquire as t


class Study(unittest.TestCase):
    def test_distinct(self):
        lib = t.rules("vote")
        for y in lib:
            a = t.choose(lib, range(16, 24), y)
            self.assertEqual(len(set(a)), 6)
            self.assertIn(y, t.fit(lib, y, a))

    def test_full(self):
        x = t.panel("pair", 1)
        self.assertGreaterEqual(x["full_id"], x["fixed_id"])
