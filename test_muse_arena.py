import unittest
import muse_arena as d


class TestStudy(unittest.TestCase):
    def test_partition(self):
        m, y = d.world("test", 1, 3)
        self.assertEqual(len(set(zip(*m))), 8)
        self.assertEqual(
            len({min(x, x.translate(str.maketrans("01", "10"))) for x in m + y}), 11
        )

    def test_oracle(self):
        for i in range(6):
            m, y = d.world("check", i, 3)
            f, a = d.oracle(m, y)
            self.assertLessEqual(a, f)
            self.assertLessEqual(a, min(d.cost(m, y, p) for p in d.POLICIES))

    def test_immediate(self):
        self.assertEqual(
            d.pick(["11110000", "10000000"], ["10000000"], list(range(8)), [0, 1], "V"),
            1,
        )
        self.assertEqual(
            d.pick(["11110000", "10000000"], ["10000000"], list(range(8)), [0, 1], "B"),
            0,
        )
