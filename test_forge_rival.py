import unittest
import forge_rival as d


class TestStudy(unittest.TestCase):
    def test_old(self):
        self.assertEqual(len(d.contexts()), 5)
        for h, u in d.contexts():
            self.assertNotEqual(d.vector(d.form(h)), d.laws()[u])

    def test_confirmation(self):
        for h, u in d.contexts():
            self.assertTrue(d.verify(h, u, d.form(u))["adopt"])
            self.assertFalse(d.verify(h, h, d.form(u))["adopt"])
            self.assertFalse(d.verify(h, u, d.form(h))["adopt"])
