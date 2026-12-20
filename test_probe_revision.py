import unittest
import probe_revision as study


class TestStudy(unittest.TestCase):
    def test_all(self):
        for h in range(16):
            self.assertEqual(study.decode(study.code(h)), h)
        self.assertIsNone(study.decode("++P maybe"))

    def test_new(self):
        from probe_surface import P, HOLD

        self.assertTrue(set(study.points(3)).isdisjoint(P + HOLD))

    def test_consistency(self):
        self.assertEqual(study.survive([(0, 0)], [0]), list(range(16)))

    def test_alternate(self):
        self.assertEqual(study.alternate("A"), 0)
        self.assertEqual(study.alternate("P"), 15)
        self.assertIsNone(study.alternate("Q"))

    def test_forced(self):
        from relay import decode

        self.assertIsNone(decode('"P"', "stop", "json"))
        self.assertEqual(decode('"P"', "stop", "json", choices=study.LETTERS), "P")
        for i in range(12):
            self.assertEqual(sorted(study.order(i)), list(range(16)))
