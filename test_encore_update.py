import unittest
import encore_update as d


class TestStudy(unittest.TestCase):
    def test_same(self):
        from lever_revision import question

        for i in range(6):
            for k in "EQ":
                for arm in d.ARMS:
                    self.assertEqual(
                        d.prompt(i, k, arm, d.prior("gemma", i, k)), question(i, k, arm)
                    )

    def test_counterfactual(self):
        p, m = d.prompt(0, "Q", "split", "Q")
        self.assertIn("Your prior choice was N.", p)
        self.assertEqual(m["N"], "Q")

    def test_counts(self):
        self.assertEqual(len(d.requests("gemma")), 36)
        self.assertEqual(len(d.requests("muse")), 51)
        self.assertEqual(len({x[1] for x in d.requests("muse")}), 51)

    def test_gate(self):
        self.assertTrue(d.passes(dict(split=10, again=8, same=6)))
        self.assertFalse(d.passes(dict(split=10, again=8, same=9)))
