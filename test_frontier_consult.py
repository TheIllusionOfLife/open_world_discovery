import unittest
import frontier_consult as m


class Tests(unittest.TestCase):
    def test_contract(self):
        x = ["Test method."] * 6
        self.assertEqual(m.validate(x), x)
        for bad in (
            x[:5],
            x + ["a"],
            [""] * 6,
            ["url https://invalid"] * 6,
            ["word " * 61] * 6,
        ):
            with self.assertRaises(ValueError):
                m.validate(bad)

    def test_static(self):
        self.assertNotEqual(
            m.retrieve("expected accuracy targets"), m.retrieve("information gain")
        )

    def test_replay(self):
        x = list("abcdef")
        self.assertEqual(sorted(m.sources(i, x, "")["replay"] for i in range(6)), x)
        self.assertTrue(all(m.sources(i, x, "")["replay"] != x[i] for i in range(6)))
