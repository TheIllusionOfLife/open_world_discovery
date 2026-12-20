import unittest
import dissent_layout as d


class TestStudy(unittest.TestCase):
    def test_weight(self):
        v = d.numbers(d.items()[0], 1)
        self.assertLess(v[1], v[0])

    def test_place(self):
        a, b = d.format_case(d.items()[0], 0, False, True)
        self.assertIn("repeat", b[0])
        self.assertIn("loss", b[1])
        self.assertNotIn("Ring", a)
        self.assertEqual(
            d.format_case(d.items()[0], 0, True, False)[1], ["repeat", "move"]
        )
