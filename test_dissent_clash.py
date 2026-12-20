import unittest
import dissent_clash as d


class TestStudy(unittest.TestCase):
    def test_separate(self):
        a = d.case("auto", 1)
        self.assertNotEqual(*a["ids"])
        self.assertGreaterEqual(a["i"], 100)
        self.assertEqual(len(a["past"]), 2)

    def test_reversal(self):
        self.assertEqual(d.choose("B", ["x", "y"]), "y")
        self.assertEqual(d.choose("bad", ["y", "x"]), "y")
        self.assertEqual(
            d.prior(
                [
                    dict(part=1, loss={"3": {"spread": 3, "cover": 5}}),
                    dict(part=2, loss={"3": {"spread": 7, "cover": 8}}),
                ],
                1,
            ),
            [7, 8],
        )
