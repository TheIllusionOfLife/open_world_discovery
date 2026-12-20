import unittest
import muse_line as d


class TestStudy(unittest.TestCase):
    def test_strict_tail(self):
        self.assertEqual(d.tail("A and B\n\n**C**\n"), "C")
        self.assertEqual(d.tail("X\nB"), "B")
        for v in [
            "",
            "A or B",
            "C.",
            "**B",
            "Answer: A",
            "**H** later",
            "**AB**",
            "AA",
            "B\nwhy",
        ]:
            self.assertIsNone(d.tail(v))

    def test_layout(self):
        for m, r in zip(d.panels()["check"], d.menus()):
            self.assertEqual(sorted(m.values()), sorted(r.values()))
            self.assertNotEqual(d.best(m), d.best(r))

    def test_length(self):
        r = dict(reason="length", seconds=5, raw="**A**", tokens=[1, 512], limit=45)
        self.assertIsNone(d.loose(d.menus()[0], r)["choice"])
