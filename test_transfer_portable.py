import unittest
import transfer_portable as t


class Study(unittest.TestCase):
    def test_match(self):
        for i in range(40):
            top, menus, *_ = t.lab(i)
            a, b = menus
            self.assertIn(top, a)
            self.assertNotIn(top, b)
            self.assertEqual([x // 4 for x in a], [x // 4 for x in b])
            self.assertEqual(len(set(b)), 4)
