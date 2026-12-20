import unittest
import probe_compile as study


class TestStudy(unittest.TestCase):
    def test_exact(self):
        self.assertEqual(study.truth("010"), "1")
        self.assertEqual(study.truth("111"), "1")
        self.assertEqual(study.board(study.KEY), 1)

    def test_split(self):
        for i in range(16):
            a, b = study.split(i)
            self.assertEqual(len(a), 4)
            self.assertFalse(set(a) & set(b))
            self.assertEqual(sorted(a + b), study.ROWS)

    def test_copy(self):
        self.assertEqual(study.board({r: r[2] for r in study.ROWS}), 1 / 16)
